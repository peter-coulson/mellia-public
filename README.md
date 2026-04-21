# Mellia

Vocabulary flashcard platform built around the "create your own memory" idea: users pair a word with a short personal prompt, and Mellia generates a stylised image plus native-voice audio so the mental image is already formed before the first review. Cards are scheduled through an Anki-style algorithm (learning steps + SM-2-derived review phase).

Built as a solo project in January 2026 over roughly two weeks during the Founders Inc Artifact Program. Shipped end-to-end: Stripe subscriptions, Supabase auth, a PostgreSQL + Redis backend on Railway, a React 19 frontend on Cloudflare Pages, and a media pipeline calling Runware (images), ElevenLabs (TTS), and Gemini (enrichment). Five languages live: Spanish, German, French, Italian, Portuguese.

## Architecture

**Monorepo:** Python backend (FastAPI) + React 19 / TypeScript frontend (Vite) + a shared landing page in the same frontend app. Background media generation runs on RQ workers talking to Redis.

```
Browser (React)  ─▶  FastAPI (Railway)  ─▶  PostgreSQL (Railway)
                           │
                           ├─▶  Redis  ─▶  RQ workers
                           │                 │
                           │                 ├─ ElevenLabs (TTS)
                           │                 └─ Runware (images)
                           │
                           ├─▶  Supabase (JWT auth)
                           ├─▶  Stripe (subscriptions + webhooks)
                           └─▶  Cloudflare R2 (generated media + dictionaries)
```

### Backend (`src/`)

```
src/
├── api/                    # FastAPI transport layer (routes + models + dependencies)
│   └── routes/             # Thin route handlers — business logic lives in services
├── auth/
│   └── supabase.py         # JWT verification (JWKS preferred, legacy HS256 fallback, dev-mode bypass)
├── card/                   # Card CRUD, status computation, prompt handling
├── config/
│   ├── app.py              # Image styles, frontend config aggregation
│   └── languages.py        # Per-language settings, ElevenLabs voices, IPA region profiles
├── data/
│   ├── db.py               # psycopg2 connection factory
│   ├── rate_limiting.py    # Per-user rolling window limits
│   └── schema.sql          # Single source of truth for the schema
├── deck/                   # Deck-per-language ownership model
├── dictionary/             # Wiktextract streaming loader + sense grouping + regional IPA selection
├── enrichment/             # Gemini-driven definitions + example sentences, with cache layer
├── export/                 # Anki .apkg export (genanki)
├── jobs/
│   ├── rq_client.py        # Enqueue helpers for image/audio queues
│   ├── rq_worker.py        # Worker entrypoint used by Railway
│   └── tasks.py            # The actual background jobs
├── media/                  # Orchestrates image + audio generation per card
├── preferences/            # Per-user, per-language preferences (voice, region, style)
├── providers/              # External API clients behind Protocol interfaces
│   ├── elevenlabs.py       # TTS
│   └── runware.py          # Image generation
├── queue/                  # Word queue: frequency baseline + priority list + skip tracking
├── review/                 # Review session service (pulls due cards, records answers)
├── srs/
│   └── scheduler.py        # Anki-style learning steps + SM-2 review phase
├── storage/
│   └── r2.py               # Async aioboto3 client for Cloudflare R2
└── subscription/           # Stripe Checkout, billing portal, webhook handling
```

### Key design decisions

The headline artefact for understanding this codebase is [`docs/DECISIONS.md`](docs/DECISIONS.md) — ~750 lines of design rationale covering every non-obvious choice. The summary:

**Sense grouping, not raw senses.** Wiktionary lists dozens of senses per common word (47 for Spanish *llamar*). Mellia clusters these into 3–4 meaningfully distinct "card meanings" using a deterministic grouping algorithm, so users aren't asked to memorise a dictionary. Grouping happens once at dictionary ingest and is stored.

**Card status is computed, not stored.** The same six-state machine (`pending` → `learning` → `active` → `mature`, plus `relearning` and error states) is derived from a card's `learning_step`, `interval_days`, and media state. This avoids an entire class of "state out of sync with data" bugs.

**Two queue pools: priority + baseline.** Users learn by frequency (`baseline`) but can pin specific words to a `priority` list processed first. Priority is FIFO; the baseline is always frequency-ordered. There is deliberately no general reordering — simpler mental model, simpler code.

**Provider-agnostic media pipeline.** `providers/` defines Protocol interfaces; Runware and ElevenLabs each implement them. Media generation is queued (RQ/Redis), audio files are shared across users by content hash, and images are user-specific. Two audio workers (ElevenLabs rate limits) + N image workers (Runware is generous).

