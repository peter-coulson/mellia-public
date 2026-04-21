# Design Decisions

> For current file structure and quick reference, see `CLAUDE.md` in project root.
> For system architecture and data flow, see `ARCHITECTURE.md`.

This document records design decisions and their rationale. It serves as historical context for why the system works the way it does.

## Resolved Decisions

### Authentication Provider
**Decision:** Supabase (Google OAuth + magic link)

Supabase handles all auth complexity. Backend just verifies JWTs.

### Database
**Decision:** PostgreSQL on Railway

Production-grade relational database with proper concurrency support, connection pooling, and managed hosting.

**Historical note:** Originally SQLite on Railway volume. Migrated to PostgreSQL for better concurrent access from multiple workers, proper transaction isolation, and Railway's managed PostgreSQL offering.

### Image Generation
**Decision:** Runware API with FLUX.2 klein model

- $0.0006/image
- Sub-second generation
- 4 preset styles (ghibli, simpsons, rick_morty, marvel_comic)

### Queue Visibility
**Decision:** Browsable queue with meanings

User can scroll through queued words and see:
- Word + frequency rank + number of cards that would be generated
- Click a word to see the specific sense groups (card previews)
- Remove individual words or specific sense groups from the queue

### Queue Customization
**Decision:** Priority list, no reordering

Users can add words to a "priority" list that is processed before the frequency baseline. This handles:
- "I heard this word in a song, want to learn it sooner"
- "I want to add a word not in my current range"

Study order: `[Priority words] + [Baseline - skipped - processed - priority]`

Priority words are processed in FIFO order (oldest added first). When a priority word is removed, it returns to its natural frequency position in the baseline.

No general queue reordering. This keeps the model simple:
- Priority section: user-controlled, shows words they explicitly added
- Baseline section: frequency-ordered, predictable

Rejected alternatives:
- Full drag-and-drop reordering: too complex, position tracking overhead
- "Learn sooner/later" buttons with offset: creates confusing intermediate states
- Zipf score display: adds cognitive load without clear benefit for users

### Delete Behavior
**Decision:** Delete returns word to queue

- Delete a card → word is unprocessed again → appears in queue
- Skip is for "I don't want to learn this word"
- Delete is for "I made this card wrong, let me redo it"

### Media Generation
**Decision:** Inline generation on prompt save

Media (image + audio) is generated synchronously when the user saves a prompt. No job queue, no polling.

Rationale:
- Runware image generation is sub-second
- ElevenLabs TTS is fast
- Eliminates job tracking infrastructure
- Simpler mental model for users

### Spaced Repetition
**Decision:** Browser-based SRS with Anki-style SM-2 algorithm and learning steps

Instead of syncing cards to Anki, the app provides built-in spaced repetition with the same learning steps mechanism Anki uses.

**Why not Anki?**
- Requires Anki desktop to be running
- AnkiConnect addon setup is friction for users
- Does not work with AnkiWeb directly (no public API)
- Sync state management adds complexity

**Why Anki-style SM-2 with learning steps?**
- Industry standard, proven effective
- Learning steps solve the "fail once, wait until tomorrow" problem
- Failed cards cycle in the same session (1m → 10m) until learned
- Three-button rating (Again/Hard/Good) is intuitive

**Card status flow:**
```
pending → learning → active → mature
```

**SRS fields on cards:**
- `learning_step` (0, 1, ... for learning; NULL = graduated)
- `ease_factor` (1.3-3.0, default 2.5)
- `interval_days` (current interval, review phase only)
- `next_review_at` (when due - can be minutes or days from now)
- `streak` (denormalized: consecutive Good ratings)

### Learning Steps
**Decision:** Anki-style two-phase scheduling

New cards go through a learning phase with short intervals before graduating to day-based review.

**Configuration:**
- Learning steps: [1, 10] minutes
- Graduating interval: 1 day
- Relearning steps: [10] minutes (when review card lapses)

**How it works:**
1. New card starts at learning_step=0
2. Good advances to next step; Again resets to step 0; Hard repeats current step
3. After passing final step, card graduates (learning_step=NULL, interval=1 day)
4. Failed review cards enter relearning (learning_step=0) before returning to review

**Benefits:**
- Failed cards don't wait until tomorrow - see them again in 1 minute
- Multiple exposures in a session before committing to memory
- Same mechanism Anki uses, well-tested over years

