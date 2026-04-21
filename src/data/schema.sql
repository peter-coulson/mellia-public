-- Mellia Database Schema (PostgreSQL)
-- Browser-based spaced repetition using SM-2 algorithm
--
-- NOTE: This is the PostgreSQL version. For SQLite, see schema.sql.
--
-- Card status is COMPUTED from card fields (no status column):
--   pending:  image_url IS NULL
--   learning: image_url IS NOT NULL AND learning_step IS NOT NULL
--   active:   learning_step IS NULL AND interval_days < 21
--   mature:   learning_step IS NULL AND interval_days >= 21

-- Users table: created on first Supabase login
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,                    -- Supabase UID
  email TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  -- Stripe subscription fields
  stripe_customer_id TEXT UNIQUE,         -- Stripe customer ID
  subscription_id TEXT,                   -- Active Stripe subscription ID
  subscription_status TEXT,               -- 'active', 'past_due', 'canceled', NULL
  subscription_price_id TEXT,             -- Stripe price ID (monthly/yearly)
  subscription_period_end TIMESTAMP,      -- Current billing period end
  is_grandfathered BOOLEAN DEFAULT FALSE  -- Grandfathered users have free access
);

-- Dictionary words: word-level data with pre-computed IPA
-- IPA is computed at load time for each supported regional variant
-- NOTE: Must be created before dictionary_senses, cards, skipped (FK dependencies)
CREATE TABLE IF NOT EXISTS dictionary_words (
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  frequency_rank INTEGER,                 -- Word frequency rank (1 = most common), NULL = unranked
  -- Spanish IPA (2 regional variants)
  ipa_peninsular TEXT,                    -- Castilian Spanish (with distincion)
  ipa_south_america TEXT,                 -- Latin American Spanish (seseo, yeismo)
  -- German IPA (1 variant)
  ipa_standard TEXT,                      -- Standard German (Hochdeutsch)
  PRIMARY KEY (language, word)
);

-- Dictionary senses: sense-level data (one row per learnable meaning)
-- Pre-computed from wiktextract entries using sense grouping algorithm
-- NOTE: Must be created before cards, skipped (FK dependencies)
CREATE TABLE IF NOT EXISTS dictionary_senses (
  id SERIAL PRIMARY KEY,                  -- Auto-increment ID for FK references
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_group_id TEXT NOT NULL,           -- Stable hash for deduplication
  primary_translation TEXT,               -- First/main translation (for display)
  translations TEXT,                      -- JSON array: ["time", "period", "weather"]
  example TEXT,                           -- Example sentence in target language
  example_english TEXT,                   -- English translation of example
  type TEXT,                              -- Part of speech: noun, verb, adjective, etc.
  gender TEXT,                            -- Grammatical gender: m, f, mf, n, m-p, f-p (NULL for non-nouns)
  has_english_source BOOLEAN DEFAULT TRUE,  -- TRUE if translations from English source
  UNIQUE (language, word, sense_group_id),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
);

-- Decks: user-owned, one per language
-- Name defaults to "{Language} Vocabulary" but can be customized
CREATE TABLE IF NOT EXISTS decks (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de' - validated against LANGUAGES config
  name TEXT,                              -- Custom name, NULL = use default "{Language} Vocabulary"
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP,                   -- Soft delete: NULL = active, timestamp = deleted
  UNIQUE(user_id, language)               -- One deck per language per user
);

