"""API routes for Minecraft Helper."""
import os
import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, status, Depends, Header
from fastapi.responses import FileResponse
from typing import Optional

from ..models.schemas import AssistRequest, AssistResponse, HealthResponse
from ..models.admin_schemas import UserFeedbackRequest
from ..services.recipes import recipe_library, apply_recipe, match_recipe
from ..services.llm import llm_service
from ..services.stt import stt_service
from ..services.tts import tts_service
from ..services.images import image_service
from ..services.feedback import log_feedback
from ..core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse()


@router.post("/v1/assist", response_model=AssistResponse)
async def assist_text(request: AssistRequest) -> AssistResponse:
    """Handle text-based assistance request."""
    request_id = str(uuid.uuid4())
    match_status = None
    matched_recipe_id = None
    extracted_slots = None
    
    try:
        if not request.text or not request.text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text input is required",
            )
        
        text = request.text.strip()
        
        # Try recipe library first
        recipe_id = match_recipe(text)
        recipe_response = None
        
        if recipe_id:
            recipe_response = apply_recipe(
                text,
                request.platform,
                request.mode,
                request.cheats
            )
            
            if recipe_response:
                # Check if recipe produced commands or asked questions
                if recipe_response.commands:
                    match_status = "recipe_hit"
                    matched_recipe_id = recipe_id
                elif recipe_response.questions:
                    match_status = "missing_slots"
                    matched_recipe_id = recipe_id
                    # Try to extract what we parsed
                    from ..services.recipes import parse_item, parse_coords, parse_amount, parse_player_name
                    extracted_slots = {}
                    if "item" in recipe_id or "give" in recipe_id:
                        item = parse_item(text, request.platform)
                        amount = parse_amount(text)
                        if item:
                            extracted_slots["item"] = item
                            extracted_slots["amount"] = amount
                    elif "teleport" in recipe_id or "tp" in recipe_id:
                        coords = parse_coords(text)
                        if coords:
                            extracted_slots["x"], extracted_slots["y"], extracted_slots["z"] = coords
                        else:
                            player = parse_player_name(text)
                            if player:
                                extracted_slots["playerName"] = player
        
        if not recipe_response:
            # Use LLM fallback
            match_status = "llm_fallback"
            recipe_response = llm_service.generate_response(
                text=text,
                platform=request.platform,
                mode=request.mode,
                cheats=request.cheats,
            )
        
        if not recipe_response:
            # No match and no LLM response
            match_status = "no_match"
            recipe_response = AssistResponse(
                spoken_summary="I'm not sure how to help with that. Can you try asking in a different way?",
                steps=[],
                commands=[],
                questions=["What would you like to do in Minecraft?"],
                notes=[],
                images=[],
            )
        
        # Add request_id
        recipe_response.request_id = request_id
        
        # Add images if applicable
        if recipe_response.commands:
            images = image_service.find_images(text, recipe_response.commands)
            if images:
                recipe_response.images = images
        
        # Generate TTS if requested
        if request.wants_audio:
            try:
                audio_text = recipe_response.spoken_summary
                filename = tts_service.generate_audio(audio_text, request.locale)
                recipe_response.audio_url = f"{settings.base_url}/static/audio/{filename}"
            except Exception as e:
                logger.error(f"TTS generation failed: {e}")
                # Don't fail the request if TTS fails
        
        # Log feedback (non-blocking)
        if match_status and (match_status != "recipe_hit" or settings.log_recipe_hits):
            log_feedback(
                text=text,
                platform=request.platform,
                mode=request.mode,
                cheats=request.cheats,
                match_status=match_status,
                matched_recipe_id=matched_recipe_id,
                extracted_slots=extracted_slots,
                response_commands=recipe_response.commands,
                response_questions=recipe_response.questions,
                response_notes=recipe_response.notes,
            )
        
        return recipe_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in assist_text: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred",
        )