**Rejected alternative:** Pure day-based scheduling (original design). This caused the "fail once, wait until tomorrow" problem where failed cards couldn't be practiced immediately.

### Image Prompt Workflow
**Decision:** Manual prompts, required at card creation

User writes every image prompt manually. Prompt is required — cards cannot be created without a prompt.

Rationale:
- AI suggestions cost money per card
- Prompts need to be visual, not linguistic
- Bad prompts waste image generation budget
- Requiring prompt at creation eliminates the `pending_prompt` status
- Simpler state machine: `pending → learning → active → mature`

### Error Recovery
**Decision:** Image required, audio tracked separately, no blocking

When generating media (image + audio), each can succeed or fail independently.

- Image required: Card stays at `pending` until image succeeds
- Audio failures tracked via `audio_error` field (existence checked lazily against R2)
- Error fields store failure messages for targeted regeneration
- Users can skip failed cards and continue creating new ones
- Browse Cards shows pending/failed cards for later attention
- No blocking: never prevent user from continuing their workflow

### Multi-user Support
**Decision:** Multi-user from the start

All tables include `user_id`. Each user has their own:
- One vocabulary deck per language
- Skipped words/cards (per-language)
- Priority queue (per-language)
- Preferences

No deck sharing between users in MVP.

### One Deck Per Language
**Decision:** Each user has exactly one vocabulary deck per language

Schema enforces `UNIQUE(user_id, language)` on decks table.

Rationale:
- Queue, skipped words, and priority list are all per-language
- Having multiple decks per language creates confusion (shared curriculum but separate cards)
- Vocabulary learning is per-language, not per-topic
- Future grammar decks will be a separate structure, not word-based

### Frequency Data
**Decision:** Top 5k words per language using wordfreq library

Baseline queue uses frequency-ordered word list (5,000 words per language). Generated from `wordfreq` Python library, intersected with dictionary words.

- Run `./scripts/generate_frequency.sh` to generate `frequency/es.json`, `frequency/de.json`
- Upload to R2 once, static data
- Users can add any dictionary word via priority list (not limited to 5k)

### Data Storage Strategy
**Decision:** Store static data, compute settings-dependent data

Cards store content that doesn't change based on user preferences:
- `word`, `translations`, `definition`, `example`, `type` (static content)
- `image_url` (generated per-card since prompts are user-written)

Cards do NOT store settings-dependent data:
- `ipa` - Looked up live from dictionary based on user's pronunciation region
- `audio_url` - Computed from word/sentence + user's voice preference

**Why?**
- Changing pronunciation region updates IPA on ALL cards instantly
- Changing voice updates audio URLs on ALL cards instantly
- No stale data when preferences change
- No migration needed when user changes settings

### Shared Audio Storage
**Decision:** Audio files shared across all users

Audio is stored with deterministic keys based on content:
```
audio/{language}/{voice_id}/words/{word}.mp3
audio/{language}/{voice_id}/sentences/{hash}.mp3
```

This means:
- 1000 users learning "hola" with Dorothy = 1 audio file, not 1000
- Generation checks if file exists before calling ElevenLabs
- Massive cost savings on TTS API calls

**Why not share images?**
Images are generated from user-written prompts, so they're unique per card. Audio is just TTS of the word/sentence text, which is deterministic.

### Per-Language Preferences
**Decision:** Language settings are per-language, not global

Users can have different pronunciation regions and voices for different languages:
- Spanish deck: Colombian accent, Dorothy voice
- German deck: Standard German, Bill voice

Global preferences are currently empty (reserved for future use). All settings are stored per-language in `user_language_preferences` table.

### Sense Group Identification
**Decision:** Use stable hash for sense group tracking

Sense groups are identified by a hash of `word + sorted translations`:
```
sense_group_id = sha256("hacer:to do,to make").slice(0, 12)
```

This allows stable tracking for:
- Skipped cards (by sense_group_id, not string matching)
- Card creation (which sense group became which card)
- Word processing completion (which groups are handled)

### Soft Delete with Cascade Restore
**Decision:** Soft delete for decks and cards with recoverable trash

All deletes are soft deletes using a `deleted_at` timestamp column:

```sql
ALTER TABLE decks ADD COLUMN deleted_at TIMESTAMP;
ALTER TABLE cards ADD COLUMN deleted_at TIMESTAMP;
```

**Delete behavior:**
- **Delete card**: Set `card.deleted_at = NOW()`
- **Delete deck**: Set `deck.deleted_at = T`, then set `card.deleted_at = T` for all non-deleted cards in that deck

