"""Speech-to-text service."""
import logging
from openai import OpenAI
from ..core.config import settings

logger = logging.getLogger(__name__)


class STTService:
    """Service for converting audio to text."""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_stt_model
    
    def transcribe(self, audio_file) -> str:
        """Transcribe audio file to text."""
        try:
            audio_file.seek(0)  # Reset file pointer
            transcript = self.client.audio.transcriptions.create(
                model=self.model,
                file=audio_file,
                language="en",  # Can be made configurable
            )
            return transcript.text
        except Exception as e:
            logger.error(f"STT error: {e}")
            raise


# Global instance
stt_service = STTService()

