# Mellia

Vocabulary flashcard app with AI-generated images and spaced repetition.

**Stack:** FastAPI + React 19 + PostgreSQL + Supabase Auth + Cloudflare R2 + Runware (images) + ElevenLabs (TTS) + Gemini (enrichment)

**Languages:** Spanish, German, French, Italian, Portuguese

## File Map

| Task | Files |
|------|-------|
| Backend API | `src/api/routes/*.py`, `src/api/models.py` |
| Database | `src/data/schema.sql`, `src/data/db.py` |
| SRS Algorithm | `src/srs/scheduler.py` |
| Dictionary | `src/dictionary/service.py` |
| Queue Logic | `src/queue/service.py` |
| Media Generation | `src/media/generator.py`, `src/providers/*.py` |
| Sense Enrichment | `src/enrichment/service.py`, `src/enrichment/matcher.py` |
| Frontend | `frontend/src/pages/*.tsx`, `frontend/src/components/*/` |
| **Design System** | **`docs/FRONTEND.md`** (read before any UI work) |
| Docs | `docs/ARCHITECTURE.md`, `docs/DECISIONS.md` |

## Key Patterns

**Card Status** - Always computed, never stored:
```python
def compute_status(card):
    if card.image_url is None: return "pending"
    if card.learning_step is not None: return "learning"
    if card.interval_days < 21: return "active"
    return "mature"
```

**Queue Order** - Priority words first, then frequency:
```
[Priority words FIFO] + [Frequency baseline - cards - skipped]
```

**Audio Sharing** - Deterministic paths, shared across users:
```
audio/{language}/{voice_id}/words/{word}.mp3
audio/{language}/{voice_id}/sentences/{hash}.mp3
```

**SRS Learning Steps** - Anki-style:
- New cards: step 0 -> step 1 -> graduate (1m -> 10m -> 1d)
- Again resets to step 0, Hard repeats current step, Good advances

**Sense Enrichment** - LLM-powered at card creation:
- 0 candidates → LLM generates definition
- 1 candidate → return directly (no LLM call)
- N candidates → LLM selects best match, or generates if none match
- Results cached in sense_definitions/sense_examples (shared across users)

## Commands

```bash
make dev       # Backend + Redis + workers
make frontend  # Frontend dev server :5173
make test      # Run all tests
make stop      # Stop everything
```

## Workflow

After changing frontend code, run `cd frontend && npm run typecheck` before finishing.

**Before any UI/design work:** Read `docs/FRONTEND.md` first. Follow the sketchy aesthetic, 3-font system, and existing component patterns.