**Supabase for auth, not for data.** Supabase only issues/verifies JWTs. All application data lives in PostgreSQL. This keeps Postgres as the single authoritative store and keeps backup/restore straightforward.

**Grandfather + Stripe Checkout.** Early users are flagged `is_grandfathered = TRUE` in the users table. Everyone else hits Stripe Checkout; webhooks reconcile subscription state back into Postgres. Access checks are a two-line function: grandfathered OR active-subscription.

### Frontend (`frontend/`)

React 19 + TypeScript + Vite, state via Zustand, server cache via TanStack Query, routing via react-router-dom. UI is styled with a deliberately hand-drawn aesthetic (wired-elements + custom "sketchy" components).

```
frontend/src/
├── api/            # Typed fetch wrappers per backend resource
├── components/     # Atomic + feature components, including landing page
├── hooks/          # Custom React hooks
├── lib/            # Supabase client, shared utilities
├── pages/          # Top-level pages (Landing, Subscribe, Review, etc.)
├── routes.tsx      # Route definitions
├── stores/         # Zustand stores (auth + UI state)
├── styles/         # Global CSS + theme tokens
└── types/          # Shared TypeScript types
```

Auth in dev mode is bypassed when the backend is on localhost (enforced client-side in `frontend/src/api/client.ts` — non-localhost backends refuse dev mode even if it's requested).

## Setup

### Prerequisites

- **Python 3.11+** (3.12 in production) managed via [uv](https://github.com/astral-sh/uv)
- **Node 20+** with [pnpm](https://pnpm.io) for the frontend
- **PostgreSQL 15+** and **Redis** locally (or Docker)

### Backend

```bash
uv sync
cp .env.example .env
# Fill in the secrets — see .env.example for every variable and where to get it.

# Create the database and apply the schema
createdb spanish_cards
psql spanish_cards -f src/data/schema.sql

# Optional: load a dictionary (requires R2_DICTIONARIES_URL pointing at a
# bucket hosting the pre-processed wiktextract JSONL files).
python -m src.dictionary.loader --language es

# Run the API + workers + Redis (macOS convenience target)
make dev
```

In dev mode the API accepts `Authorization: Bearer dev` and treats every request as the `DEV_USER_EMAIL` account.

### Frontend

```bash
cd frontend
pnpm install
cp .env.example .env.local
# Point VITE_API_URL at your local backend; fill in VITE_SUPABASE_* if testing real auth.
pnpm dev
```

### Tests

```bash
uv run pytest                # Backend (integration tests use a local Postgres)
cd frontend && pnpm test     # Frontend (vitest)
```

## Documentation

| Document | Description |
|----------|-------------|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System design, infrastructure, key patterns |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Full design rationale — the primary reference |
| [`docs/DATA_QUALITY.md`](docs/DATA_QUALITY.md) | Enrichment QA approach and known failure modes |
| [`docs/ERROR_STATES.md`](docs/ERROR_STATES.md) | How failure modes map to UI and recovery paths |
| [`docs/EXPANSION.md`](docs/EXPANSION.md) | Adding a new language end-to-end |
| [`docs/FRONTEND.md`](docs/FRONTEND.md) | UI conventions, component catalogue, design tokens |
| [`DEPLOYMENT.md`](DEPLOYMENT.md) | Railway topology (API + workers + Redis + Postgres) |
| `CLAUDE.md` | Quick file map used during development with Claude Code |

OpenAPI reference: run `uvicorn src.api.main:app` and visit `/docs`.

## Spaced repetition

Two-phase Anki-style scheduler in `src/srs/scheduler.py`:

**Learning phase** — new cards cycle through short intervals (1 minute → 10 minutes → graduate):

| Rating | Effect |
|--------|--------|
| Again | Reset to step 0 |
| Hard  | Repeat current step |
| Good  | Advance one step (graduate on the final step) |

**Review phase** — graduated cards use day-based intervals with a per-card ease factor:

| Rating | Effect |
|--------|--------|
| Again | Lapse → relearning, ease − 0.2 |
| Hard  | Interval × 1.2, ease − 0.15 |
| Good  | Interval × ease |

Cards progress through `pending` → `learning` → `active` → `mature` (interval ≥ 21 days). All transitions are derived in `src/card/status.py`.

## Rate limiting

Media-generating endpoints are rate-limited per user with a rolling-window table in Postgres:

- Card creation: 20 / hour
- Media regeneration: 10 / hour

Responses return `429 Too Many Requests` with a `Retry-After` header.
