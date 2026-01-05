"""Feedback logging service using Supabase."""
import asyncio
import logging
from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime

from ..core.database import get_supabase, get_supabase_admin
from ..core.config import settings

logger = logging.getLogger(__name__)

# Lock for file operations
_file_lock = asyncio.Lock()


async def log_feedback(
    text: str,
    platform: str,
    mode: str,
    cheats: bool,
    match_status: str,
    transcript: Optional[str] = None,
    matched_recipe_id: Optional[str] = None,
    extracted_slots: Optional[Dict[str, Any]] = None,
    response_commands: Optional[List[str]] = None,
    response_questions: Optional[List[str]] = None,
    response_notes: Optional[List[str]] = None,
) -> Optional[UUID]:
    """
    Log feedback asynchronously. Non-blocking - creates background task.
    Returns feedback ID if logged successfully, None if failed.
    """
    # Create background task for non-blocking logging
    asyncio.create_task(_log_feedback_background(
        text=text,
        platform=platform,
        mode=mode,
        cheats=cheats,
        match_status=match_status,
        transcript=transcript,
        matched_recipe_id=matched_recipe_id,
        extracted_slots=extracted_slots,
        response_commands=response_commands,
        response_questions=response_questions,
        response_notes=response_notes,
    ))
    return None


async def _log_feedback_background(
    text: str,
    platform: str,
    mode: str,
    cheats: bool,
    match_status: str,
    transcript: Optional[str] = None,
    matched_recipe_id: Optional[str] = None,
    extracted_slots: Optional[Dict[str, Any]] = None,
    response_commands: Optional[List[str]] = None,
    response_questions: Optional[List[str]] = None,
    response_notes: Optional[List[str]] = None,
):
    """Background task to log feedback without blocking."""
    try:
        supabase = get_supabase()
        
        data = {
            "text": text,
            "transcript": transcript,
            "platform": platform,
            "mode": mode,
            "cheats": cheats,
            "match_status": match_status,
            "matched_recipe_id": matched_recipe_id,
            "extracted_slots": extracted_slots,
            "response_commands": response_commands,
            "response_questions": response_questions,
            "response_notes": response_notes,
        }
        
        result = supabase.table("recipe_feedback").insert(data).execute()
        
        if result.data and len(result.data) > 0:
            feedback_id = result.data[0].get("id")
            logger.debug(f"Logged feedback: {feedback_id}")
            return feedback_id
    except Exception as e:
        logger.error(f"Background feedback logging failed: {e}", exc_info=True)


async def get_feedback(
    status: Optional[str] = None,
    match_status: Optional[str] = None,
    search_query: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """Get feedback entries with filters."""
    supabase = get_supabase_admin()
    
    query = supabase.table("recipe_feedback").select("*")
    
    if status == "unresolved":
        query = query.eq("resolved", False)
    elif status == "resolved":
        query = query.eq("resolved", True)
    
    if match_status:
        query = query.eq("match_status", match_status)
    
    if search_query:
        query = query.ilike("text", f"%{search_query}%")
    
    query = query.order("created_at", desc=True)
    query = query.range(offset, offset + limit - 1)
    
    result = query.execute()
    return result.data if result.data else []


async def get_feedback_by_id(feedback_id: UUID) -> Optional[Dict[str, Any]]:
    """Get a single feedback entry by ID."""
    supabase = get_supabase_admin()
    
    # Supabase accepts UUID as string
    result = supabase.table("recipe_feedback").select("*").eq("id", str(feedback_id)).execute()
    
    if result.data and len(result.data) > 0:
        return result.data[0]
    return None


async def update_feedback(
    feedback_id: UUID,
    user_feedback: Optional[str] = None,
    admin_tags: Optional[List[str]] = None,
    proposed_recipe: Optional[Dict[str, Any]] = None,
    resolved: Optional[bool] = None,
) -> Optional[Dict[str, Any]]:
    """Update feedback entry."""
    supabase = get_supabase_admin()
    
    update_data = {}
    if user_feedback is not None:
        update_data["user_feedback"] = user_feedback
    if admin_tags is not None:
        update_data["admin_tags"] = admin_tags
    if proposed_recipe is not None:
        update_data["proposed_recipe"] = proposed_recipe
    if resolved is not None:
        update_data["resolved"] = resolved
        if resolved:
            # Use Supabase's now() function or ISO format
            update_data["resolved_at"] = datetime.utcnow().isoformat()
        else:
            update_data["resolved_at"] = None
    
    result = supabase.table("recipe_feedback").update(update_data).eq("id", str(feedback_id)).execute()
    
    if result.data and len(result.data) > 0:
        return result.data[0]
    return None


async def promote_feedback_to_recipe(
    feedback_id: UUID,
) -> bool:
    """
    Promote a proposed_recipe from feedback into dynamic recipes file.
    Returns True if successful, False otherwise.
    """
    feedback = await get_feedback_by_id(feedback_id)
    if not feedback or not feedback.get("proposed_recipe"):
        return False
    
    proposed = feedback["proposed_recipe"]
    
    # Validate recipe schema
    required_fields = ["id", "title", "match_any", "slots", "bedrock", "java"]
    for field in required_fields:
        if field not in proposed:
            logger.error(f"Missing required field in proposed recipe: {field}")
            return False
    
    # Validate platform configs
    for platform in ["bedrock", "java"]:
        if platform not in proposed:
            continue
        platform_config = proposed[platform]
        if not isinstance(platform_config, dict):
            return False
        if "commands" not in platform_config or "requires_cheats" not in platform_config:
            return False
    
    # Load existing dynamic recipes
    import json
    from pathlib import Path
    
    dynamic_path = Path(settings.dynamic_recipes_path)
    dynamic_path.parent.mkdir(parents=True, exist_ok=True)
    
    async with _file_lock:
        try:
            # Read existing recipes
            if dynamic_path.exists():
                with open(dynamic_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    recipes = data.get("recipes", [])
            else:
                recipes = []
            
            # Check if recipe ID already exists
            recipe_id = proposed["id"]
            existing_index = None
            for i, recipe in enumerate(recipes):
                if recipe.get("id") == recipe_id:
                    existing_index = i
                    break
            
            # Add or update recipe
            if existing_index is not None:
                recipes[existing_index] = proposed
            else:
                recipes.append(proposed)
            
            # Write to temp file first, then atomic rename
            temp_path = dynamic_path.with_suffix(".tmp")
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump({"recipes": recipes}, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            temp_path.replace(dynamic_path)
            
            logger.info(f"Promoted recipe {recipe_id} to dynamic recipes")
            
            # Mark feedback as resolved
            await update_feedback(feedback_id, resolved=True)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to promote recipe: {e}", exc_info=True)
            if temp_path.exists():
                temp_path.unlink()
            return False
