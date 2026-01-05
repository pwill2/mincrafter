# Changelog

All notable changes to the Minecraft Helper API will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.0.1] - 2024-12-19

### Added
- Initial release of Minecraft Helper API
- FastAPI backend with audio and text input support
- Recipe-based command system for common Minecraft requests
- LLM fallback for complex queries
- Speech-to-text (STT) support using OpenAI Whisper
- Text-to-speech (TTS) support using OpenAI TTS
- Platform support for Bedrock (Switch/Xbox/Mobile) and Java (PC)
- Game mode awareness (Creative/Survival)
- Cheat detection and clear messaging
- Kid-friendly language optimized for 6-7 year olds
- Image support for Minecraft items/mobs
- Self-learning feedback loop system
- Supabase integration for feedback storage
- Admin API for reviewing and promoting feedback to recipes
- Dynamic recipe system for runtime recipe additions
- User feedback endpoint for helpful/not helpful ratings
- Comprehensive documentation and setup guides

### Technical Details
- Python 3.11+ with FastAPI
- Supabase for database operations
- OpenAI integration for LLM, STT, and TTS
- Non-blocking background logging
- Atomic file operations for dynamic recipes
- Row Level Security (RLS) policies in Supabase
- CORS support for frontend integration

