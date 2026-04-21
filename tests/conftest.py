"""
Shared test fixtures for Mellia.

Uses PostgreSQL for testing to match production database.
"""

import os
from datetime import datetime
from typing import Generator

import psycopg2
from psycopg2.extras import RealDictCursor
import pytest


@pytest.fixture(autouse=True)
def dev_mode_env(monkeypatch):
    """Ensure all tests run in dev mode."""
    monkeypatch.setenv("DEV_MODE", "true")
    # Reset auth singleton so it picks up the new env var
    from src.auth.supabase import reset_auth_instance
    reset_auth_instance()
    yield
    reset_auth_instance()


# PostgreSQL test schema
SCHEMA = """
-- Users table
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Decks
CREATE TABLE IF NOT EXISTS decks (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  language TEXT NOT NULL,
  name TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP,
  UNIQUE(user_id, language)
);

-- Dictionary words
CREATE TABLE IF NOT EXISTS dictionary_words (
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  frequency_rank INTEGER,
  ipa_peninsular TEXT,
  ipa_south_america TEXT,
  ipa_standard TEXT,
  PRIMARY KEY (language, word)
);

-- Dictionary senses
CREATE TABLE IF NOT EXISTS dictionary_senses (
  id SERIAL PRIMARY KEY,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_group_id TEXT NOT NULL,
  primary_translation TEXT,
  translations TEXT,
  example TEXT,
  example_english TEXT,
  type TEXT,
  has_english_source BOOLEAN DEFAULT TRUE,
  UNIQUE (language, word, sense_group_id),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
);

-- Cards (translations and type come from dictionary_senses via sense_id)
CREATE TABLE IF NOT EXISTS cards (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  deck_id INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  prompt TEXT NOT NULL,
  image_style TEXT DEFAULT 'ghibli',
  image_url TEXT,
  image_error TEXT,
  audio_error TEXT,
  learning_step INTEGER DEFAULT 0,
  ease_factor REAL DEFAULT 2.5,
  interval_days INTEGER DEFAULT 0,
  next_review_at TIMESTAMP,
  streak INTEGER DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP,
  UNIQUE(user_id, deck_id, sense_id)
);

-- Reviews
CREATE TABLE IF NOT EXISTS reviews (
  id SERIAL PRIMARY KEY,
  card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL REFERENCES users(id),
  rating INTEGER NOT NULL,
  reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  interval_days INTEGER,
  ease_factor REAL
);

-- Rate limits
CREATE TABLE IF NOT EXISTS rate_limits (
  user_id TEXT NOT NULL,
  action TEXT NOT NULL,
  attempt_count INTEGER DEFAULT 1,
  last_attempt_at TIMESTAMP NOT NULL,
  PRIMARY KEY (user_id, action)
);

-- User language preferences
CREATE TABLE IF NOT EXISTS user_language_preferences (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,
  pronunciation_region TEXT,
  voice_gender TEXT DEFAULT 'male',
  elevenlabs_voice_id TEXT,
  default_image_style TEXT DEFAULT 'ghibli',
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, language)
);

-- Jobs
CREATE TABLE IF NOT EXISTS jobs (
  id SERIAL PRIMARY KEY,
  card_id INTEGER REFERENCES cards(id) ON DELETE CASCADE,
  job_type TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  params TEXT,
  error TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  started_at TIMESTAMP,
  completed_at TIMESTAMP
);

-- Skipped words
CREATE TABLE IF NOT EXISTS skipped (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_id INTEGER REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (user_id, language, word, sense_id)
);

-- Priority words
CREATE TABLE IF NOT EXISTS priority_words (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, language, word)
);

-- Source definitions (monolingual from Wiktionary)
CREATE TABLE IF NOT EXISTS source_definitions (
  id SERIAL PRIMARY KEY,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  source TEXT NOT NULL,
  definitions TEXT NOT NULL,
  UNIQUE(language, word, source),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
);

-- Sense definitions (cached enrichment)
CREATE TABLE IF NOT EXISTS sense_definitions (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  definition TEXT NOT NULL,
  definition_source TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- Sense examples (cached enrichment)
CREATE TABLE IF NOT EXISTS sense_examples (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  sentence TEXT NOT NULL,
  sentence_en TEXT NOT NULL,
  example_source TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_decks_user ON decks(user_id);
CREATE INDEX IF NOT EXISTS idx_cards_deck ON cards(deck_id);
CREATE INDEX IF NOT EXISTS idx_cards_next_review ON cards(user_id, deck_id, next_review_at);
CREATE INDEX IF NOT EXISTS idx_reviews_card ON reviews(card_id);
CREATE INDEX IF NOT EXISTS idx_dictionary_words_frequency ON dictionary_words(language, frequency_rank);
CREATE INDEX IF NOT EXISTS idx_dictionary_senses_word ON dictionary_senses(language, word);
CREATE INDEX IF NOT EXISTS idx_source_definitions_word ON source_definitions(language, word);
"""


