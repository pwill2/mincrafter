"""Pydantic models for request and response schemas."""
import uuid
from pydantic import BaseModel, Field
from typing import Optional, List, Literal


class ImageItem(BaseModel):
    """Image item with title and URL."""
    title: str
    url: str


class AssistRequest(BaseModel):
    """Request schema for /v1/assist endpoint."""
    text: Optional[str] = Field(None, description="Text input from user")
    platform: Literal["bedrock", "java"] = Field("bedrock", description="Minecraft platform")
    mode: Literal["creative", "survival"] = Field("survival", description="Game mode")
    cheats: bool = Field(False, description="Whether cheats are enabled")
    wants_audio: bool = Field(False, description="Whether to generate TTS audio")
    locale: str = Field("en-US", description="Locale for TTS")


class AssistResponse(BaseModel):
    """Response schema for assist endpoints."""
    spoken_summary: str = Field(..., description="Simple summary for the child")
    steps: List[str] = Field(default_factory=list, description="Step-by-step instructions")
    commands: List[str] = Field(default_factory=list, description="Minecraft commands")
    questions: List[str] = Field(default_factory=list, description="Clarifying questions if needed")
    notes: List[str] = Field(default_factory=list, description="Additional notes")
    images: Optional[List[ImageItem]] = Field(None, description="Optional item/mob images")
    audio_url: Optional[str] = Field(None, description="URL to generated TTS audio file")
    transcript: Optional[str] = Field(None, description="Transcribed text from audio input")
    request_id: Optional[str] = Field(None, description="Unique request ID for feedback")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "1.0.0"

