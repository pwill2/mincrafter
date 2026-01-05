# Minecraft Helper API

A production-ready FastAPI backend for a kid-friendly "Minecraft Helper" voice agent. This API accepts either recorded audio or plain text input and returns structured JSON with step-by-step instructions, Minecraft commands, and optional TTS audio.

## Features

- 🎤 **Audio Input Support**: Accepts webm/wav/m4a audio files with automatic transcription
- 💬 **Text Input Support**: Direct text-based assistance requests
- 🎮 **Platform Support**: Bedrock (Switch/Xbox/Mobile) and Java (PC)
- 🎯 **Game Mode Aware**: Handles both creative and survival modes
- 🧠 **Smart Command Generation**: Uses recipe library for common commands, LLM for complex requests
- 🔊 **Text-to-Speech**: Optional TTS audio generation
- 🖼️ **Image Support**: Optional item/mob images from Minecraft Wiki
- 🛡️ **Cheat Detection**: Clearly indicates when cheats are required
- 👶 **Kid-Friendly**: Simple language optimized for 6-7 year olds

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── core/
│   │   ├── config.py        # Configuration management
│   │   └── logging.py       # Logging setup
│   ├── models/
│   │   └── schemas.py       # Pydantic request/response models
│   ├── services/
│   │   ├── llm.py          # LLM service (OpenAI)
│   │   ├── stt.py          # Speech-to-text service
│   │   ├── tts.py          # Text-to-speech service
│   │   ├── recipes.py      # Recipe library for common commands
│   │   └── images.py       # Image lookup service
│   └── api/
│       └── routes.py       # API route handlers
├── static/
│   └── audio/              # Generated TTS audio files
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

### Prerequisites

- Python 3.11 or higher
- OpenAI API key

### Installation

1. **Clone and navigate to the backend directory:**
   ```bash
   cd backend
   ```

2. **Create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your OpenAI API key:
   ```
   OPENAI_API_KEY=sk-your-actual-key-here
   ```

5. **Create necessary directories:**
   ```bash
   mkdir -p static/audio
   mkdir -p logs
   ```

## Running the Server

### Development Mode

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### 1. Health Check

```bash
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

### 2. Text Assistance

```bash
POST /v1/assist
```

**Request Body:**
```json
{
  "text": "give me a diamond sword",
  "platform": "bedrock",
  "mode": "survival",
  "cheats": true,
  "wants_audio": false,
  "locale": "en-US"
}
```

**Response:**
```json
{
  "spoken_summary": "I'll give you a diamond sword!",
  "steps": [
    "Press the chat button (usually T or Enter)",
    "Type: /give @s diamond_sword 1",
    "Press Enter",
    "Check your inventory - you should see 1 Diamond Sword!"
  ],
  "commands": ["/give @s diamond_sword 1"],
  "questions": [],
  "notes": [],
  "images": [
    {
      "title": "Diamond Sword",
      "url": "https://minecraft.wiki/images/..."
    }
  ],
  "audio_url": null,
  "transcript": null
}
```

### 3. Audio Assistance

```bash
POST /v1/assist/audio
```

**Request (multipart/form-data):**
- `file`: Audio file (webm/wav/m4a, max 10MB)
- `platform`: "bedrock" or "java"
- `mode`: "creative" or "survival"
- `cheats`: true or false
- `wants_audio`: true or false
- `locale`: "en-US" (optional)

**Response:** Same as text assistance, plus `transcript` field with the transcribed text.

### 4. Serve Audio Files

```bash
GET /static/audio/{filename}
```

Returns the generated TTS audio file.

### 5. Image Search (Optional)

```bash
GET /v1/images/search?q=diamond
```

**Response:**
```json
{
  "query": "diamond",
  "images": [
    {
      "title": "Diamond",
      "url": "https://minecraft.wiki/images/..."
    }
  ]
}
```

## Example cURL Commands

### Health Check
```bash
curl http://localhost:8000/health
```

### Text Request
```bash
curl -X POST http://localhost:8000/v1/assist \
  -H "Content-Type: application/json" \
  -d '{
    "text": "make it day",
    "platform": "bedrock",
    "mode": "survival",
    "cheats": true,
    "wants_audio": false
  }'
```

### Audio Request
```bash
curl -X POST http://localhost:8000/v1/assist/audio \
  -F "file=@recording.webm" \
  -F "platform=bedrock" \
  -F "mode=survival" \
  -F "cheats=true" \
  -F "wants_audio=true"
```

### Image Search
```bash
curl "http://localhost:8000/v1/images/search?q=creeper"
```

## Feedback System & Admin API

The backend includes a self-learning feedback loop that captures unhandled requests and allows admins to promote them into new recipes.

### Setting Up Supabase

1. **Create a Supabase Project**:
   - Go to [supabase.com](https://supabase.com) and create a new project
   - Note your project URL and API keys

2. **Set Supabase Credentials** in `.env`:
   ```
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_KEY=your-anon-key-here
   SUPABASE_SERVICE_KEY=your-service-role-key-here  # Optional, for admin operations
   ```

3. **Run Database Migration**:
   - Open your Supabase SQL Editor
   - Run the migration script from `supabase_migration.sql`
   - This creates the `recipe_feedback` table with proper indexes and RLS policies

4. **Set Admin API Key** in `.env`:
   ```
   ADMIN_API_KEY=your-secret-admin-key-here
   ```

### Viewing Unresolved Requests

Use the admin endpoints to review feedback:

```bash
# List unresolved feedback
curl -H "X-Admin-Key: your-secret-admin-key-here" \
  "http://localhost:8000/admin/feedback?status=unresolved"