-- Cards: belong to a deck (deck determines language)
-- Status is computed from image_url, learning_step, interval_days
-- Note: translations and type come from dictionary_senses via sense_id FK
CREATE TABLE IF NOT EXISTS cards (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  deck_id INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- Must match deck.language (enforced by trigger)
  word TEXT NOT NULL,                     -- Denormalized for query performance
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,  -- FK to dictionary sense (source of truth for translations, type)
  prompt TEXT NOT NULL,                   -- User prompt for image generation
  image_style TEXT DEFAULT 'ghibli',
  image_url TEXT,                         -- NULL = pending/generating (check jobs table for error details)
  -- SRS fields (Anki-style SM-2 with learning steps)
  learning_step INTEGER DEFAULT 0,        -- Learning step (0, 1, ...); NULL = graduated to review phase
  ease_factor REAL DEFAULT 2.5,           -- Per-card difficulty (1.3 - 3.0)
  interval_days INTEGER DEFAULT 0,        -- Current interval in days (review phase only)
  next_review_at TIMESTAMP,               -- When due (can be minutes or days from now)
  streak INTEGER DEFAULT 0,               -- Consecutive Good ratings
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP,                   -- Soft delete: NULL = active, timestamp = deleted
                                          -- When deck is deleted, cards get same deleted_at as deck
                                          -- Restoring deck restores cards with matching deleted_at
  UNIQUE(user_id, deck_id, sense_id)      -- One card per sense per deck
);

-- Reviews: history of all review actions for analytics
CREATE TABLE IF NOT EXISTS reviews (
  id SERIAL PRIMARY KEY,
  card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  rating INTEGER NOT NULL,                -- 1=Again, 2=Hard, 3=Good
  reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  interval_days INTEGER,                  -- Interval at time of review
  ease_factor REAL                        -- Ease at time of review
);

-- Skipped: unified table for skipped words and senses
-- sense_id NULL = entire word skipped
-- sense_id NOT NULL = specific sense skipped
-- Note: translations come from dictionary_senses via sense_id FK when needed
CREATE TABLE IF NOT EXISTS skipped (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de', etc.
  word TEXT NOT NULL,                     -- Denormalized for query performance
  sense_id INTEGER REFERENCES dictionary_senses(id) ON DELETE CASCADE,  -- FK to dictionary sense (NULL = whole word skipped)
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (user_id, language, word, sense_id)  -- Handles sense-level skips (non-null sense_id)
);

-- Priority words: user wants to learn these before continuing baseline
-- These are processed first, in FIFO order (oldest first)
CREATE TABLE IF NOT EXISTS priority_words (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de', etc.
  word TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, language, word)
);

-- User language preferences: per-language (applies to ALL decks of that language)
CREATE TABLE IF NOT EXISTS user_language_preferences (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de', etc.
  pronunciation_region TEXT,              -- Maps to IPA column: 'peninsular'/'south_america' for es, 'standard' for de
  voice_gender TEXT DEFAULT 'male',       -- 'male' or 'female' - combined with region to select voice
  elevenlabs_voice_id TEXT,               -- Computed from region + gender, cached here
  default_image_style TEXT DEFAULT 'ghibli',
  review_back_style TEXT DEFAULT 'translation',  -- 'translation' or 'monolingual' - what to show on review card back
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, language)
);

-- Rate limits: track API usage per user per action
CREATE TABLE IF NOT EXISTS rate_limits (
  user_id TEXT NOT NULL,
  action TEXT NOT NULL,
  attempt_count INTEGER DEFAULT 1,
  last_attempt_at TIMESTAMP NOT NULL,
  PRIMARY KEY (user_id, action)
);

-- Jobs: async media generation queue
-- Each job is atomic: image or audio (per voice)
CREATE TABLE IF NOT EXISTS jobs (
  id SERIAL PRIMARY KEY,
  card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  job_type TEXT NOT NULL,                 -- 'image', 'audio'
  status TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
  params TEXT,                            -- JSON: job-specific parameters (e.g., voice_id for audio)
  error TEXT,                             -- Error message if failed
  attempts INTEGER DEFAULT 0,             -- Number of processing attempts (incremented by RQ retries)
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  started_at TIMESTAMP,
  completed_at TIMESTAMP
);

-- =============================================================================
-- ENRICHMENT TABLES
-- =============================================================================