**Restore behavior:**
- **Restore card**: Clear `card.deleted_at` (only if deck is NOT deleted)
- **Restore deck**: Clear `deck.deleted_at`, clear `card.deleted_at` for cards where `deleted_at = deck.deleted_at`

**Why same timestamp for cascade?**
Cards deleted with a deck share the deck's timestamp. This allows:
1. Restoring a deck to also restore cards deleted WITH it
2. Cards deleted individually (before deck deletion) stay deleted
3. Simple query: `WHERE deleted_at = deck_deleted_at`

**Query filtering:**
All active queries include `WHERE deleted_at IS NULL`.

**Recently Deleted screen:**
- Shows deleted decks (with cascade-deleted card count)
- Shows individually deleted cards (from active decks only)
- Cards from deleted decks cannot be restored individually—restore the deck first
- Auto-purge after 30 days (future background job)

**Deck naming:**
Decks are auto-named "{Language} Vocabulary" (e.g., "Spanish Vocabulary"). No user-editable name field since there's one deck per language per user.

### Rate Limiting
**Decision:** Exponential backoff, not hard daily limits

Media generation endpoints use increasing cooldowns:
- First attempt: allowed
- Subsequent attempts: 5s → 10s → 20s → 40s → ... (up to max)
- Resets after period of inactivity

This prevents abuse while allowing legitimate retries.

### Card Status Storage
**Decision:** Pure computed status (no status column)

All statuses are derived from card fields:

| Status | Condition |
|--------|-----------|
| `pending` | `image_url IS NULL` |
| `learning` | `image_url IS NOT NULL AND learning_step IS NOT NULL` |
| `active` | `learning_step IS NULL AND interval_days < 21` |
| `mature` | `learning_step IS NULL AND interval_days >= 21` |

Benefits:
- No status column to update or keep in sync
- Status always consistent with actual card state
- Zero state transitions require explicit status updates
- Queries use same logic as application code
- Learning phase naturally captured by `learning_step IS NOT NULL`

### Word Processing Completion
**Decision:** Word exits queue when all sense groups are handled

A word is "fully processed" when every sense group is either:
- A card (created by user)
- Skipped (user chose to skip that meaning)

This means creating one card doesn't remove the word from queue unless it's the only sense group. User must explicitly handle each meaning.

**Performance optimization:** Sense group counts and IDs are pre-computed during dictionary indexing, so queue checks are O(1) database lookups instead of running the grouping algorithm.

### Unified Skip Table
**Decision:** Single `skipped` table for both words and sense groups

Instead of separate `skipped_words` and `skipped_cards` tables, use one table with nullable `sense_group_id`:

```sql
CREATE TABLE skipped (
  user_id TEXT NOT NULL,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_group_id TEXT,        -- NULL = whole word, populated = specific sense
  translations TEXT,          -- Human-readable, NULL for whole word
  PRIMARY KEY (user_id, language, word, COALESCE(sense_group_id, ''))
);
```

Benefits:
- Single table, single query pattern, single API shape
- Type (`word` vs `card`) inferred from `sense_group_id` presence
- Simpler restore/delete operations

### Denormalized Streak
**Decision:** Store streak on card, update after each review

Instead of computing streak by querying reviews table:
```python
def update_streak_after_review(card_id: int, rating: int):
    if rating == 3:  # Good
        db.execute("UPDATE cards SET streak = streak + 1 WHERE id = ?", (card_id,))
    else:  # Again or Hard resets streak
        db.execute("UPDATE cards SET streak = 0 WHERE id = ?", (card_id,))
```

Benefits:
- O(1) read instead of scanning reviews
- Eliminates N+1 query problem for card lists
- Always consistent (updated atomically with review)

### Rate Limit Cleanup
**Decision:** Automatic cleanup on startup

Rate limit records are deleted when older than 7 days:
```python
@app.on_event("startup")
async def startup():
    db.execute("DELETE FROM rate_limits WHERE last_attempt_at < datetime('now', '-7 days')")
```

Benefits:
- Prevents table bloat from inactive users
- No separate cron job needed
- Index on `last_attempt_at` makes cleanup fast

### Separate Error Columns
**Decision:** Keep `image_error` and `audio_error` as separate columns

Two TEXT columns for error messages rather than a single JSON `media_errors` field.

