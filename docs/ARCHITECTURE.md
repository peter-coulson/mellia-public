# Architecture

> For file structure and quick reference, see `CLAUDE.md` in project root.

## System Overview

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────┐
│   Browser   │────▶│  FastAPI (Railway)│────▶│ PostgreSQL  │
│  React SPA  │◀────│    Python 3.12   │◀────│  (Railway)  │
└─────────────┘     └────────┬─────────┘     └─────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │ Supabase │  │ Runware  │  │ElevenLabs│
        │  (Auth)  │  │ (Images) │  │  (TTS)   │
        └──────────┘  └────┬─────┘  └────┬─────┘
                           │             │
                           ▼             ▼
                      ┌────────────────────┐
                      │   Cloudflare R2    │
                      │  (media storage)   │
                      └────────────────────┘
```

## Data Flow

### Card Creation Flow

```
1. User taps word in Queue
2. Frontend: GET /api/queue/next?deck_id=X
3. Backend: Query dictionary_senses for next unprocessed sense
4. User writes image prompt, taps "Create"
5. Frontend: POST /api/cards { word, sense_group_id, prompt }
6. Backend:
   a. Insert card row (image_url=NULL → status=pending)
   b. Trigger sense enrichment (definition + example via Gemini)
   c. Call Runware API → get image
   d. Upload to R2 → images/{user_id}/{card_id}.webp
   e. Check R2 for existing audio, or call ElevenLabs
   f. Update card with image_url
   g. Return card (now status=learning)
```

### Sense Enrichment Flow

When a card is created, the sense is enriched with:
1. **Monolingual definition** (Spanish/German explanation)
2. **Example sentence** with English translation

```
Card created for sense (word="género", translations=["gender", "sex"])
    │
    ├─► Check sense_definitions cache
    │   ├─► Cached → Use existing definition
    │   └─► Not cached:
    │       1. Get candidates from source_definitions
    │       2. If 1 candidate → use it directly
    │       3. If N candidates → Gemini selects best match
    │       4. If 0 or "none match" → Gemini generates
    │       5. Cache in sense_definitions
    │
    └─► Check sense_examples cache
        ├─► Cached → Use existing example
        └─► Not cached:
            1. Check dictionary_senses.example (from Wiktionary)
            2. If has example + translation → use with source='wiktionary_en'
            3. Otherwise → Gemini generates both
            4. Cache in sense_examples
```

Enrichment is:
- **Blocking** during card creation (happens in same request)
- **Non-fatal** (failures logged, card still created)
- **Shared** across all users (cached by sense_id)

### Review Flow

```
1. User opens deck, taps "Review"
2. Frontend: GET /api/reviews/due?deck_id=X
3. Backend: Query cards WHERE next_review_at <= NOW, ORDER BY next_review_at
4. User sees flashcard, taps rating (Again/Hard/Good)
5. Frontend: POST /api/reviews { card_id, rating }
6. Backend:
   a. Run SM-2 scheduler → new interval, ease, learning_step
   b. Update card fields
   c. Insert review record
   d. Return updated card
```

### Queue Computation

Queue is computed on every request (not stored):

```sql
-- Simplified logic
WITH processed AS (
  SELECT DISTINCT word FROM cards WHERE user_id = ? AND language = ?
  UNION
  SELECT word FROM skipped WHERE user_id = ? AND language = ? AND sense_group_id IS NULL
)
SELECT word, frequency_rank
FROM dictionary_words
WHERE language = ?
  AND word NOT IN (SELECT word FROM processed)
ORDER BY
  CASE WHEN word IN (SELECT word FROM priority_words WHERE user_id = ?) THEN 0 ELSE 1 END,
  frequency_rank
```

## Infrastructure Choices

| Component | Choice | Why |
|-----------|--------|-----|
| Backend | FastAPI on Railway | Async, easy deploy, good DX |
| Database | PostgreSQL on Railway | Managed hosting, proper concurrency, connection pooling |
| Auth | Supabase | Handles OAuth complexity, free tier generous |
| Enrichment | Google Gemini Flash | Fast, cheap, good JSON output, multilingual |
| Images | Runware (FLUX.2 klein) | $0.0006/image, sub-second, good quality |
| Audio | ElevenLabs | Best multilingual TTS quality |
| Storage | Cloudflare R2 | S3-compatible, no egress fees |
| Frontend | React + Vite | Fast dev, code splitting, proven ecosystem |

## Key Design Patterns

### Computed Card Status

Status is derived from fields, never stored. This ensures consistency and eliminates sync bugs.

```python
# src/queue/status.py
def compute_card_status(card: dict) -> str:
    if card["image_url"] is None:
        return "pending"
    if card["learning_step"] is not None:
        return "learning"
    if card["interval_days"] < 21:
        return "active"
    return "mature"
