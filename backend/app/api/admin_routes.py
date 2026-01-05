"""Admin API routes for feedback management."""
import logging
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException, Header, Depends, Query, status

from ..models.admin_schemas import (
    FeedbackUpdateRequest,
    FeedbackResponse,
    FeedbackListResponse,
    UserFeedbackRequest,
)
from ..services.feedback import (
    get_feedback,
    get_feedback_by_id,
    update_feedback,
    promote_feedback_to_recipe,
)
from ..core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


async def verify_admin_key(x_admin_key: str = Header(...)) -> str:
    """Verify admin API key."""
    if not settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin API is not configured",
        )
    if x_admin_key != settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin API key",
        )
    return x_admin_key


@router.get("/feedback", response_model=FeedbackListResponse)
async def list_feedback(
    status_filter: Optional[str] = Query(None, alias="status", description="unresolved|resolved|all"),
    match_status: Optional[str] = Query(None, description="no_match|missing_slots|llm_fallback|recipe_hit"),
    q: Optional[str] = Query(None, description="Text search query"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    _: str = Depends(verify_admin_key),
):
    """List feedback entries with filters."""
    items = await get_feedback(
        status=status_filter,
        match_status=match_status,
        search_query=q,
        limit=limit,
        offset=offset,
    )
    
    # Get total count (simplified - in production, use a separate count query)
    total_items = await get_feedback(
        status=status_filter,
        match_status=match_status,
        search_query=q,
        limit=10000,  # Large limit to get count
        offset=0,
    )
    
    return FeedbackListResponse(
        items=[FeedbackResponse.model_validate(item) for item in items],
        total=len(total_items),
        limit=limit,
        offset=offset,
    )


@router.get("/feedback/{feedback_id}", response_model=FeedbackResponse)
async def get_feedback_detail(
    feedback_id: UUID,
    _: str = Depends(verify_admin_key),
):
    """Get a single feedback entry by ID."""
    feedback = await get_feedback_by_id(feedback_id)
    if not feedback:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not found",
        )
    return FeedbackResponse.model_validate(feedback)


@router.patch("/feedback/{feedback_id}", response_model=FeedbackResponse)
async def update_feedback_entry(
    feedback_id: UUID,
    update_data: FeedbackUpdateRequest,
    _: str = Depends(verify_admin_key),
):
    """Update a feedback entry."""
    feedback = await update_feedback(
        feedback_id=feedback_id,
        user_feedback=update_data.user_feedback,
        admin_tags=update_data.admin_tags,
        proposed_recipe=update_data.proposed_recipe,
        resolved=update_data.resolved,
    )
    if not feedback:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not found",
        )
    return FeedbackResponse.model_validate(feedback)


@router.post("/feedback/{feedback_id}/promote")
async def promote_feedback(
    feedback_id: UUID,
    _: str = Depends(verify_admin_key),
):
    """Promote a proposed recipe from feedback to dynamic recipes."""
    success = await promote_feedback_to_recipe(feedback_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to promote recipe. Check that proposed_recipe is valid.",
        )
    return {"status": "success", "message": "Recipe promoted successfully"}


@router.get("/recipes/export")
async def export_recipes(
    _: str = Depends(verify_admin_key),
):
    """Export all recipes (static + dynamic) as JSON."""
    import json
    from pathlib import Path
    from ..services.recipes import _load_dynamic_recipes
    
    # Load static recipes (from recipes_data.json if it exists)
    static_recipes = []
    static_file = Path(__file__).parent.parent.parent / "app" / "services" / "recipes_data.json"
    if static_file.exists():
        with open(static_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            static_recipes = data.get("recipes", [])
    
    # Load dynamic recipes
    dynamic_recipes = _load_dynamic_recipes()
    
    # Merge (dynamic overrides static if same ID)
    recipe_map = {}
    for recipe in static_recipes:
        recipe_map[recipe.get("id")] = recipe
    for recipe in dynamic_recipes:
        recipe_map[recipe.get("id")] = recipe
    
    return {
        "meta": {
            "static_count": len(static_recipes),
            "dynamic_count": len(dynamic_recipes),
            "total_count": len(recipe_map),
        },
        "recipes": list(recipe_map.values()),
    }