**Rationale:**
- Only 2 media types exist (image, audio) — no indication this will grow
- SQL filtering is cleaner: `WHERE image_error IS NOT NULL` vs JSON extraction
- Native PostgreSQL types, no parsing overhead
- Already implemented and working

**Rejected alternative:** Single `media_errors` JSON field. Over-engineered for 2 fields, adds parsing complexity without benefit.

### Denormalized Language on Cards
**Decision:** Keep `language` column on cards table, denormalized from deck

```sql
CREATE TABLE cards (
  deck_id INTEGER NOT NULL REFERENCES decks(id),
  language TEXT NOT NULL,  -- Denormalized from deck
  ...
);
```

**Rationale:**
- Enables direct index on `(user_id, language, word)` without JOIN
- Query `WHERE language = 'es'` is simpler and faster than joining to decks
- Storage cost is ~3 bytes per card — negligible

**Validation:** A PostgreSQL trigger ensures `card.language` matches `deck.language` on INSERT. This catches bugs at the database level.

**Important constraint:** Deck language is **immutable** after creation. This makes denormalization safe — no sync issues possible. If a user needs to change languages, they create a new deck.

**Rejected alternative:** Always JOIN to deck for language. Adds query complexity for every card lookup with no benefit given immutability.

### Duplicate Cache Patterns
**Decision:** Keep separate cache implementations for now

Two caches (`next_sense_cache`, `next_review_cache`) have similar TTL logic but are implemented separately.

**Rationale:**
- Only 2 caches — extraction saves ~15 lines, not worth the indirection
- Each has different invalidation triggers and key structures
- "Rule of three" — extract shared abstraction when a third cache is needed
- Documentation is planning phase; implementation may vary

**Future:** If a third prefetch cache is added, extract a shared `TTLCache` class.

### Frontend Stack
**Decision:** React (Vite) + Capacitor

React SPA built with Vite, wrapped with Capacitor for mobile.

**Why React + Vite (not Next.js):**
- Already have FastAPI backend—no need for Next.js API routes
- Static SPA deploys anywhere (Vercel, Cloudflare Pages, Netlify)
- Simpler build, faster dev server
- Same React skills transfer to React Native if needed later

**Why Capacitor (not React Native):**
- Wrap existing web app—no rewrite required
- Ship web first, add mobile when ready
- Incremental native features via Swift/Kotlin plugins
- Single codebase until native-first is justified

**Mobile-first approach:**
- Design for phone screens from day one (single column, 44px touch targets, no hover)
- Test in browser devtools mobile view during development
- Capacitor wrap will be seamless if web UI already works on mobile

**Deferred decisions:**
- State management: likely React Query (API cache) + Zustand (UI state)
- Capacitor plugins: add as needed (push notifications, offline sync)

### Visual Design System
**Decision:** Warm paper-like aesthetic with CSS custom properties

See FRONTEND.md "Visual Design System" section for full specification.

