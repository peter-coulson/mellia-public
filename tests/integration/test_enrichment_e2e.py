"""
End-to-end integration tests for enrichment system.

These tests verify:
1. Card creation triggers enrichment for the associated sense
2. Enrichment failures don't block card creation
3. Both Spanish and German work correctly
4. Caching works across multiple cards for the same sense

These are higher-level tests that exercise the full flow.
"""

import json
from dataclasses import dataclass
from typing import Any
from unittest.mock import MagicMock, patch

import psycopg2
from psycopg2.extras import RealDictCursor
import pytest

from tests.conftest import get_test_database_url


# Mock classes for testing
@dataclass
class MockResponse:
    """Mock response from LLM API."""
    text: str


class MockGenerativeModel:
    """Mock for google.generativeai.GenerativeModel."""

    def __init__(self, responses: list[dict]):
        self.responses = responses
        self.call_count = 0
        self.call_history: list[str] = []

    def generate_content(self, prompt: str, **kwargs) -> MockResponse:
        self.call_history.append(prompt)
        response = self.responses[self.call_count % len(self.responses)]
        self.call_count += 1
        return MockResponse(text=json.dumps(response))


class FailingModel:
    """Model that always fails."""

    def __init__(self, error_message: str = "API Error"):
        self.error_message = error_message
        self.call_count = 0

    def generate_content(self, prompt: str, **kwargs):
        self.call_count += 1
        raise Exception(self.error_message)


# Full PostgreSQL schema for e2e tests
E2E_SCHEMA = """
-- Users
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Decks
CREATE TABLE IF NOT EXISTS decks (
  id SERIAL PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  language TEXT NOT NULL,
  name TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP,
  UNIQUE(user_id, language)
);

-- Dictionary tables
CREATE TABLE IF NOT EXISTS dictionary_words (
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  frequency_rank INTEGER,
  ipa_peninsular TEXT,
  ipa_south_america TEXT,
  ipa_standard TEXT,
  PRIMARY KEY (language, word)
);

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
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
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

-- Enrichment tables
CREATE TABLE IF NOT EXISTS sense_definitions (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  definition TEXT NOT NULL,
  definition_source TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

CREATE TABLE IF NOT EXISTS sense_examples (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  sentence TEXT NOT NULL,
  sentence_en TEXT NOT NULL,
  example_source TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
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

-- Indexes
CREATE INDEX IF NOT EXISTS idx_decks_user ON decks(user_id);
CREATE INDEX IF NOT EXISTS idx_cards_deck ON cards(deck_id);
CREATE INDEX IF NOT EXISTS idx_sense_definitions_sense ON sense_definitions(sense_id);
CREATE INDEX IF NOT EXISTS idx_sense_examples_sense ON sense_examples(sense_id);
"""


@pytest.fixture
def e2e_db():
    """PostgreSQL database with full schema for e2e tests."""
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(E2E_SCHEMA)
        conn.commit()

        # Clean up any existing test data (use TRUNCATE CASCADE for all tables)
        cursor.execute("TRUNCATE sense_examples, sense_definitions CASCADE")
        cursor.execute("TRUNCATE jobs, cards CASCADE")
        cursor.execute("TRUNCATE skipped, priority_words CASCADE")
        cursor.execute("TRUNCATE user_language_preferences CASCADE")
        cursor.execute("TRUNCATE decks CASCADE")
        cursor.execute("TRUNCATE dictionary_senses, dictionary_words CASCADE")
        cursor.execute("TRUNCATE users CASCADE")
        conn.commit()

    yield conn

    # Cleanup after test (use TRUNCATE CASCADE for all tables)
    with conn.cursor() as cursor:
        cursor.execute("TRUNCATE sense_examples, sense_definitions CASCADE")
        cursor.execute("TRUNCATE jobs, cards CASCADE")
        cursor.execute("TRUNCATE skipped, priority_words CASCADE")
        cursor.execute("TRUNCATE user_language_preferences CASCADE")
        cursor.execute("TRUNCATE decks CASCADE")
        cursor.execute("TRUNCATE dictionary_senses, dictionary_words CASCADE")
        cursor.execute("TRUNCATE users CASCADE")
        conn.commit()

    conn.close()


@pytest.fixture
def test_user(e2e_db) -> str:
    """Create a test user."""
    user_id = "test-user-e2e-123"
    with e2e_db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO users (id, email) VALUES (%s, %s)",
            (user_id, "test@example.com"),
        )
    e2e_db.commit()
    return user_id


@pytest.fixture
def spanish_deck(e2e_db, test_user: str) -> int:
    """Create a Spanish deck for testing."""
    with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO decks (user_id, language, name) VALUES (%s, %s, %s) RETURNING id",
            (test_user, "es", "Spanish Vocabulary"),
        )
        deck_id = cursor.fetchone()["id"]
    e2e_db.commit()
    return deck_id


