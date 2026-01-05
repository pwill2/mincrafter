# Release Notes - v0.0.1

## Minecraft Helper API - Initial Release

**Release Date:** December 19, 2024  
**Version:** 0.0.1

### Overview

Minecraft Helper API is a production-ready FastAPI backend for a kid-friendly voice agent that helps children (ages 6-7) with Minecraft commands and instructions. The system accepts either recorded audio or plain text input and returns structured, easy-to-follow instructions with copyable Minecraft commands.

### Key Features

#### 🎤 Multi-Modal Input
- **Audio Input**: Accepts webm/wav/m4a audio files with automatic transcription
- **Text Input**: Direct text-based assistance requests
- **Speech-to-Text**: Powered by OpenAI Whisper for accurate transcription

#### 🎮 Platform & Mode Support
- **Bedrock Edition**: Full support for Switch, Xbox, PlayStation, Mobile, and Windows 10/11
- **Java Edition**: Full support for PC/Mac Java Edition
- **Game Modes**: Handles both Creative and Survival modes
- **Cheat Detection**: Clearly indicates when cheats are required

#### 🧠 Intelligent Command Generation
- **Recipe System**: Deterministic, high-accuracy handling of 24+ common commands
- **LLM Fallback**: OpenAI GPT-4o-mini for complex or novel requests
- **Never Hallucinates**: System asks clarifying questions rather than guessing

#### 🔊 Audio Output
- **Text-to-Speech**: Optional TTS audio generation using OpenAI
- **Multiple Voices**: Configurable voice selection
- **Audio Storage**: Generated audio files served via static endpoint

#### 🖼️ Visual Support
- **Item Images**: Optional Minecraft Wiki images for items and mobs
- **Safe URLs**: Only trusted domains included

#### 📊 Self-Learning System
- **Feedback Loop**: Captures unhandled requests automatically
- **Admin Dashboard**: Review and promote feedback to new recipes
- **Dynamic Recipes**: Add new recipes at runtime without code changes
- **User Feedback**: Collect helpful/not helpful ratings

#### 🔒 Security & Reliability
- **Supabase Integration**: Secure, scalable database backend
- **Row Level Security**: Proper access controls
- **Non-Blocking Logging**: Never impacts user response times
- **Error Handling**: Graceful degradation on failures

### API Endpoints

#### User Endpoints
- `POST /v1/assist` - Text-based assistance
- `POST /v1/assist/audio` - Audio-based assistance
- `GET /static/audio/{filename}` - Serve generated audio
- `POST /v1/feedback` - Submit user feedback
- `GET /health` - Health check

#### Admin Endpoints (Protected)
- `GET /admin/feedback` - List feedback entries
- `GET /admin/feedback/{id}` - Get feedback details
- `PATCH /admin/feedback/{id}` - Update feedback
- `POST /admin/feedback/{id}/promote` - Promote to recipe
- `GET /admin/recipes/export` - Export all recipes

### Supported Recipes

The system includes 24 built-in recipes covering:
- Item giving (`/give`)
- Gamemode changes
- Teleportation (coordinates and players)
- Time control (day/night)
- Weather control (clear/rain/thunder)
- Difficulty settings
- Keep inventory gamerule
- Structure location (village, stronghold)
- Mob summoning (horse, wolf, creeper)
- Command block acquisition

### Setup Requirements

1. **Python 3.11+**
2. **Supabase Project** - For database storage
3. **OpenAI API Key** - For LLM, STT, and TTS
4. **Environment Variables** - See `.env.example`

### Documentation

- **README.md** - Setup and usage guide
- **FEEDBACK_SYSTEM.md** - Admin workflow documentation
- **supabase_migration.sql** - Database schema

### Next Steps

- Review feedback entries in admin dashboard
- Promote common patterns to new recipes
- Monitor user feedback for improvements
- Expand recipe library based on usage patterns

---

**For questions or issues, please refer to the documentation or open an issue in the repository.**