```

### Shared Audio Storage

Audio files use deterministic paths based on content, not user:

```
audio/es/Dorothy/words/hola.mp3
audio/es/Dorothy/sentences/a1b2c3.mp3  # hash of sentence text
```

1000 users learning "hola" = 1 audio file. Generation checks R2 first.

### Sense Group Identification

Dictionary entries have multiple senses. We group them into "learnable units" using translation overlap, then assign stable IDs:

```python
sense_group_id = sha256(f"{word}:{sorted_translations}")[:12]
```

This enables:
- Deduplication (one card per meaning)
- Skip tracking (skip specific meanings, not just words)
- Stable references across dictionary updates

### Soft Delete with Cascade Restore

Deletes use `deleted_at` timestamp, not removal. When a deck is deleted:
1. Set `deck.deleted_at = T`
2. Set `card.deleted_at = T` for all cards in deck

Restoring the deck restores cards with matching timestamp. Cards deleted individually (before deck deletion) stay deleted.

### Per-Request Database Connections

Database connections are managed per request to avoid connection sharing issues. FastAPI dependency injection handles lifecycle.

```python
# src/data/db.py
def get_db_dependency():
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
```

## Algorithm Details

### SRS Scheduler (SM-2 with Learning Steps)

Two phases: learning and review.

**Learning Phase** (learning_step is not NULL):
- Steps: [1 minute, 10 minutes]
- Again → reset to step 0
- Hard → repeat current step
- Good → advance to next step (or graduate)
- Graduate → learning_step=NULL, interval=1 day

**Review Phase** (learning_step is NULL):
- Again → enter relearning (learning_step=0), interval reduced
- Hard → interval × 1.2, ease -= 0.15
- Good → interval × ease_factor

### IPA Selection

Users choose a pronunciation region (e.g., "Latin American Spanish"). The dictionary stores IPA for each regional variant. At runtime, we select the appropriate column.

```python
# src/dictionary/ipa_selection.py
REGION_COLUMNS = {
    "es": {
        "peninsular": "ipa_peninsular",
        "south_america": "ipa_south_america",
    },
    "de": {
        "standard": "ipa_standard",
    }
}
```

### Sense Grouping Algorithm

Reduces Wiktionary's many senses into learnable groups:

1. Extract English translations from each sense
2. Group senses with identical translation sets
3. Eliminate subset groups (if group A's translations ⊂ group B's, merge into B)
4. Fallback to Spanish glosses if no English translations

Pre-computed at dictionary load time. Runtime is O(1) lookup.

## Media Generation

### Image Generation (Runware)

- Model: FLUX.2 klein
- Resolution: 512×512 (sufficient for flashcard display)
- Format: WebP (better compression)
- Cost: ~$0.0006/image
- Style prefix: User-selectable from backend config (ghibli, simpsons, rick_morty, marvel_comic)

```python
prompt = f"{style_prefix}{user_prompt}"
# "Studio Ghibli style, warm colors, a dog playing in the park"
```

### Audio Generation (ElevenLabs)

- Word audio: TTS of the word itself
- Sentence audio: TTS of example sentence
- Format: MP3
- Storage: Shared by content hash

Before calling ElevenLabs, check if file exists in R2. This dramatically reduces API costs for common words.

## Rate Limiting

Exponential backoff, not hard limits:

```python
# Cooldown doubles each attempt: 5s → 10s → 20s → 40s → ...
cooldown = min(5 * (2 ** (attempt_count - 1)), 300)  # max 5 minutes
```

Resets after period of inactivity. Prevents abuse while allowing legitimate retries.

## Job Queue (RQ + Redis)

Media generation runs asynchronously via Redis Queue (RQ):

```
┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│  FastAPI     │────▶│    Redis    │────▶│  RQ Worker   │
│  (enqueue)   │     │  (queues)   │     │  (process)   │
└──────────────┘     └─────────────┘     └──────────────┘
       │                                        │
       └────────────────┬───────────────────────┘
                        ▼
                ┌──────────────┐
                │  PostgreSQL  │
                │  (jobs tbl)  │
                └──────────────┘
```

### Job Flow

1. **Card created** → PostgreSQL job row (status=pending) + enqueue to Redis
2. **Worker claims** → job status=processing, attempts incremented
3. **Success** → job status=completed, card.image_url updated
4. **Failure** → RQ auto-retries with backoff (1min, 2min, 5min)
5. **Max retries hit** → exception handler syncs failure to PostgreSQL

### Bulletproof Guarantees

Jobs **never** get stuck in "processing" state indefinitely:

- **RQ timeout**: 5 minutes max per job attempt
- **Auto-retry**: Up to 3 retries with exponential backoff [60s, 120s, 300s]
- **Failure sync**: RQ exception handler marks PostgreSQL job as failed after all retries
- **Stale reclaim**: Jobs processing >10 min can be reclaimed (fallback for edge cases)

### Queues

| Queue | Purpose | Concurrency |
|-------|---------|-------------|
| `images` | Image generation (Runware) | Unlimited |
| `audio` | Audio generation (ElevenLabs) | 3 workers max (API limit) |

### Deployment (Railway)

Run separate services for each queue to respect API rate limits:

```
Service: worker-audio
  Command: rq worker audio --with-scheduler
  Replicas: 3  (ElevenLabs concurrent request limit)

Service: worker-images
  Command: rq worker images
  Replicas: N  (scale as needed, Runware is generous)
```

**Important**: Do NOT run combined `rq worker images audio` in production.
Each worker listening to both queues can cause 429 errors when multiple
workers grab audio jobs simultaneously.

### Attempt Tracking

The `jobs.attempts` column tracks how many times a job has been tried:
- Incremented on each claim
- Visible in UI for debugging
- Jobs show "Failed after N attempts" when max retries exhausted