# Get specific feedback entry
curl -H "X-Admin-Key: your-secret-admin-key-here" \
  "http://localhost:8000/admin/feedback/{feedback_id}"

# Search feedback
curl -H "X-Admin-Key: your-secret-admin-key-here" \
  "http://localhost:8000/admin/feedback?q=give%20me&match_status=llm_fallback"
```

### Promoting Feedback to Recipes

1. **Review feedback** and identify patterns
2. **Update feedback entry** with `proposed_recipe`:
   ```bash
   curl -X PATCH \
     -H "X-Admin-Key: your-secret-admin-key-here" \
     -H "Content-Type: application/json" \
     -d '{
       "proposed_recipe": {
         "id": "give_apple",
         "title": "Give an apple",
         "match_any": ["give me apple", "i want apple"],
         "slots": ["item", "amount"],
         "bedrock": {
           "requires_cheats": true,
           "commands": ["/give @p apple {amount}"],
           "notes": ["Cheats must be ON to use /give."]
         },
         "java": {
           "requires_cheats": true,
           "commands": ["/give @p minecraft:apple {amount}"],
           "notes": ["Cheats must be ON to use /give."]
         }
       }
     }' \
     "http://localhost:8000/admin/feedback/{feedback_id}"
   ```

3. **Promote to recipe**:
   ```bash
   curl -X POST \
     -H "X-Admin-Key: your-secret-admin-key-here" \
     "http://localhost:8000/admin/feedback/{feedback_id}/promote"
   ```

4. **Export all recipes** (including dynamic ones):
   ```bash
   curl -H "X-Admin-Key: your-secret-admin-key-here" \
     "http://localhost:8000/admin/recipes/export"
   ```

### User Feedback Endpoint

Users can submit feedback on responses:

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "uuid-from-response",
    "helpful": true
  }' \
  "http://localhost:8000/v1/feedback"
```

## Configuration

All configuration is done via environment variables (see `.env.example`):

- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `OPENAI_MODEL`: LLM model (default: `gpt-4o-mini`)
- `OPENAI_STT_MODEL`: Speech-to-text model (default: `whisper-1`)
- `OPENAI_TTS_MODEL`: Text-to-speech model (default: `tts-1`)
- `OPENAI_TTS_VOICE`: TTS voice (default: `alloy`)
- `BASE_URL`: Base URL for audio file links (default: `http://localhost:8000`)
- `CORS_ORIGINS`: Comma-separated list of allowed origins
- `MAX_AUDIO_SIZE_MB`: Maximum audio file size in MB (default: 10)
- `AUDIO_STORAGE_PATH`: Path to store generated audio files
- `MAX_RETRIES`: Maximum LLM retry attempts (default: 2)
- `TEMPERATURE`: LLM temperature (default: 0.7)
- `ADMIN_API_KEY`: Admin API key for feedback management (optional)
- `DATABASE_URL`: Database connection string (default: SQLite)
- `DYNAMIC_RECIPES_PATH`: Path to dynamic recipes file (default: `./app/data/recipes_dynamic.json`)
- `LOG_RECIPE_HITS`: Log successful recipe matches (default: false)

## Error Handling

The API returns appropriate HTTP status codes:

- `400 Bad Request`: Invalid input (missing text, unsupported format, file too large)
- `404 Not Found`: Audio file not found
- `403 Forbidden`: Invalid file path (security)
- `500 Internal Server Error`: Unexpected server errors
- `502 Bad Gateway`: Upstream provider errors (OpenAI API failures)

## Recipe Library

The service includes a recipe library for common Minecraft commands:

- Give items
- Teleport
- Change gamemode
- Set time
- Change weather
- Locate structures
- Summon mobs
- Set spawn point
- Enchant items
- Fill blocks

If a user request matches a recipe pattern, the recipe handler is used instead of the LLM for faster, more reliable responses.

## LLM Integration

For requests that don't match recipes, the service uses OpenAI's API with:

- Strict JSON schema enforcement
- Platform and mode context in prompts
- Retry logic with schema validation
- Fallback responses on failure

## Security Considerations

- Audio file size limits
- File type validation
- Directory traversal protection for audio file serving
- CORS configuration for frontend domains
- Environment variable-based configuration

## Development

### Running Tests

(Add your test commands here when tests are implemented)

### Code Style

The codebase follows PEP 8 style guidelines. Consider using:
- `black` for code formatting
- `flake8` for linting
- `mypy` for type checking

## License

(Add your license here)

## Support

For issues or questions, please open an issue in the repository.

