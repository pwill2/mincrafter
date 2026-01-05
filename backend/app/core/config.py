"""Configuration management using environment variables."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    openai_stt_model: str = "whisper-1"
    openai_tts_model: str = "tts-1"
    openai_tts_voice: str = "alloy"
    
    # Server Configuration
    base_url: str = "http://localhost:8000"
    cors_origins: str = "https://lovable.dev,http://localhost:3000,http://localhost:5173"
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    # Audio Configuration
    max_audio_size_mb: int = 10
    audio_storage_path: str = "./static/audio"
    
    # LLM Configuration
    max_retries: int = 2
    temperature: float = 0.7
    
    # Supabase Configuration
    supabase_url: str
    supabase_key: str
    # Optional: Service role key for admin operations (more permissions)
    supabase_service_key: Optional[str] = None
    
    # Admin Configuration
    admin_api_key: Optional[str] = None
    
    # Dynamic Recipes Configuration
    dynamic_recipes_path: str = "./app/data/recipes_dynamic.json"
    
    # Feedback Configuration
    log_recipe_hits: bool = False  # Set to True to log successful recipe matches
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