@router.post("/v1/assist/audio", response_model=AssistResponse)
async def assist_audio(
    file: UploadFile = File(...),
    platform: str = Form("bedrock"),
    mode: str = Form("survival"),
    cheats: bool = Form(False),
    wants_audio: bool = Form(False),
    locale: str = Form("en-US"),
) -> AssistResponse:
    """Handle audio-based assistance request."""
    try:
        # Validate platform and mode
        if platform not in ["bedrock", "java"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Platform must be 'bedrock' or 'java'",
            )
        if mode not in ["creative", "survival"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mode must be 'creative' or 'survival'",
            )
        
        # Validate file type
        content_type = file.content_type
        allowed_types = [
            "audio/webm",
            "audio/wav",
            "audio/wave",
            "audio/x-wav",
            "audio/m4a",
            "audio/mp4",
            "audio/mpeg",
            "audio/mp3",
        ]
        
        if content_type not in allowed_types:
            # Also check file extension as fallback
            ext = Path(file.filename).suffix.lower() if file.filename else ""
            if ext not in [".webm", ".wav", ".m4a", ".mp3", ".mp4"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported audio format. Allowed: {', '.join(allowed_types)}",
                )
        
        # Check file size
        file_content = await file.read()
        file_size_mb = len(file_content) / (1024 * 1024)
        
        if file_size_mb > settings.max_audio_size_mb:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Audio file too large. Maximum size: {settings.max_audio_size_mb}MB",
            )
        
        # Transcribe audio
        try:
            from io import BytesIO
            audio_file = BytesIO(file_content)
            audio_file.name = file.filename or "audio.webm"
            transcript = stt_service.transcribe(audio_file)
        except Exception as e:
            logger.error(f"STT error: {e}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to transcribe audio",
            )
        
        if not transcript or not transcript.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not transcribe audio. Please try again.",
            )
        
        # Process the transcript using the text endpoint logic
        request_id = str(uuid.uuid4())
        match_status = None
        matched_recipe_id = None
        extracted_slots = None
        
        recipe_id = match_recipe(transcript)
        recipe_response = None
        
        if recipe_id:
            recipe_response = apply_recipe(
                transcript,
                platform,
                mode,
                cheats
            )
            
            if recipe_response:
                if recipe_response.commands:
                    match_status = "recipe_hit"
                    matched_recipe_id = recipe_id
                elif recipe_response.questions:
                    match_status = "missing_slots"
                    matched_recipe_id = recipe_id
        
        if not recipe_response:
            match_status = "llm_fallback"
            recipe_response = llm_service.generate_response(
                text=transcript,
                platform=platform,
                mode=mode,
                cheats=cheats,
            )
        
        if not recipe_response:
            match_status = "no_match"
            recipe_response = AssistResponse(
                spoken_summary="I'm not sure how to help with that. Can you try asking in a different way?",
                steps=[],
                commands=[],
                questions=["What would you like to do in Minecraft?"],
                notes=[],
                images=[],
            )
        
        recipe_response.request_id = request_id
        recipe_response.transcript = transcript
        
        # Add images if applicable
        if recipe_response.commands:
            images = image_service.find_images(transcript, recipe_response.commands)
            if images:
                recipe_response.images = images
        
        # Generate TTS if requested
        if wants_audio:
            try:
                audio_text = recipe_response.spoken_summary
                filename = tts_service.generate_audio(audio_text, locale)
                recipe_response.audio_url = f"{settings.base_url}/static/audio/{filename}"
            except Exception as e:
                logger.error(f"TTS generation failed: {e}")
        
        # Log feedback (non-blocking)
        if match_status and (match_status != "recipe_hit" or settings.log_recipe_hits):
            log_feedback(
                text=transcript,
                platform=platform,
                mode=mode,
                cheats=cheats,
                match_status=match_status,
                transcript=transcript,
                matched_recipe_id=matched_recipe_id,
                extracted_slots=extracted_slots,
                response_commands=recipe_response.commands,
                response_questions=recipe_response.questions,
                response_notes=recipe_response.notes,
            )
        
        return recipe_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in assist_audio: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred",
        )


@router.get("/static/audio/{filename}")
async def serve_audio(filename: str):
    """Serve generated audio files."""
    try:
        file_path = Path(settings.audio_storage_path) / filename
        
        # Security: prevent directory traversal
        if not file_path.resolve().is_relative_to(Path(settings.audio_storage_path).resolve()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid file path",
            )
        
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audio file not found",
            )
        
        return FileResponse(
            path=str(file_path),
            media_type="audio/mpeg",
            filename=filename,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving audio: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to serve audio file",
        )


@router.get("/v1/images/search")
async def search_images(q: str):
    """Search for Minecraft item/mob images."""
    try:
        if not q or not q.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query parameter 'q' is required",
            )
        
        query = q.strip().lower()
        images = image_service.find_images(query, [])
        
        return {"query": q, "images": images or []}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in search_images: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred",
        )


@router.post("/v1/feedback")
async def submit_user_feedback(
    feedback: UserFeedbackRequest,
):
    """Submit user feedback for a request."""
    from uuid import UUID
    from ..services.feedback import get_feedback_by_id, update_feedback
    
    try:
        feedback_id = UUID(feedback.request_id)
        feedback_entry = await get_feedback_by_id(feedback_id)
        if not feedback_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Request not found",
            )
        
        user_feedback_value = "helpful" if feedback.helpful else "not_helpful"
        await update_feedback(
            feedback_id=feedback_id,
            user_feedback=user_feedback_value,
        )
        
        return {"status": "success", "message": "Feedback recorded"}
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid request_id format",
        )