@pytest.fixture
def german_deck(e2e_db, test_user: str) -> int:
    """Create a German deck for testing."""
    with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO decks (user_id, language, name) VALUES (%s, %s, %s) RETURNING id",
            (test_user, "de", "German Vocabulary"),
        )
        deck_id = cursor.fetchone()["id"]
    e2e_db.commit()
    return deck_id


@pytest.fixture
def spanish_dictionary_sense(e2e_db) -> dict:
    """Create a Spanish dictionary word and sense."""
    with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO dictionary_words (language, word, frequency_rank) VALUES (%s, %s, %s)",
            ("es", "libro", 120),
        )
        cursor.execute(
            """INSERT INTO dictionary_senses
               (language, word, sense_group_id, primary_translation, translations, type)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            ("es", "libro", "libro-book-1", "book", '["book"]', "noun"),
        )
        sense_id = cursor.fetchone()["id"]
    e2e_db.commit()

    return {
        "id": sense_id,
        "language": "es",
        "word": "libro",
        "sense_group_id": "libro-book-1",
        "translations": ["book"],
        "type": "noun",
    }


@pytest.fixture
def german_dictionary_sense(e2e_db) -> dict:
    """Create a German dictionary word and sense."""
    with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO dictionary_words (language, word, frequency_rank) VALUES (%s, %s, %s)",
            ("de", "Buch", 130),
        )
        cursor.execute(
            """INSERT INTO dictionary_senses
               (language, word, sense_group_id, primary_translation, translations, type)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            ("de", "Buch", "buch-book-1", "book", '["book"]', "noun"),
        )
        sense_id = cursor.fetchone()["id"]
    e2e_db.commit()

    return {
        "id": sense_id,
        "language": "de",
        "word": "Buch",
        "sense_group_id": "buch-book-1",
        "translations": ["book"],
        "type": "noun",
    }


class TestCardCreationTriggersEnrichment:
    """Tests for card creation triggering enrichment."""

    def test_card_creation_enriches_sense(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
    ):
        """Creating a card triggers enrichment for the sense."""
        from src.enrichment.service import get_enrichment_for_sense
        from src.api.routes.cards import create_card_with_enrichment

        mock_model = MockGenerativeModel([
            {
                "definition": "Conjunto de hojas impresas.",
                "sentence": "Leo un libro cada semana.",
                "sentence_en": "I read a book every week.",
            },
        ])

        # Create card (this should trigger enrichment)
        with patch("src.enrichment.service.get_model", return_value=mock_model):
            card_id = create_card_with_enrichment(
                db=e2e_db,
                user_id=test_user,
                deck_id=spanish_deck,
                word=spanish_dictionary_sense["word"],
                sense_id=spanish_dictionary_sense["id"],
                prompt="A book on a shelf",
            )

        # Verify enrichment happened
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM sense_definitions WHERE sense_id = %s",
                (spanish_dictionary_sense["id"],),
            )
            definition_row = cursor.fetchone()
        assert definition_row is not None, "Sense should be enriched with definition"

        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM sense_examples WHERE sense_id = %s",
                (spanish_dictionary_sense["id"],),
            )
            example_row = cursor.fetchone()
        assert example_row is not None, "Sense should be enriched with example"
        assert example_row["sentence_en"] is not None

    def test_card_has_enriched_data(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
    ):
        """Card is created with enriched definition and example."""
        from src.api.routes.cards import create_card_with_enrichment

        mock_model = MockGenerativeModel([
            {
                "definition": "Obra escrita o impresa.",
                "sentence": "El libro esta en la mesa.",
                "sentence_en": "The book is on the table.",
            },
        ])

        with patch("src.enrichment.service.get_model", return_value=mock_model):
            card_id = create_card_with_enrichment(
                db=e2e_db,
                user_id=test_user,
                deck_id=spanish_deck,
                word=spanish_dictionary_sense["word"],
                sense_id=spanish_dictionary_sense["id"],
                prompt="A book",
            )

        # Check enrichment tables have data for this sense
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT sense_id FROM cards WHERE id = %s",
                (card_id,),
            )
            card = cursor.fetchone()
        assert card is not None
        sense_id = card["sense_id"]

        # Enriched definition should be in sense_definitions
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT definition FROM sense_definitions WHERE sense_id = %s",
                (sense_id,),
            )
            definition = cursor.fetchone()
        assert definition is not None

        # Enriched example should be in sense_examples
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT sentence FROM sense_examples WHERE sense_id = %s",
                (sense_id,),
            )
            example = cursor.fetchone()
        assert example is not None


