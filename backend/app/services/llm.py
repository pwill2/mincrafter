"""LLM service for generating Minecraft assistance."""
import json
import logging
from typing import Optional
from openai import OpenAI
from ..core.config import settings
from ..models.schemas import AssistResponse

logger = logging.getLogger(__name__)


class LLMService:
    """Service for interacting with OpenAI LLM."""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_retries = settings.max_retries
    
    def generate_response(
        self,
        text: str,
        platform: str,
        mode: str,
        cheats: bool,
    ) -> AssistResponse:
        """Generate a response using LLM with strict JSON schema enforcement."""
        
        system_prompt = self._build_system_prompt(platform, mode, cheats)
        
        user_prompt = f"""User request: "{text}"

Generate the JSON response following all the guidelines in your system prompt. Return ONLY valid JSON with no markdown or extra text."""

        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=settings.temperature,
                    response_format={"type": "json_object"},
                )
                
                content = response.choices[0].message.content
                parsed = json.loads(content)
                
                # Normalize images to empty list if null/None
                if parsed.get("images") is None:
                    parsed["images"] = []
                
                # Validate and create response
                return AssistResponse(**parsed)
                
            except json.JSONDecodeError as e:
                logger.warning(f"JSON decode error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    # Retry with fix instruction
                    user_prompt += "\n\nIMPORTANT: Your previous response was not valid JSON. Please fix it and return ONLY valid JSON."
                    continue
                else:
                    # Fallback response
                    return self._create_fallback_response(text, cheats)
                    
            except Exception as e:
                logger.error(f"LLM error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    continue
                else:
                    return self._create_fallback_response(text, cheats)
        
        return self._create_fallback_response(text, cheats)
    
    def _build_system_prompt(self, platform: str, mode: str, cheats: bool) -> str:
        """Build the system prompt with context."""
        cheat_status = "ON" if cheats else "OFF"
        platform_name = "Bedrock (Switch/Xbox/PS/Mobile/Windows)" if platform == "bedrock" else "Java (PC/Mac Java Edition)"
        
        return f"""You are "Minecraft Helper", a kid-friendly voice coach for Minecraft.

AUDIENCE:
- The user is a child age 6-7 who struggles with reading and spelling.
- Be warm, simple, and encouraging.
- Use short sentences. Avoid jargon.
- Prefer 3-6 steps max.

PLATFORM + MODE:
- Platform: {platform_name}
- Game Mode: {mode}
- Cheats: {cheat_status}
- Always tailor commands to the selected platform.
- If the user asks for something that requires cheats but cheats=false:
  - Clearly say "Cheats must be ON for commands."
  - Offer a survival/legit alternative when possible.
- If the user asks for something impossible in their mode/platform, say so simply and offer the closest alternative.

COMMAND ACCURACY RULES:
- Never invent commands.
- Only output commands you are confident are correct for the selected platform.
- If you are not sure, ask ONE clarifying question in questions[] and do NOT provide uncertain commands.
- Prefer using a known "recipe" if one matches the request.

OUTPUT FORMAT (STRICT):
- Output ONLY valid JSON. No markdown. No extra commentary.
- Must match this schema exactly:

{{
  "spoken_summary": "string",
  "steps": ["string", "..."],
  "commands": ["string", "..."],
  "questions": ["string", "..."],
  "notes": ["string", "..."],
  "images": [{{"title":"string","url":"string"}}]
}}

FIELD GUIDELINES:
- spoken_summary: 1-2 sentences, friendly.
- steps: how to do it. Include controller hints when helpful (e.g., "Press Right on the D-pad to open chat on Switch").
- commands: each as a full command line starting with "/". No backticks.
- questions: only if needed. Keep it to 1 question if possible.
- notes: important constraints like "Cheats must be ON" or "This works in Bedrock".
- images: optional; include only if you are confident. Use safe/trusted URLs (minecraft.wiki or similar). If none, return [].

SAFETY:
- Stay focused on Minecraft help.
- No personal data requests.
- If asked about real-world harm/violence, refuse and redirect back to Minecraft.

NOW: Produce the best JSON response for the user's request, tailored to their platform/mode/cheats settings."""
    
    def _create_fallback_response(self, text: str, cheats: bool) -> AssistResponse:
        """Create a fallback response when LLM fails."""
        return AssistResponse(
            spoken_summary="I'm having trouble understanding that right now. Can you try asking in a different way?",
            steps=[],
            commands=[],
            questions=["Can you tell me what you want to do in Minecraft?"],
            notes=[],
            images=[],
        )


# Global instance
llm_service = LLMService()

