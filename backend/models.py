"""Pydantic models for API requests and responses."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TicketBase(BaseModel):
    id: int
    subject: str
    status: str
    received_date: Optional[str] = None
    created_at: Optional[datetime] = None


class TicketListItemWorker(TicketBase):
    """Ticket info visible to workers - basic info only."""
    sender_name: str
    sender_email: str


class TicketListItemSupervisor(TicketListItemWorker):
    """Ticket info visible to supervisors - includes additional details."""
    ai_analysis: Optional[dict] = None
    mailed_by: Optional[str] = None
    signed_by: Optional[str] = None


class TicketDetail(BaseModel):
    id: int
    sender: str
    sender_name: str
    sender_email: str
    recipient: Optional[str] = None
    subject: str
    body: str
    received_date: Optional[str] = None
    status: str
    ai_analysis: Optional[dict] = None
    created_at: Optional[datetime] = None
    mailed_by: Optional[str] = None
    signed_by: Optional[str] = None


class SimilarTicket(BaseModel):
    ticket_id: str
    category: str
    problem_description: str
    resolution_steps: str
    sop_link: Optional[str] = None
    similarity_score: float


class AISuggestion(BaseModel):
    suggestion_type: str = Field(..., description="One of: suggested_response, escalation, duplicate_query")
    suggested_response: str
    confidence: float
    reasoning: str
    similar_tickets: list[SimilarTicket] = []
    low_confidence_warning: bool = Field(default=False, description="True if similar ticket matches were poor")
    match_quality: str = Field(default="unknown", description="Quality of KB matches: good, moderate, poor, none")


class TicketResponseRequest(BaseModel):
    email_id: int
    action: str = Field(..., description="One of: send, escalate, dismiss")
    response_text: Optional[str] = None
    notes: Optional[str] = None


class TicketResponseResult(BaseModel):
    success: bool
    message: str
    ticket_id: int


class UpdateTicketStatusRequest(BaseModel):
    status: str = Field(..., description="New status for the ticket")