def get_test_database_url() -> str:
    """Get the test database URL from environment or use default."""
    return os.environ.get("TEST_DATABASE_URL", os.environ.get("DATABASE_URL", "postgresql://localhost/spanish_cards_test"))


def clean_test_tables(cursor):
    """Clean all test data from tables using TRUNCATE CASCADE."""
    # Use TRUNCATE CASCADE to handle foreign key constraints automatically
    cursor.execute("TRUNCATE sense_examples, sense_definitions, source_definitions CASCADE")
    cursor.execute("TRUNCATE jobs, reviews, cards CASCADE")
    cursor.execute("TRUNCATE skipped, priority_words CASCADE")
    cursor.execute("TRUNCATE user_language_preferences, rate_limits CASCADE")
    cursor.execute("TRUNCATE decks CASCADE")
    cursor.execute("TRUNCATE dictionary_senses, dictionary_words CASCADE")
    cursor.execute("TRUNCATE users CASCADE")


@pytest.fixture
def db() -> Generator:
    """PostgreSQL database connection with schema applied."""
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        # Create tables if they don't exist
        cursor.execute(SCHEMA)
        conn.commit()

        # Clean up any existing test data
        clean_test_tables(cursor)
        conn.commit()

    yield conn

    # Cleanup after test
    with conn.cursor() as cursor:
        clean_test_tables(cursor)
        conn.commit()

    conn.close()


@pytest.fixture
def test_user_id() -> str:
    return "test-user-123"


@pytest.fixture
def test_user(db, test_user_id: str) -> str:
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO users (id, email) VALUES (%s, %s)",
            (test_user_id, "test@example.com")
        )
    db.commit()
    return test_user_id


@pytest.fixture
def test_deck(db, test_user: str) -> int:
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO decks (user_id, language) VALUES (%s, %s) RETURNING id",
            (test_user, "es")
        )
        deck_id = cursor.fetchone()[0]
    db.commit()
    return deck_id


@pytest.fixture
def fixed_now() -> datetime:
    return datetime(2024, 6, 15, 10, 0, 0)


def create_test_sense(
    db,
    language: str = "es",
    word: str = "casa",
    translations: str = '["house"]',
    sense_type: str = "noun",
) -> int:
    """Create a dictionary word and sense for testing. Returns sense_id."""
    with db.cursor() as cursor:
        # Create dictionary word if it doesn't exist
        cursor.execute(
            """
            INSERT INTO dictionary_words (language, word, frequency_rank)
            VALUES (%s, %s, 100)
            ON CONFLICT (language, word) DO NOTHING
            """,
            (language, word)
        )

        # Create sense
        cursor.execute(
            """
            INSERT INTO dictionary_senses (language, word, sense_group_id, primary_translation, translations, type)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (language, word, f"{language}-{word}-{len(translations)}", "house", translations, sense_type)
        )
        sense_id = cursor.fetchone()[0]
    db.commit()
    return sense_id


def create_test_card(
    db,
    user_id: str,
    deck_id: int,
    word: str = "casa",
    sense_id: int | None = None,
    learning_step: int | None = 0,
    ease_factor: float = 2.5,
    interval_days: int = 0,
    next_review_at: datetime | None = None,
    image_url: str | None = "https://example.com/image.jpg",
    prompt: str = "A cozy house",
    language: str = "es",
) -> int:
    """Factory function to create test cards.

    If sense_id is not provided, creates a test dictionary sense automatically.
    """
    # Create sense if not provided
    if sense_id is None:
        sense_id = create_test_sense(db, language, word)

    with db.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO cards (
                user_id, deck_id, language, word, sense_id,
                prompt,
                image_url, learning_step, ease_factor, interval_days, next_review_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                user_id, deck_id, language, word, sense_id,
                prompt, image_url, learning_step, ease_factor, interval_days,
                next_review_at
            )
        )
        card_id = cursor.fetchone()[0]
    db.commit()
    return card_id
