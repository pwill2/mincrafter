"""Database models for feedback system."""
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, String, Boolean, DateTime, Text, JSON, Index
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class RecipeFeedback(Base):
    """Model for storing recipe feedback and unhandled requests."""
    __tablename__ = "recipe_feedback"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Request data
    text = Column(Text, nullable=False)
    transcript = Column(Text, nullable=True)
    platform = Column(String(20), nullable=False)
    mode = Column(String(20), nullable=False)
    cheats = Column(Boolean, nullable=False)
    
    # Match status
    match_status = Column(String(50), nullable=False)  # no_match, missing_slots, llm_fallback, recipe_hit
    matched_recipe_id = Column(String(100), nullable=True)
    
    # Extracted data
    extracted_slots = Column(JSON, nullable=True)
    response_commands = Column(JSON, nullable=True)
    response_questions = Column(JSON, nullable=True)
    response_notes = Column(JSON, nullable=True)
    
    # Feedback and admin
    user_feedback = Column(String(20), nullable=True)  # helpful, not_helpful
    admin_tags = Column(JSON, nullable=True)  # Use JSON for SQLite compatibility
    proposed_recipe = Column(JSON, nullable=True)
    
    # Resolution
    resolved = Column(Boolean, default=False, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_match_status', 'match_status'),
        Index('idx_resolved', 'resolved'),
        Index('idx_created_at', 'created_at'),
    )