class TestEnrichmentFailureHandling:
    """Tests for handling enrichment failures gracefully."""

    def test_enrichment_failure_doesnt_block_card_creation(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
    ):
        """Card is created even if enrichment fails."""
        from src.api.routes.cards import create_card_with_enrichment

        failing_model = FailingModel("LLM API unavailable")

        with patch("src.enrichment.service.get_model", return_value=failing_model):
            # Should NOT raise - card creation should succeed
            card_id = create_card_with_enrichment(
                db=e2e_db,
                user_id=test_user,
                deck_id=spanish_deck,
                word=spanish_dictionary_sense["word"],
                sense_id=spanish_dictionary_sense["id"],
                prompt="A book",
            )

        # Card should exist
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM cards WHERE id = %s",
                (card_id,),
            )
            card = cursor.fetchone()
        assert card is not None, "Card should be created despite enrichment failure"

    def test_enrichment_failure_logged(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
        caplog,
    ):
        """Enrichment failures are logged for debugging."""
        from src.api.routes.cards import create_card_with_enrichment

        failing_model = FailingModel("Connection timeout")

        with patch("src.enrichment.service.get_model", return_value=failing_model):
            with caplog.at_level("WARNING"):
                create_card_with_enrichment(
                    db=e2e_db,
                    user_id=test_user,
                    deck_id=spanish_deck,
                    word=spanish_dictionary_sense["word"],
                    sense_id=spanish_dictionary_sense["id"],
                    prompt="A book",
                )

        # Should log the failure
        assert "enrichment" in caplog.text.lower() or "error" in caplog.text.lower()

    def test_card_without_enrichment_is_usable(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
    ):
        """Cards created without enrichment are still functional."""
        from src.api.routes.cards import create_card_with_enrichment, get_card

        failing_model = FailingModel("API Error")

        with patch("src.enrichment.service.get_model", return_value=failing_model):
            card_id = create_card_with_enrichment(
                db=e2e_db,
                user_id=test_user,
                deck_id=spanish_deck,
                word=spanish_dictionary_sense["word"],
                sense_id=spanish_dictionary_sense["id"],
                prompt="A book",
            )

        # Card should be retrievable and have basic data
        card = get_card(e2e_db, card_id, test_user)
        assert card is not None
        assert card["word"] == "libro"
        assert card["translations"] is not None


