-- Mellia Database Schema (SQLite - ARCHIVED)
-- Browser-based spaced repetition using SM-2 algorithm
--
-- IMPORTANT: SQLite does not enforce foreign keys by default.
-- Run this at connection time: PRAGMA foreign_keys = ON;
--
-- Card status is COMPUTED from card fields (no status column):
--   pending:  image_url IS NULL
--   learning: image_url IS NOT NULL AND learning_step IS NOT NULL
--   active:   learning_step IS NULL AND interval_days < 21
--   mature:   learning_step IS NULL AND interval_days >= 21

-- Users table: created on first Supabase login
CREATE TABLE users (
  id TEXT PRIMARY KEY,                    -- Supabase UID
  email TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Decks: user-owned, one per language
-- Name defaults to "{Language} Vocabulary" but can be customized
CREATE TABLE decks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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
CREATE TABLE cards (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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
CREATE TABLE reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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
CREATE TABLE skipped (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de', etc.
  word TEXT NOT NULL,                     -- Denormalized for query performance
  sense_id INTEGER REFERENCES dictionary_senses(id) ON DELETE CASCADE,  -- FK to dictionary sense (NULL = whole word skipped)
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (user_id, language, word, sense_id)  -- Handles both word-level (NULL) and sense-level skips
);

-- Priority words: user wants to learn these before continuing baseline
-- These are processed first, in FIFO order (oldest first)
CREATE TABLE priority_words (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de', etc.
  word TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, language, word)
);

-- User language preferences: per-language (applies to ALL decks of that language)
CREATE TABLE user_language_preferences (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,                 -- 'es', 'de', etc.
  pronunciation_region TEXT,              -- Maps to IPA column: 'peninsular'/'south_america' for es, 'standard' for de
  voice_gender TEXT DEFAULT 'male',       -- 'male' or 'female' - combined with region to select voice
  elevenlabs_voice_id TEXT,               -- Computed from region + gender, cached here
  default_image_style TEXT DEFAULT 'ghibli',
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, language)
);

-- Rate limits: track API usage per user per action
CREATE TABLE rate_limits (
  user_id TEXT NOT NULL,
  action TEXT NOT NULL,
  attempt_count INTEGER DEFAULT 1,
  last_attempt_at TIMESTAMP NOT NULL,
  PRIMARY KEY (user_id, action)
);

-- Dictionary words: word-level data with pre-computed IPA
-- IPA is computed at load time for each supported regional variant
CREATE TABLE dictionary_words (
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  frequency_rank INTEGER,                 -- Word frequency rank (1 = most common), NULL = unranked
  -- Spanish IPA (2 regional variants)
  ipa_peninsular TEXT,                    -- Castilian Spanish (with θ distinción)
  ipa_south_america TEXT,                 -- Latin American Spanish (seseo, yeísmo)
  -- German IPA (1 variant)
  ipa_standard TEXT,                      -- Standard German (Hochdeutsch)
  PRIMARY KEY (language, word)
);

-- Dictionary senses: sense-level data (one row per learnable meaning)
-- Pre-computed from wiktextract entries using sense grouping algorithm
CREATE TABLE dictionary_senses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,   -- Auto-increment ID for FK references
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_group_id TEXT NOT NULL,           -- Stable hash for deduplication
  primary_translation TEXT,               -- First/main translation (for display)
  translations TEXT,                      -- JSON array: ["time", "period", "weather"]
  example TEXT,                           -- Example sentence in target language
  example_english TEXT,                   -- English translation of example
  type TEXT,                              -- Part of speech: noun, verb, adjective, etc.
  has_english_source INTEGER DEFAULT 1,   -- 1 if translations from English source
  UNIQUE (language, word, sense_group_id),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
);

-- Jobs: async media generation queue
-- Each job is atomic: image or audio (per voice)
CREATE TABLE jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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

-- Source definitions: monolingual definitions from Spanish/German Wiktionary
-- Used as candidates for matching to senses
CREATE TABLE source_definitions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  language TEXT NOT NULL,                 -- 'es', 'de'
  word TEXT NOT NULL,
  source TEXT NOT NULL,                   -- Source identifier (e.g., 'wiktionary_es')
  definitions TEXT NOT NULL,              -- JSON array of definition strings
  UNIQUE(language, word, source),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
);

-- Sense definitions: cached matched/generated monolingual definitions per sense
-- One definition per sense, shared across all users
CREATE TABLE sense_definitions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  definition TEXT NOT NULL,               -- Monolingual definition in target language
  definition_source TEXT NOT NULL,        -- 'wiktionary_es', 'wiktionary_de', 'llm_generated'
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- Sense examples: cached matched/generated example sentences per sense
-- One example per sense, shared across all users
CREATE TABLE sense_examples (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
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

-- Decks
CREATE INDEX idx_decks_user ON decks(user_id);

-- Cards
CREATE INDEX idx_cards_deck ON cards(deck_id);
CREATE INDEX idx_cards_next_review ON cards(user_id, deck_id, next_review_at);

-- Reviews
CREATE INDEX idx_reviews_card ON reviews(card_id);

-- Skipped
CREATE INDEX idx_skipped_word ON skipped(user_id, language, word);
CREATE INDEX idx_skipped_sense ON skipped(user_id, sense_id);

-- Jobs
CREATE INDEX idx_jobs_status ON jobs(status, created_at);
CREATE INDEX idx_jobs_card ON jobs(card_id);

-- Dictionary indexes
CREATE INDEX idx_dictionary_words_frequency ON dictionary_words(language, frequency_rank);
CREATE INDEX idx_dictionary_senses_word ON dictionary_senses(language, word);
CREATE INDEX idx_dictionary_senses_type ON dictionary_senses(language, type);
CREATE INDEX idx_dictionary_senses_translation ON dictionary_senses(language, primary_translation);

-- Soft delete (for Recently Deleted queries)
CREATE INDEX idx_decks_deleted ON decks(user_id, deleted_at) WHERE deleted_at IS NOT NULL;
CREATE INDEX idx_cards_deleted ON cards(user_id, deleted_at) WHERE deleted_at IS NOT NULL;

-- Enrichment indexes
CREATE INDEX idx_source_definitions_word ON source_definitions(language, word);
CREATE INDEX idx_sense_definitions_sense ON sense_definitions(sense_id);
CREATE INDEX idx_sense_examples_sense ON sense_examples(sense_id);

-- =============================================================================
-- TRIGGERS
-- =============================================================================

-- Enforce card.language matches deck.language on INSERT
CREATE TRIGGER validate_card_language_insert
BEFORE INSERT ON cards
BEGIN
  SELECT RAISE(ABORT, 'Card language must match deck language')
  WHERE NEW.language != (SELECT language FROM decks WHERE id = NEW.deck_id);
END;

-- Enforce card.language matches deck.language on UPDATE
CREATE TRIGGER validate_card_language_update
BEFORE UPDATE OF language, deck_id ON cards
BEGIN
  SELECT RAISE(ABORT, 'Card language must match deck language')
  WHERE NEW.language != (SELECT language FROM decks WHERE id = NEW.deck_id);
END;
