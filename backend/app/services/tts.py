"""Text-to-speech service."""
import os
import logging
from pathlib import Path
from openai import OpenAI
from ..core.config import settings

logger = logging.getLogger(__name__)


class TTSService:
    """Service for converting text to speech."""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_tts_model
        self.voice = settings.openai_tts_voice
        self.storage_path = Path(settings.audio_storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def generate_audio(self, text: str, locale: str = "en-US") -> str:
        """Generate TTS audio and return the filename."""
        try:
            import hashlib
            import time
            
            # Generate unique filename
            text_hash = hashlib.md5(text.encode()).hexdigest()[:8]
            timestamp = int(time.time())
            filename = f"tts_{timestamp}_{text_hash}.mp3"
            filepath = self.storage_path / filename
            
            # Generate audio
            response = self.client.audio.speech.create(
                model=self.model,
                voice=self.voice,
                input=text,
            )
            
            # Save to file
            response.stream_to_file(str(filepath))
            
            logger.info(f"Generated TTS audio: {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"TTS error: {e}")
            raise


# Global instance
tts_service = TTSService()