**Key choices:**
- Typography: Fraunces (brand) + Nunito (UI)
- Colors: Warm cream background (#FEF9F3), warm orange accent (#D68C4E)
- Texture: Subtle SVG noise grain (opacity 0.08)
- Shadows: Warm brown tones, not pure black
- Styling approach: CSS custom properties with CSS modules or vanilla CSS

**Deployment:**
- Web: Cloudflare Pages or Vercel (static)
- Mobile: Capacitor build → App Store / Play Store (when ready)

### Navigation
**Decision:** Sidebar menu, no bottom bar, no dashboard

Navigation uses a slide-out sidebar accessed via hamburger icon (≡) in top-left:
- Web: Sidebar pushes main content right
- Mobile: Sidebar pushes main content off-screen (dimmed, tap to close)

**Menu items:**
- Decks (home)
- Browse Cards
- Queue
- Skipped
- Settings

**Rationale:**
- Clean, minimal UI - no persistent navigation bar taking space
- Same pattern works web and mobile
- All secondary features accessible but not in the way of daily habit
- Two taps max to any feature

**Rejected alternatives:**
- Bottom tab bar: Takes up space, limits to 3-5 top-level items
- Top menu bar: Clutters header, doesn't work well on mobile
- Dashboard page: Extra step before reviewing, adds friction to daily habit

### Home Screen
**Decision:** Deck list is the home screen

Home screen (`/`) shows all user's decks as tappable tiles:
- Tap deck tile → start review session
- [+ Add] button per deck → add words to that deck
- No separate dashboard with stats and action buttons

**Each deck tile shows:**
- Deck name
- Due count or "✓ caught up"
- Total card count

**Rationale:**
- Designed for multiple decks as the primary use case
- One tap to start reviewing - minimal friction
- Context-aware: due cards show "Review →", caught up shows "Add words"
- Logo and branding at top, content below

### Review Simplification
**Decision:** Simple rating buttons without interval previews

Rating buttons show only labels: `[Again] [Hard] [Good]`

No interval previews (like `<1m`, `1d`, `6d`) on buttons.

**Rationale:**
- Exposes algorithm internals that most users don't need to see
- Cleaner visual design
- Users learn the system through experience, not by reading numbers
- Removes cognitive load during review sessions

### Queue Structure
**Decision:** Priority section + frequency-ordered baseline

Queue shows two sections:
1. **Priority** — user-added words (shown in full, FIFO order)
2. **Baseline** — frequency-ordered words (paginated)

**Actions:**
- Skip word (removes from queue)
- Add word to priority (search and insert)
- Tap word to see sense groups

**Rationale:**
- Priority section gives users visibility into words they explicitly added
- Baseline provides predictable frequency-based progression
- Clear mental model: "my words first, then frequency order"
- API returns both sections, UI shows both sections

### Unified Dropdown Filters
**Decision:** Consistent dropdown pattern across all list screens

Browse Cards, Queue, and Skipped all use the same filter pattern:
- Dropdown button at top of list
- Opens as overlay (doesn't take header space)
- Remembers last selection

**Filter dimension varies by screen:**
- Browse Cards: filter by deck
- Queue: filter by language
- Skipped: filter by language

**Rationale:**
- Consistent UX across all secondary screens
- Dropdown doesn't waste vertical space
- Same component, different data source

---

### One Sense at a Time
**Decision:** Queue returns single sense, not all senses for a word

`GET /api/queue/next` returns one sense at a time. User either creates a card (with prompt) or skips to the next sense.

Benefits:
- Simpler UI: one decision at a time
- No frontend state tracking "selected" senses
- Clear linear flow through vocabulary
- Easier to implement and reason about

Rejected alternative: showing all senses and letting user pick which ones to create cards for. This adds complexity without clear benefit.

### Unified Card Editor
**Decision:** Single component for create, edit, and regenerate

The Card Editor is one component used from multiple entry points:
- Add Words flow → create new card
- Browse Cards → edit existing card
- Confirmation screen → regenerate image

Benefits:
- Less code to maintain
- Consistent UX across all entry points
- Same validation logic everywhere

### Confirmation Screen
**Decision:** UI only, not a database state

After creating a card, user sees a confirmation screen showing the generated image. This is purely UI — there is no `confirmed` field in the database.

Rationale:
- The card being ready for review IS the confirmation
- Adding `confirmed_at` creates orphan states (unconfirmed cards sitting forever)
- Blocking UX ("confirm before continuing") is frustrating
- If user abandons, card exists and appears in reviews later
- User can delete from Cards list if unwanted

### No Blocking on Failures
**Decision:** Never block user from continuing

Users can create new cards even if:
- Previous card is still generating (pending)
- Previous card failed generation

Rationale:
- If Runware is slow/down, user shouldn't be stuck
- Failed cards can be fixed later from Browse Cards
- "Skip for now" is always available

### Translation Quality Filtering
**Decision:** Query-time filtering with language-specific and universal filters

Dictionary translations contain noise from Wiktionary extraction: domain labels ("mathematics", "physics"), grammar metadata ("feminine", "gerund"), and language leakage (German words appearing as "English translations").

**Architecture:**
- **Load time** (`sense_grouping.py`): Structural filtering (cross-references, pos=character)
- **Query time** (`translation_filters.py`): Config-based filtering (updated without DB reload)

**Filter categories:**
| Category | Scope | Examples | Count |
|----------|-------|----------|-------|
| HOMOGRAPHS | Spanish only | pero, si, la, el, mi | ~14 |
| GRAMMAR_TERMS | Universal | feminine, gerund, indicative | ~45 |
| DOMAIN_LABELS | Universal | mathematics, music, law, computing | ~45 |
| GERMAN_FUNCTION_WORDS | German only | haben, sein, der, die, machen | ~100 |

**Why query-time filtering?**
- Changes take effect immediately (no DB reload)
- Easy to adjust based on user feedback
- Single location for all filtering logic
- Low performance cost (set membership check)

**Self-translation filtering:**
Words appearing as their own translations (e.g., "animal" → "animal") are filtered when source_word is provided. This catches cognates that leaked through extraction.

**What's NOT filtered:**
- Valid English words that look like German: "tag", "kind", "art", "gift" (these ARE English)
- Cognates with different meanings (context-dependent)

**Audit methodology:** LLM-powered review of first 2000 words per language identified filter candidates. Verification showed 100% coverage of domain labels/grammar terms (Spanish) and German word leakage (German).

### Job Processing with RQ
**Decision:** Use RQ native retry and failure handling

Media generation jobs use Redis Queue (RQ) with automatic retry:
- **Retry policy**: 3 attempts with exponential backoff (1min, 2min, 5min)
- **Timeout**: 5 minutes per job attempt
- **Failure sync**: RQ exception handler marks PostgreSQL job as failed after all retries
- **Attempt tracking**: `jobs.attempts` column tracks retry count

**Why RQ native features?**
- Industry-standard approach for queue-based systems
- No custom infrastructure for timeout/retry/heartbeat
- Automatic handling of worker crashes (job times out, RQ retries)
- Clean separation: RQ handles queuing, PostgreSQL tracks job metadata

**Job lifecycle:**
```
pending → processing → completed
                    ↘ (retries) → failed
```

**Guarantees:**
- Jobs never stuck in "processing" — RQ timeout + auto-retry ensures termination
- Transient failures auto-recover — network blips, API rate limits handled by retry
- Clear failure state — after 3 retries, job marked failed with error message
- User can retry — failed jobs show retry button in UI

**Rejected alternatives:**
- Custom heartbeat monitoring: RQ timeout handles this
- Scheduled cleanup task: Exception handler syncs failures immediately
- Lease renewal: RQ's timeout model is simpler and equally robust

### Pricing Model
**Decision:** Paid-only, no free tier

| Plan | Price | Effective Monthly |
|------|-------|-------------------|
| Monthly | $7.99/month | $7.99 |
| Annual | $71.99/year | $5.99 ("3 months free") |

**Rationale:**
- Validates willingness to pay early — need signal before building more
- Filters for serious language learners who will actually use it
- Premium positioning — quality product, not a toy
- Simplicity — no freemium conversion funnel to optimize

**Why no free trial:**
- Landing page interactive demo lets users create a test card (not saved)
- Card showcase carousel demonstrates quality across languages/styles
- Users can evaluate the product before paying
- Avoids "try then forget" users who never convert

**Why no free tier:**
- AI image generation has real per-card costs
- Free users dilute feedback signal (not the target audience)
- Anki users already pay for tools ($25 iOS app, $5/month AnkiHub)

**Price positioning:**
- Below Memrise/Babbel ($8-15/month)
- Above AnkiHub ($5/month)
- Competitive with Duolingo Super annual ($60-84/year)

**Annual discount framing:**
- "3 months free" is clearer than "25% off"
- Users immediately understand the value
- $5.99 effective monthly is a clean number

**Deferred:**
- Lifetime option — may add later once sustainability is proven
- Team/family plans — not relevant for MVP

### Stripe Subscription Integration
**Decision:** Stripe Checkout with webhook-based status updates

**Architecture:**
- Stripe Checkout handles payment UI (no custom payment forms)
- Webhooks update subscription status in PostgreSQL
- Frontend polls `/api/subscription/status` after checkout redirect
- Grandfathered users bypass paywall entirely

**Webhook events:**
| Event | Action |
|-------|--------|
| `checkout.session.completed` | Create subscription, store customer ID |
| `customer.subscription.updated` | Update status, period end, price ID |
| `customer.subscription.deleted` | Mark as canceled |

**Environment variables:**
```
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_MONTHLY=price_...
STRIPE_PRICE_YEARLY=price_...
```

**Access control:**
```python
def has_access(subscription):
    if subscription.is_grandfathered:
        return True
    return subscription.subscription_status == "active"
```

**Currency:** USD only. Stripe auto-converts for international cards. Users see their local equivalent at checkout.

**Webhook URL:** Must use the Railway public domain (`<your-app>.up.railway.app`), not a custom domain unless DNS is configured.

**Key learnings from implementation:**
- `customer_creation` param only works in payment mode, not subscription mode
- `FRONTEND_URL` may be comma-separated for CORS; extract first URL for Stripe redirects
- Refunding a payment doesn't cancel the subscription — must cancel separately
- Deleted Stripe customers cause checkout errors if customer ID is still in database

