"""Ticket management routes."""

import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..auth import get_current_user, User
from ..config import get_settings
from ..database import get_db_cursor
from ..models import (
    TicketListItemWorker,
    TicketListItemSupervisor,
    TicketDetail,
    AISuggestion,
    TicketResponseRequest,
    TicketResponseResult,
    UpdateTicketStatusRequest,
)
from ..ai_service import get_similar_tickets, generate_ai_suggestion

router = APIRouter(prefix="/tickets", tags=["Tickets"])


def parse_sender(sender: str) -> tuple[str, str]:
    """Extract name and email from sender string like 'Name <email@domain.com>'."""
    match = re.match(r'^(.+?)\s*<(.+?)>$', sender or "")
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return sender or "Unknown", sender or ""


@router.get("/")
async def list_tickets(
    current_user: User = Depends(get_current_user),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0)
):
    """
    List all tickets. Workers see basic info, supervisors see additional details.
    """
    settings = get_settings()
    
    with get_db_cursor() as cursor:
        # Build query
        where_clause = ""
        params = []
        
        if status_filter:
            where_clause = "WHERE status = %s"
            params.append(status_filter)
        
        cursor.execute(
            f"""
            SELECT id, sender, subject, status, received_date, created_at,
                   ai_analysis, mailed_by, signed_by
            FROM {settings.db_schema}.incoming_emails
            {where_clause}
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
            """,
            params + [limit, offset]
        )
        rows = cursor.fetchall()
        
        # Get total count
        cursor.execute(
            f"""
            SELECT COUNT(*) as total
            FROM {settings.db_schema}.incoming_emails
            {where_clause}
            """,
            params
        )
        total = cursor.fetchone()["total"]
    
    # Format based on user role
    tickets = []
    for row in rows:
        sender_name, sender_email = parse_sender(row["sender"])
        
        if current_user.role == "supervisor":
            tickets.append(TicketListItemSupervisor(
                id=row["id"],
                subject=row["subject"],
                status=row["status"] or "PENDING_REVIEW",
                received_date=row["received_date"],
                created_at=row["created_at"],
                sender_name=sender_name,
                sender_email=sender_email,
                ai_analysis=row["ai_analysis"],
                mailed_by=row["mailed_by"],
                signed_by=row["signed_by"]
            ))
        else:
            tickets.append(TicketListItemWorker(
                id=row["id"],
                subject=row["subject"],
                status=row["status"] or "PENDING_REVIEW",
                received_date=row["received_date"],
                created_at=row["created_at"],
                sender_name=sender_name,
                sender_email=sender_email
            ))
    
    return {
        "tickets": tickets,
        "total": total,
        "limit": limit,
        "offset": offset
    }


@router.get("/{ticket_id}")
async def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user)
):
    """Get detailed ticket information."""
    settings = get_settings()
    
    with get_db_cursor() as cursor:
        cursor.execute(
            f"""
            SELECT id, sender, recipient, subject, body, received_date,
                   status, ai_analysis, created_at, mailed_by, signed_by
            FROM {settings.db_schema}.incoming_emails
            WHERE id = %s
            """,
            (ticket_id,)
        )
        row = cursor.fetchone()
    
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    sender_name, sender_email = parse_sender(row["sender"])
    
    # Workers don't see mailed_by and signed_by
    ticket_data = {
        "id": row["id"],
        "sender": row["sender"],
        "sender_name": sender_name,
        "sender_email": sender_email,
        "recipient": row["recipient"],
        "subject": row["subject"],
        "body": row["body"],
        "received_date": row["received_date"],
        "status": row["status"] or "PENDING_REVIEW",
        "ai_analysis": row["ai_analysis"] if current_user.role == "supervisor" else None,
        "created_at": row["created_at"],
        "mailed_by": row["mailed_by"] if current_user.role == "supervisor" else None,
        "signed_by": row["signed_by"] if current_user.role == "supervisor" else None
    }
    
    return TicketDetail(**ticket_data)


