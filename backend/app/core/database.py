"""Supabase database connection."""
import logging
from supabase import create_client, Client
from ..core.config import settings

logger = logging.getLogger(__name__)

# Global Supabase client
supabase_client: Client | None = None


def get_supabase() -> Client:
    """Get Supabase client instance."""
    global supabase_client
    if supabase_client is None:
        supabase_client = create_client(settings.supabase_url, settings.supabase_key)
    return supabase_client


def get_supabase_admin() -> Client:
    """Get Supabase client with service role key for admin operations."""
    if settings.supabase_service_key:
        return create_client(settings.supabase_url, settings.supabase_service_key)
    # Fallback to regular key if service key not provided
    return get_supabase()


async def init_db():
    """Initialize database tables (Supabase handles this via migrations)."""
    try:
        # Test connection
        client = get_supabase()
        # Try a simple query to verify connection
        result = client.table("recipe_feedback").select("id").limit(1).execute()
        logger.info("Supabase connection verified")
    except Exception as e:
        logger.warning(f"Supabase connection test failed: {e}")
        logger.info("Note: Tables should be created via Supabase migrations")


async def close_db():
    """Close database connections (Supabase client doesn't need explicit closing)."""
    global supabase_client
    supabase_client = None
    logger.info("Supabase client reset")
