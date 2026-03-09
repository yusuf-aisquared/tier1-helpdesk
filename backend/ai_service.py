"""AI service for generating ticket suggestions using Claude and vector similarity."""

import json
import logging
from typing import Optional

from anthropic import Anthropic
from openai import OpenAI

from .config import get_settings
from .database import get_db_cursor
from .models import AISuggestion, SimilarTicket

logger = logging.getLogger(__name__)


def generate_embedding(text: str) -> list[float]:
    """Generate embedding using OpenAI text-embedding-3-small."""
    settings = get_settings()
    
    if not settings.openai_api_key:
        logger.warning("No OpenAI API key configured, cannot generate embeddings")
        return []
    
    client = OpenAI(api_key=settings.openai_api_key)
    
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    
    return response.data[0].embedding


def get_similar_tickets(problem_text: str, limit: int = 5) -> list[SimilarTicket]:
    """
    Search the kb_tickets table for similar past tickets using pgvector.
    Uses OpenAI text-embedding-3-small to generate query embedding.
    """
    settings = get_settings()
    
    # Generate embedding for the query text
    embedding = generate_embedding(problem_text)
    
    if embedding:
        # Use vector similarity search
        return get_similar_tickets_vector(embedding, limit)
    else:
        # Fallback to text-based search if no OpenAI key
        logger.info("Using text-based fallback for similarity search")
        with get_db_cursor() as cursor:
            cursor.execute(
                f"""
                SELECT 
                    ticket_id,
                    category,
                    problem_description,
                    resolution_steps,
                    sop_link,
                    0.5 as similarity_score
                FROM {settings.db_schema}.kb_tickets
                WHERE problem_description ILIKE %s
                   OR problem_description ILIKE %s
                ORDER BY id
                LIMIT %s
                """,
                (f"%{problem_text[:50]}%", f"%{problem_text.split()[0] if problem_text else ''}%", limit)
            )
            rows = cursor.fetchall()
            
            return [
                SimilarTicket(
                    ticket_id=row["ticket_id"],
                    category=row["category"],
                    problem_description=row["problem_description"],
                    resolution_steps=row["resolution_steps"],
                    sop_link=row["sop_link"],
                    similarity_score=float(row["similarity_score"])
                )
                for row in rows
            ]