@router.get("/{ticket_id}/suggestion", response_model=AISuggestion)
async def get_ai_suggestion(
    ticket_id: int,
    current_user: User = Depends(get_current_user)
):
    """Get AI-generated suggestion for responding to a ticket."""
    settings = get_settings()
    
    with get_db_cursor() as cursor:
        cursor.execute(
            f"""
            SELECT id, subject, body, ai_analysis
            FROM {settings.db_schema}.incoming_emails
            WHERE id = %s
            """,
            (ticket_id,)
        )
        row = cursor.fetchone()
    
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Get similar tickets from knowledge base
    search_text = f"{row['subject']} {row['body']}"
    similar_tickets = get_similar_tickets(search_text)
    
    # Generate AI suggestion
    suggestion = generate_ai_suggestion(
        subject=row["subject"],
        body=row["body"],
        ai_analysis=row["ai_analysis"],
        similar_tickets=similar_tickets
    )
    
    return suggestion


@router.post("/{ticket_id}/respond", response_model=TicketResponseResult)
async def respond_to_ticket(
    ticket_id: int,
    request: TicketResponseRequest,
    current_user: User = Depends(get_current_user)
):
    """Submit a response to a ticket."""
    settings = get_settings()
    
    if request.action not in ["send", "escalate", "dismiss"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action. Must be: send, escalate, or dismiss"
        )
    
    # Verify ticket exists
    with get_db_cursor() as cursor:
        cursor.execute(
            f"SELECT id, status FROM {settings.db_schema}.incoming_emails WHERE id = %s",
            (ticket_id,)
        )
        ticket = cursor.fetchone()
    
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Determine new status based on action
    new_status = {
        "send": "RESOLVED",
        "escalate": "ESCALATED",
        "dismiss": "DISMISSED"
    }[request.action]
    
    with get_db_cursor(commit=True) as cursor:
        # Record the response
        cursor.execute(
            f"""
            INSERT INTO {settings.db_schema}.ticket_responses
            (email_id, responder_id, final_response, action_taken, sent_at)
            VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
            RETURNING id
            """,
            (ticket_id, current_user.id, request.response_text, request.action)
        )
        response_id = cursor.fetchone()["id"]
        
        # Update ticket status
        cursor.execute(
            f"""
            UPDATE {settings.db_schema}.incoming_emails
            SET status = %s
            WHERE id = %s
            """,
            (new_status, ticket_id)
        )
        
        # If escalating, create assignment to supervisor
        if request.action == "escalate":
            cursor.execute(
                f"""
                INSERT INTO {settings.db_schema}.ticket_assignments
                (email_id, assigned_by, notes)
                VALUES (%s, %s, %s)
                """,
                (ticket_id, current_user.id, request.notes)
            )
    
    return TicketResponseResult(
        success=True,
        message=f"Ticket {request.action}ed successfully",
        ticket_id=ticket_id
    )


@router.patch("/{ticket_id}/status")
async def update_ticket_status(
    ticket_id: int,
    request: UpdateTicketStatusRequest,
    current_user: User = Depends(get_current_user)
):
    """Update ticket status (supervisors only for certain statuses)."""
    settings = get_settings()
    
    valid_statuses = ["PENDING_REVIEW", "IN_PROGRESS", "RESOLVED", "ESCALATED", "DISMISSED", "REJECTED"]
    
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            f"""
            UPDATE {settings.db_schema}.incoming_emails
            SET status = %s
            WHERE id = %s
            RETURNING id
            """,
            (request.status, ticket_id)
        )
        result = cursor.fetchone()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    return {"success": True, "ticket_id": ticket_id, "new_status": request.status}


@router.get("/stats/summary")
async def get_ticket_stats(current_user: User = Depends(get_current_user)):
    """Get summary statistics for tickets."""
    settings = get_settings()
    
    with get_db_cursor() as cursor:
        cursor.execute(
            f"""
            SELECT 
                status,
                COUNT(*) as count
            FROM {settings.db_schema}.incoming_emails
            GROUP BY status
            """
        )
        status_counts = {row["status"] or "UNKNOWN": row["count"] for row in cursor.fetchall()}
        
        cursor.execute(
            f"SELECT COUNT(*) as total FROM {settings.db_schema}.incoming_emails"
        )
        total = cursor.fetchone()["total"]
    
    return {
        "total": total,
        "by_status": status_counts
    }
