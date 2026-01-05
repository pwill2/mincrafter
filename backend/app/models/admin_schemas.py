"""Admin API schemas."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime


class FeedbackUpdateRequest(BaseModel):
    """Request to update feedback."""
    user_feedback: Optional[str] = Field(None, description="helpful or not_helpful")
    admin_tags: Optional[List[str]] = Field(None, description="Admin tags")
    proposed_recipe: Optional[Dict[str, Any]] = Field(None, description="Proposed recipe JSON")
    resolved: Optional[bool] = Field(None, description="Mark as resolved")


class FeedbackResponse(BaseModel):
    """Feedback entry response."""
    id: UUID
    created_at: datetime
    text: str
    transcript: Optional[str]
    platform: str
    mode: str
    cheats: bool
    match_status: str
    matched_recipe_id: Optional[str]
    extracted_slots: Optional[Dict[str, Any]]
    response_commands: Optional[List[str]]
    response_questions: Optional[List[str]]
    response_notes: Optional[List[str]]
    user_feedback: Optional[str]
    admin_tags: Optional[List[str]]
    proposed_recipe: Optional[Dict[str, Any]]
    resolved: bool
    resolved_at: Optional[datetime]
    
    model_config = {"from_attributes": True}


class FeedbackListResponse(BaseModel):
    """List of feedback entries."""
    items: List[FeedbackResponse]
    total: int
    limit: int
    offset: int


class UserFeedbackRequest(BaseModel):
    """User feedback request."""
    request_id: str = Field(..., description="Request ID from assist response")
    helpful: bool = Field(..., description="Whether the response was helpful")

