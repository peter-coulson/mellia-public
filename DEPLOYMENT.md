# Railway Deployment

## Topology

The production deployment runs on Railway as a single project with the following services:

**API:**
- `<your-app>.up.railway.app` — FastAPI backend

**Data stores:**
- PostgreSQL (Railway managed) — application data
- Redis (Railway managed) — RQ job queue

**Workers (5 total, separated by queue to respect external rate limits):**
- `audio-worker-1` (queue `audio`, runs the RQ scheduler)
- `audio-worker-2` (queue `audio`)
- `general-worker-1` (queue `images`)
- `general-worker-2` (queue `images`)
- `general-worker-3` (queue `images`)

## Environment Variables

All of the below must be set on the API service and on each worker service. See `.env.example` for the full list with comments on where each value is issued.

- `RUNWARE_API_KEY` — image generation
- `ELEVENLABS_API_KEY` — TTS
- `GOOGLE_API_KEY` — Gemini enrichment
- `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `R2_PUBLIC_URL` — Cloudflare R2
- `DATABASE_URL` — Postgres (provided by Railway)
- `REDIS_URL` — Redis (provided by Railway)
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID_MONTHLY`, `STRIPE_PRICE_ID_YEARLY` — Stripe
- `SUPABASE_URL`, `SUPABASE_JWT_SECRET` (or JWKS) — auth

## Operations

Common Railway CLI commands:

```bash
railway logs --deployment                               # View logs
railway logs --deployment --filter "@level:error"       # Filter errors
railway deployments                                     # List deployments
railway status                                          # Check status
railway variables set KEY=value                         # Set variables
```

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                 Railway Project                      │
├─────────────────────────────────────────────────────┤
│                                                       │
│  ┌─────────────────┐     ┌──────────────┐          │
│  │  Backend API    │────▶│    Redis     │          │
│  │  (main service) │     │   (plugin)   │          │
│  └─────────────────┘     └──────────────┘          │
│         │                       ▲                    │
│         │                       │                    │
│         ▼                       │                    │
│  ┌─────────────────┐           │                    │
│  │  PostgreSQL     │           │                    │
│  │  (managed)      │           │                    │
│  └─────────────────┘           │                    │
│                                 │                    │
│  ┌─────────────────┐           │                    │
│  │ Audio Worker 1  │───────────┘                    │
│  │ (queue: audio)  │  ┌──────────────┐             │
│  └─────────────────┘  │              │             │
│                        │  Job Queues  │             │
│  ┌─────────────────┐  │  - audio     │             │
│  │ Audio Worker 2  │──│  - images    │             │
│  │ (queue: audio)  │  │              │             │
│  └─────────────────┘  └──────────────┘             │
│                                 │                    │
│  ┌─────────────────┐           │                    │
│  │ Image Worker    │───────────┘                    │
│  │ (queue: images) │                                │
│  └─────────────────┘                                │
│                                                       │
└─────────────────────────────────────────────────────┘
```

## Queue Isolation Rationale

**Audio queue (2 workers max):**
- ElevenLabs enforces 2–3 concurrent requests per API key
- Exceeding that returns 429 rate-limit errors
- Two dedicated workers stay inside the limit

**Images queue (unlimited workers):**
- Runware's rate limits are generous
- Workers can scale for throughput without hitting rate limits

## Testing After Setup

1. **Check all services are running:**
   ```bash
   railway status
   ```

2. **Test health endpoint:**
   ```bash
   curl https://<your-app>.up.railway.app/api/health
   ```

3. **Verify Redis connection:**
   Check worker logs for "Connected to Redis"

4. **Test job processing:**
   Create a card via API -> Check worker logs for job processing

## Cost Optimization

**Hobby Plan Limits:**
- $5/month credit
- 500 hours execution time
- Keep idle services to minimum

**Recommendations:**
- Use 1 image worker initially (scale up if needed)
- Audio workers are essential (keep 2)
- Consider volume for database persistence
- Monitor usage in Railway dashboard

## Troubleshooting

**Workers not processing jobs:**
- Check `REDIS_URL` is set on worker services
- Verify Redis plugin is running
- Check worker logs: `railway logs -s audio-worker-1`

**Database connection issues:**
- Check `DATABASE_URL` is set correctly on all services
- Verify PostgreSQL plugin is running in Railway dashboard

**Rate limit errors (429):**
- Audio: Ensure only 2 audio workers exist
- Images: Shouldn't happen, but can reduce workers if it does

**CORS errors from frontend:**
- Add `FRONTEND_URL` to backend environment variables
- Ensure it matches Cloudflare Pages domain exactly
