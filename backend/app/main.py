"""Main FastAPI application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from .core.config import settings
from .core.logging import logger
from .core.database import init_db, close_db
from .api.routes import router
from .api.admin_routes import router as admin_router

# Create FastAPI app
app = FastAPI(
    title="Minecraft Helper API",
    description="A kid-friendly voice agent backend for Minecraft assistance",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router)
app.include_router(admin_router)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred"},
    )


@app.on_event("startup")
async def startup_event():
    """Startup event handler."""
    logger.info("Minecraft Helper API starting up...")
    logger.info(f"OpenAI Model: {settings.openai_model}")
    logger.info(f"Base URL: {settings.base_url}")
    
    # Initialize database
    try:
        await init_db()
    except Exception as e:
        logger.warning(f"Database initialization failed: {e}. Continuing without database.")
    
    # Recipes are loaded on module import
    logger.info("Recipes loaded (including dynamic recipes)")


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event handler."""
    logger.info("Minecraft Helper API shutting down...")
    await close_db()

