# Feedback System Documentation

## Overview

The Minecraft Helper backend includes a self-learning feedback loop that captures unhandled requests and allows admins to review and promote them into new recipes.

## Architecture

### Database
- **Table**: `recipe_feedback`
- **Database**: Supabase (PostgreSQL)
- **Setup**: Run migration script in Supabase SQL Editor (see `supabase_migration.sql`)
- **Client**: Supabase Python client for all database operations

### Feedback Flow

1. **Request Processing**:
   - User makes a request via `/v1/assist` or `/v1/assist/audio`
   - System tries recipe matching first
   - If no match or missing slots → logs feedback
   - If LLM fallback → logs feedback
   - Response includes `request_id` for user feedback

2. **Feedback Logging** (Non-blocking):
   - Uses `asyncio.create_task()` for background logging
   - Never blocks user response
   - Fails open if database is down

3. **Admin Review**:
   - Admins view unresolved feedback via `/admin/feedback`
   - Can tag, add proposed recipes, mark as resolved
   - Can promote proposed recipes to dynamic recipes

4. **Dynamic Recipes**:
   - Stored in `app/data/recipes_dynamic.json`
   - Loaded on startup and merged with static recipes
   - Dynamic recipes override static ones if same ID

## API Endpoints

### Admin Endpoints (Require `X-Admin-Key` header)

#### GET /admin/feedback
List feedback entries with filters:
- `status`: `unresolved` | `resolved` | `all`
- `match_status`: `no_match` | `missing_slots` | `llm_fallback` | `recipe_hit`
- `q`: Text search query
- `limit`, `offset`: Pagination

#### GET /admin/feedback/{id}
Get a single feedback entry by ID.

#### PATCH /admin/feedback/{id}
Update feedback entry:
```json
{
  "user_feedback": "helpful" | "not_helpful",
  "admin_tags": ["tag1", "tag2"],
  "proposed_recipe": { ... },
  "resolved": true
}
```

#### POST /admin/feedback/{id}/promote
Promote a proposed recipe to dynamic recipes file.

#### GET /admin/recipes/export
Export all recipes (static + dynamic) as JSON.

### User Endpoints

#### POST /v1/feedback
Submit user feedback:
```json
{
  "request_id": "uuid-from-response",
  "helpful": true
}
```

## Recipe Promotion Workflow

1. **Identify Pattern**: Review feedback entries to find common unhandled requests
2. **Create Proposed Recipe**: Update feedback entry with `proposed_recipe`:
   ```json
   {
     "id": "unique_recipe_id",
     "title": "Human-readable title",
     "match_any": ["phrase1", "phrase2"],
     "slots": ["item", "amount"],
     "bedrock": {
       "requires_cheats": true,
       "commands": ["/give @p {item} {amount}"],
       "notes": ["Cheats must be ON to use /give."]
     },
     "java": {
       "requires_cheats": true,
       "commands": ["/give @p minecraft:{item} {amount}"],
       "notes": ["Cheats must be ON to use /give."]
     }
   }
   ```
3. **Validate**: System validates recipe schema on promotion
4. **Promote**: Call `/admin/feedback/{id}/promote` to add to dynamic recipes
5. **Reload**: Recipes are loaded on next server restart (or can be reloaded manually)

## Configuration

### Environment Variables

```bash
# Supabase Configuration (required)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key-here
SUPABASE_SERVICE_KEY=your-service-role-key-here  # Optional, for admin operations

# Admin API Key (required for admin endpoints)
ADMIN_API_KEY=your-secret-key

# Dynamic Recipes Path
DYNAMIC_RECIPES_PATH=./app/data/recipes_dynamic.json

# Log successful recipe matches (optional, default: false)
LOG_RECIPE_HITS=false
```

### Supabase Setup

1. Create a Supabase project at [supabase.com](https://supabase.com)
2. Get your project URL and API keys from Project Settings > API
3. Run the migration script (`supabase_migration.sql`) in the Supabase SQL Editor
4. The migration creates:
   - `recipe_feedback` table with all required columns
   - Indexes for performance
   - Row Level Security (RLS) policies

## File Structure

```
backend/
├── app/
│   ├── models/
│   │   ├── database.py          # RecipeFeedback model
│   │   └── admin_schemas.py     # Admin API schemas
│   ├── services/
│   │   ├── feedback.py          # Feedback logging service
│   │   └── recipes.py           # Recipe system (with dynamic loading)
│   ├── api/
│   │   ├── routes.py            # Main API routes (with feedback logging)
│   │   └── admin_routes.py      # Admin endpoints
│   ├── core/
│   │   └── database.py          # Database connection
│   └── data/
│       └── recipes_dynamic.json  # Dynamic recipes (auto-created)
```

## Security

- Admin endpoints require `X-Admin-Key` header matching `ADMIN_API_KEY`
- All JSON inputs are validated
- Proposed recipes are validated before promotion
- No code execution from proposed recipes (data only)

## Error Handling

- Feedback logging is non-blocking and fails open
- Database errors don't crash the API
- Invalid proposed recipes are rejected with clear error messages
- File operations use atomic writes (temp file + rename)