def get_similar_tickets_vector(embedding: list[float], limit: int = 5) -> list[SimilarTicket]:
    """
    Search using vector similarity with pgvector.
    """
    settings = get_settings()
    
    with get_db_cursor() as cursor:
        # Convert embedding to pgvector format
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
        
        cursor.execute(
            f"""
            SELECT 
                ticket_id,
                category,
                problem_description,
                resolution_steps,
                sop_link,
                1 - (embedding <=> %s::vector) as similarity_score
            FROM {settings.db_schema}.kb_tickets
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (embedding_str, embedding_str, limit)
        )
        rows = cursor.fetchall()
        
        return [
            SimilarTicket(
                ticket_id=row["ticket_id"],
                category=row["category"],
                problem_description=row["problem_description"],
                resolution_steps=row["resolution_steps"],
                sop_link=row["sop_link"],
                similarity_score=float(row["similarity_score"]) if row["similarity_score"] else 0.0
            )
            for row in rows
        ]


def calculate_match_quality(similar_tickets: list[SimilarTicket]) -> tuple[str, bool]:
    """
    Calculate the quality of KB matches and whether to show a warning.
    Returns (quality_level, show_warning)
    """
    if not similar_tickets:
        return "none", True
    
    top_score = similar_tickets[0].similarity_score
    avg_score = sum(t.similarity_score for t in similar_tickets[:3]) / min(3, len(similar_tickets))
    
    if top_score >= 0.75 and avg_score >= 0.6:
        return "good", False
    elif top_score >= 0.5 and avg_score >= 0.4:
        return "moderate", False
    else:
        return "poor", True


def generate_ai_suggestion(
    subject: str,
    body: str,
    ai_analysis: Optional[dict],
    similar_tickets: list[SimilarTicket]
) -> AISuggestion:
    """
    Use Claude to analyze the ticket and generate a suggestion.
    """
    settings = get_settings()
    
    # Calculate match quality
    match_quality, low_confidence_warning = calculate_match_quality(similar_tickets)
    
    if not settings.anthropic_api_key:
        return AISuggestion(
            suggestion_type="suggested_response",
            suggested_response="Thank you for contacting IPPSA Helpdesk. We have received your request and will review it shortly.",
            confidence=0.5,
            reasoning="No AI API key configured - using default response",
            similar_tickets=similar_tickets,
            low_confidence_warning=True,
            match_quality="unknown"
        )
    
    client = Anthropic(api_key=settings.anthropic_api_key)
    
    # Build context from similar tickets with quality indicator
    similar_context = ""
    if similar_tickets:
        similar_context = f"\n\nSIMILAR PAST TICKETS (Match Quality: {match_quality.upper()}):\n"
        for i, ticket in enumerate(similar_tickets[:3], 1):
            similar_context += f"""
Ticket {i} (Similarity: {ticket.similarity_score:.0%}):
- Category: {ticket.category}
- Problem: {ticket.problem_description}
- Resolution: {ticket.resolution_steps}
"""
    else:
        similar_context = "\n\nSIMILAR PAST TICKETS: None found in knowledge base.\n"
    
    # Build existing analysis context
    analysis_context = ""
    if ai_analysis:
        analysis_context = f"\n\nEXISTING AI ANALYSIS:\n{json.dumps(ai_analysis, indent=2)}"
    
    # Build match quality guidance for confidence
    confidence_guidance = ""
    if match_quality == "none":
        confidence_guidance = """
IMPORTANT - NO SIMILAR TICKETS FOUND:
There are no similar past tickets in the knowledge base. Your confidence score should reflect this uncertainty:
- Maximum confidence without KB matches: 0.5
- If you're suggesting a general response, confidence should be 0.3-0.4
- Consider recommending escalation if the issue is complex"""
    elif match_quality == "poor":
        confidence_guidance = """
IMPORTANT - LOW QUALITY MATCHES:
The similar tickets found have low similarity scores, meaning they may not be relevant to this issue.
- Be conservative with your confidence score (max 0.6)
- Only use the similar tickets as loose guidance, not direct solutions
- Consider escalation if the issue doesn't clearly match the KB entries"""
    elif match_quality == "moderate":
        confidence_guidance = """
NOTE - MODERATE QUALITY MATCHES:
The similar tickets have moderate similarity. Use them as guidance but verify applicability.
- Confidence should typically be 0.5-0.75
- Adapt resolutions to fit this specific case"""
    
    prompt = f"""You are an AI assistant helping IPPSA (Integrated Personnel and Pay System - Army) helpdesk workers respond to support tickets.

Analyze this support ticket and determine the best course of action:

TICKET SUBJECT: {subject}

TICKET BODY:
{body}
{analysis_context}
{similar_context}
{confidence_guidance}

Based on this information, determine ONE of these actions:
1. "suggested_response" - If you can provide a helpful response based on similar tickets or standard procedures
2. "escalation" - If the issue requires supervisor attention (complex, sensitive, or beyond tier 1 scope)
3. "duplicate_query" - If this is very similar to a previous ticket and the same resolution applies

Respond in this exact JSON format:
{{
    "suggestion_type": "suggested_response" | "escalation" | "duplicate_query",
    "suggested_response": "Your suggested response text to send to the user",
    "confidence": 0.0 to 1.0,
    "reasoning": "Brief explanation of why you chose this action"
}}

CONFIDENCE SCORING GUIDELINES:
- 0.8-1.0: High-quality KB match (>75% similarity) with directly applicable resolution
- 0.6-0.8: Good KB match with applicable resolution that needs minor adaptation
- 0.4-0.6: Moderate match or general best practices (no specific KB match)
- 0.2-0.4: Low confidence - suggesting escalation or generic response
- <0.2: Very uncertain - strongly recommend escalation

Important:
- Be professional and helpful in suggested responses
- Escalate if the issue involves pay discrepancies over $500, security concerns, or complex personnel actions
- Reference SOPs when available
- Keep responses concise but thorough
- Be honest about uncertainty - a lower confidence score helps the operator make better decisions"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse the response
        response_text = response.content[0].text
        
        # Try to extract JSON from the response
        try:
            # Find JSON in the response
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start != -1 and end > start:
                json_str = response_text[start:end]
                result = json.loads(json_str)
                
                return AISuggestion(
                    suggestion_type=result.get("suggestion_type", "suggested_response"),
                    suggested_response=result.get("suggested_response", ""),
                    confidence=float(result.get("confidence", 0.7)),
                    reasoning=result.get("reasoning", ""),
                    similar_tickets=similar_tickets,
                    low_confidence_warning=low_confidence_warning,
                    match_quality=match_quality
                )
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse AI response as JSON: {response_text[:200]}")
        
        # Fallback if JSON parsing fails
        return AISuggestion(
            suggestion_type="suggested_response",
            suggested_response=response_text,
            confidence=0.6,
            reasoning="AI response generated but format was unexpected",
            similar_tickets=similar_tickets,
            low_confidence_warning=low_confidence_warning,
            match_quality=match_quality
        )
        
    except Exception as e:
        logger.error(f"Error calling Claude API: {e}")
        return AISuggestion(
            suggestion_type="suggested_response",
            suggested_response="Thank you for contacting IPPSA Helpdesk. We have received your request and a specialist will review it shortly.",
            confidence=0.3,
            reasoning=f"AI service error: {str(e)}",
            similar_tickets=similar_tickets,
            low_confidence_warning=True,
            match_quality=match_quality
        )