class TestMultiLanguageE2E:
    """End-to-end tests for both Spanish and German."""

    def test_spanish_enrichment_e2e(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
    ):
        """Full Spanish enrichment flow works end-to-end."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Conjunto de paginas encuadernadas.",
                "sentence": "Compre un libro nuevo.",
                "sentence_en": "I bought a new book.",
            },
        ])

        result = enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        assert result.definition is not None
        assert result.example is not None
        assert result.example_en is not None
        # Definition should be in Spanish
        assert any(c in result.definition for c in "aeiouaeiou")

    def test_german_enrichment_e2e(
        self,
        e2e_db,
        test_user: str,
        german_deck: int,
        german_dictionary_sense: dict,
    ):
        """Full German enrichment flow works end-to-end."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Gedrucktes Werk mit Seiten.",
                "sentence": "Ich lese ein Buch.",
                "sentence_en": "I am reading a book.",
            },
        ])

        result = enrich_sense(
            db=e2e_db,
            sense_id=german_dictionary_sense["id"],
            language="de",
            word="Buch",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        assert result.definition is not None
        assert result.example is not None
        assert result.example_en is not None
        # Example should contain the German word
        assert "Buch" in result.example or "buch" in result.example.lower()

    def test_both_languages_work_in_sequence(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        german_deck: int,
        spanish_dictionary_sense: dict,
        german_dictionary_sense: dict,
    ):
        """Can enrich both Spanish and German senses in sequence."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            # Spanish
            {
                "definition": "Spanish definition",
                "sentence": "Spanish sentence.",
                "sentence_en": "English translation.",
            },
            # German
            {
                "definition": "German definition",
                "sentence": "German sentence.",
                "sentence_en": "English translation.",
            },
        ])

        # Enrich Spanish
        es_result = enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        # Enrich German
        de_result = enrich_sense(
            db=e2e_db,
            sense_id=german_dictionary_sense["id"],
            language="de",
            word="Buch",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        assert es_result.definition is not None
        assert de_result.definition is not None
        assert es_result.example_en is not None
        assert de_result.example_en is not None


class TestCachingAcrossCards:
    """Tests for enrichment caching across multiple cards."""

    def test_same_sense_cached_across_cards(
        self,
        e2e_db,
        test_user: str,
        spanish_deck: int,
        spanish_dictionary_sense: dict,
    ):
        """Multiple cards for same sense use cached enrichment."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Cached definition",
                "sentence": "Cached sentence.",
                "sentence_en": "Cached translation.",
            },
        ])

        # First enrichment
        result1 = enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )
        call_count_after_first = mock_model.call_count

        # Second enrichment for same sense (e.g., second user adds same word)
        result2 = enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        # Should not make additional LLM calls
        assert mock_model.call_count == call_count_after_first
        assert result2.from_cache is True
        assert result2.definition == result1.definition

    def test_different_senses_not_cached(
        self,
        e2e_db,
    ):
        """Different senses get their own enrichment (not cached)."""
        from src.enrichment.service import enrich_sense

        # Create two different senses
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", "tiempo"),
            )
            cursor.execute(
                """INSERT INTO dictionary_senses
                   (language, word, sense_group_id, translations, type)
                   VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                ("es", "tiempo", "tiempo-time-1", '["time"]', "noun"),
            )
            sense1_id = cursor.fetchone()["id"]

            cursor.execute(
                """INSERT INTO dictionary_senses
                   (language, word, sense_group_id, translations, type)
                   VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                ("es", "tiempo", "tiempo-weather-1", '["weather"]', "noun"),
            )
            sense2_id = cursor.fetchone()["id"]
        e2e_db.commit()

        mock_model = MockGenerativeModel([
            {
                "definition": "Definition for time",
                "sentence": "Time sentence.",
                "sentence_en": "Time translation.",
            },
            {
                "definition": "Definition for weather",
                "sentence": "Weather sentence.",
                "sentence_en": "Weather translation.",
            },
        ])

        # Enrich first sense
        result1 = enrich_sense(
            db=e2e_db,
            sense_id=sense1_id,
            language="es",
            word="tiempo",
            translations=["time"],
            sense_type="noun",
            model=mock_model,
        )

        # Enrich second sense - should NOT use cache
        result2 = enrich_sense(
            db=e2e_db,
            sense_id=sense2_id,
            language="es",
            word="tiempo",
            translations=["weather"],
            sense_type="noun",
            model=mock_model,
        )

        # Both should have made LLM calls (1 call per sense now - combined generation)
        assert mock_model.call_count == 2
        assert result1.from_cache is False
        assert result2.from_cache is False
        assert result1.definition != result2.definition

    def test_cache_persists_in_database(
        self,
        e2e_db,
        spanish_dictionary_sense: dict,
    ):
        """Enrichment cache is persisted in database, not just memory."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Persisted definition",
                "sentence": "Persisted sentence.",
                "sentence_en": "Persisted translation.",
            },
        ])

        # First call populates DB
        enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        # Simulate new model instance (like after service restart)
        new_mock_model = MockGenerativeModel([
            {
                "definition": "Should not be used",
                "sentence": "Should not be used.",
                "sentence_en": "Should not be used.",
            },
        ])

        # Second call should use DB cache
        result = enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=new_mock_model,
        )

        assert new_mock_model.call_count == 0, "New model should not be called"
        assert result.definition == "Persisted definition"
        assert result.from_cache is True


class TestEnrichmentDataIntegrity:
    """Tests for data integrity across enrichment flow."""

    def test_enrichment_respects_foreign_keys(
        self,
        e2e_db,
        spanish_dictionary_sense: dict,
    ):
        """Enrichment respects FK constraints to dictionary_senses."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Test",
                "sentence": "Test.",
                "sentence_en": "Test.",
            },
        ])

        # Enrich the sense
        enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        # Try to delete the sense - should cascade delete enrichment
        with e2e_db.cursor() as cursor:
            cursor.execute(
                "DELETE FROM dictionary_senses WHERE id = %s",
                (spanish_dictionary_sense["id"],),
            )
        e2e_db.commit()

        # Enrichment data should be gone
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT * FROM sense_definitions WHERE sense_id = %s",
                (spanish_dictionary_sense["id"],),
            )
            assert cursor.fetchone() is None

            cursor.execute(
                "SELECT * FROM sense_examples WHERE sense_id = %s",
                (spanish_dictionary_sense["id"],),
            )
            assert cursor.fetchone() is None

    def test_enrichment_handles_unicode(
        self,
        e2e_db,
        spanish_dictionary_sense: dict,
    ):
        """Enrichment handles Spanish/German unicode characters correctly."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Objeto que contiene paginas con informacion escrita o impresa.",
                "sentence": "El nino lee un libro de espanol.",
                "sentence_en": "The boy reads a Spanish book.",
            },
        ])

        result = enrich_sense(
            db=e2e_db,
            sense_id=spanish_dictionary_sense["id"],
            language="es",
            word="libro",
            translations=["book"],
            sense_type="noun",
            model=mock_model,
        )

        # Verify unicode is preserved in DB
        with e2e_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT definition FROM sense_definitions WHERE sense_id = %s",
                (spanish_dictionary_sense["id"],),
            )
            row = cursor.fetchone()
        assert "paginas" in row["definition"] or "informacion" in row["definition"]