-- Sense definitions: cached LLM-generated monolingual definitions per sense
-- One definition per sense, shared across all users
CREATE TABLE IF NOT EXISTS sense_definitions (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  definition TEXT NOT NULL,               -- Monolingual definition in target language
  definition_source TEXT NOT NULL,        -- 'wiktionary_es', 'wiktionary_de', 'llm_generated'
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- Sense examples: cached matched/generated example sentences per sense
-- One example per sense, shared across all users
CREATE TABLE IF NOT EXISTS sense_examples (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  sentence TEXT NOT NULL,                 -- Example sentence in target language
  sentence_en TEXT NOT NULL,              -- English translation (REQUIRED, never NULL)
  example_source TEXT NOT NULL,           -- 'wiktionary_en', 'llm_generated'
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- =============================================================================
-- INDEXES
-- =============================================================================

-- Users
CREATE INDEX IF NOT EXISTS idx_users_stripe_customer ON users(stripe_customer_id);

-- Decks
CREATE INDEX IF NOT EXISTS idx_decks_user ON decks(user_id);

-- Cards
CREATE INDEX IF NOT EXISTS idx_cards_deck ON cards(deck_id);
CREATE INDEX IF NOT EXISTS idx_cards_next_review ON cards(user_id, deck_id, next_review_at);

-- Reviews
CREATE INDEX IF NOT EXISTS idx_reviews_card ON reviews(card_id);

-- Skipped
CREATE INDEX IF NOT EXISTS idx_skipped_word ON skipped(user_id, language, word);
CREATE INDEX IF NOT EXISTS idx_skipped_sense ON skipped(user_id, sense_id);

-- Partial unique index for word-level skips (null sense_id)
-- PostgreSQL treats NULL as distinct, so we need this for word-level skip uniqueness
CREATE UNIQUE INDEX IF NOT EXISTS idx_skipped_word_level
ON skipped(user_id, language, word)
WHERE sense_id IS NULL;

-- Jobs
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status, created_at);
CREATE INDEX IF NOT EXISTS idx_jobs_card ON jobs(card_id);

-- Dictionary indexes
CREATE INDEX IF NOT EXISTS idx_dictionary_words_frequency ON dictionary_words(language, frequency_rank);
CREATE INDEX IF NOT EXISTS idx_dictionary_senses_word ON dictionary_senses(language, word);
CREATE INDEX IF NOT EXISTS idx_dictionary_senses_type ON dictionary_senses(language, type);
CREATE INDEX IF NOT EXISTS idx_dictionary_senses_translation ON dictionary_senses(language, primary_translation);

-- Soft delete (for Recently Deleted queries)
CREATE INDEX IF NOT EXISTS idx_decks_deleted ON decks(user_id, deleted_at) WHERE deleted_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_cards_deleted ON cards(user_id, deleted_at) WHERE deleted_at IS NOT NULL;

-- Enrichment indexes
CREATE INDEX IF NOT EXISTS idx_sense_definitions_sense ON sense_definitions(sense_id);
CREATE INDEX IF NOT EXISTS idx_sense_examples_sense ON sense_examples(sense_id);

-- =============================================================================
-- TRIGGERS
-- =============================================================================

-- Function to validate card.language matches deck.language
CREATE OR REPLACE FUNCTION validate_card_language()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.language != (SELECT language FROM decks WHERE id = NEW.deck_id) THEN
    RAISE EXCEPTION 'Card language must match deck language';
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Enforce card.language matches deck.language on INSERT
DROP TRIGGER IF EXISTS validate_card_language_insert ON cards;
CREATE TRIGGER validate_card_language_insert
BEFORE INSERT ON cards
FOR EACH ROW EXECUTE FUNCTION validate_card_language();

-- Enforce card.language matches deck.language on UPDATE
DROP TRIGGER IF EXISTS validate_card_language_update ON cards;
CREATE TRIGGER validate_card_language_update
BEFORE UPDATE OF language, deck_id ON cards
FOR EACH ROW EXECUTE FUNCTION validate_card_language();
