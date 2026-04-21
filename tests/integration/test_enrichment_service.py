"""
Integration tests for enrichment service.

The enrichment service is the high-level interface that:
1. Orchestrates definition and example generation (single LLM call)
2. Persists results to sense_definitions and sense_examples tables
3. Implements caching to avoid redundant LLM calls

These tests verify the service integrates correctly with the database.
"""

import json
from dataclasses import dataclass
from typing import Any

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


# Full PostgreSQL schema with enrichment tables
ENRICHMENT_INTEGRATION_SCHEMA = """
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

-- Indexes
CREATE INDEX IF NOT EXISTS idx_sense_definitions_sense ON sense_definitions(sense_id);
CREATE INDEX IF NOT EXISTS idx_sense_examples_sense ON sense_examples(sense_id);
"""


@pytest.fixture
def enrichment_db():
    """PostgreSQL database with full enrichment schema."""
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(ENRICHMENT_INTEGRATION_SCHEMA)
        conn.commit()

        # Clean up any existing test data
        cursor.execute("DELETE FROM sense_examples")
        cursor.execute("DELETE FROM sense_definitions")
        cursor.execute("DELETE FROM dictionary_senses")
        cursor.execute("DELETE FROM dictionary_words")
        conn.commit()

    yield conn

    # Cleanup after test
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM sense_examples")
        cursor.execute("DELETE FROM sense_definitions")
        cursor.execute("DELETE FROM dictionary_senses")
        cursor.execute("DELETE FROM dictionary_words")
        conn.commit()

    conn.close()


@pytest.fixture
def spanish_sense(enrichment_db) -> dict:
    """Create a Spanish word and sense for testing."""
    with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO dictionary_words (language, word, frequency_rank) VALUES (%s, %s, %s)",
            ("es", "casa", 100),
        )
        cursor.execute(
            """INSERT INTO dictionary_senses (language, word, sense_group_id, translations, type)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            ("es", "casa", "casa-house-1", '["house", "home"]', "noun"),
        )
        sense_id = cursor.fetchone()["id"]
        enrichment_db.commit()

    return {
        "id": sense_id,
        "language": "es",
        "word": "casa",
        "sense_group_id": "casa-house-1",
        "translations": ["house", "home"],
        "type": "noun",
    }


@pytest.fixture
def german_sense(enrichment_db) -> dict:
    """Create a German word and sense for testing."""
    with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO dictionary_words (language, word, frequency_rank) VALUES (%s, %s, %s)",
            ("de", "Haus", 150),
        )
        cursor.execute(
            """INSERT INTO dictionary_senses (language, word, sense_group_id, translations, type)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            ("de", "Haus", "haus-house-1", '["house", "building"]', "noun"),
        )
        sense_id = cursor.fetchone()["id"]
        enrichment_db.commit()

    return {
        "id": sense_id,
        "language": "de",
        "word": "Haus",
        "sense_group_id": "haus-house-1",
        "translations": ["house", "building"],
        "type": "noun",
    }


class TestEnrichmentPersistence:
    """Tests for enrichment result persistence."""

    def test_definition_persisted_to_sense_definitions(
        self, enrichment_db, spanish_sense: dict
    ):
        """Enrichment persists definition to sense_definitions table."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Edificio destinado a vivienda.",
                "sentence": "Mi casa es grande.",
                "sentence_en": "My house is big.",
            },
        ])

        enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT definition, definition_source FROM sense_definitions WHERE sense_id = %s",
                (spanish_sense["id"],),
            )
            row = cursor.fetchone()

        assert row is not None, "Definition should be persisted"
        assert "Edificio" in row["definition"]
        assert row["definition_source"] == "llm_generated"

    def test_example_persisted_to_sense_examples(
        self, enrichment_db, spanish_sense: dict
    ):
        """Enrichment persists example to sense_examples table."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Edificio para habitar.",
                "sentence": "Mi casa tiene tres habitaciones.",
                "sentence_en": "My house has three rooms.",
            },
        ])

        enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT sentence, sentence_en, example_source FROM sense_examples WHERE sense_id = %s",
                (spanish_sense["id"],),
            )
            row = cursor.fetchone()

        assert row is not None, "Example should be persisted"
        assert "casa" in row["sentence"]
        assert "house" in row["sentence_en"].lower()
        assert row["sentence_en"] is not None, "sentence_en must NEVER be None"

    def test_enrichment_result_contains_all_fields(
        self, enrichment_db, spanish_sense: dict
    ):
        """EnrichmentResult returned by enrich_sense has all fields."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Test definition",
                "sentence": "Test sentence.",
                "sentence_en": "Test translation.",
            },
        ])

        result = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        assert result.definition is not None
        assert result.definition_source is not None
        assert result.example is not None
        assert result.example_en is not None, "example_en must NEVER be None"
        assert result.example_source is not None

    def test_single_llm_call_generates_both(
        self, enrichment_db, spanish_sense: dict
    ):
        """A single LLM call generates both definition and example."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Edificio para vivir.",
                "sentence": "La casa roja.",
                "sentence_en": "The red house.",
            },
        ])

        enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        # Should only have made ONE LLM call (not two)
        assert mock_model.call_count == 1


class TestEnrichmentCaching:
    """Tests for enrichment caching behavior."""

    def test_second_call_uses_cache(
        self, enrichment_db, spanish_sense: dict
    ):
        """Second call to enrich_sense uses cached data, no LLM call."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Primera definicion",
                "sentence": "Primera oracion.",
                "sentence_en": "First sentence.",
            },
        ])

        # First call - should use LLM
        result1 = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )
        first_call_count = mock_model.call_count

        # Second call - should use cache
        result2 = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        assert mock_model.call_count == first_call_count, "LLM should not be called for cached sense"
        assert result2.definition == result1.definition
        assert result2.example == result1.example

    def test_cache_flag_indicates_hit(
        self, enrichment_db, spanish_sense: dict
    ):
        """EnrichmentResult indicates whether result came from cache."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Test",
                "sentence": "Test.",
                "sentence_en": "Test.",
            },
        ])

        # First call
        result1 = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        # Second call
        result2 = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        assert result1.from_cache is False
        assert result2.from_cache is True


class TestExampleEnNeverNone:
    """Critical tests ensuring example_en is NEVER None in results."""

    def test_example_en_not_none_for_generated(
        self, enrichment_db, spanish_sense: dict
    ):
        """Generated examples always have sentence_en."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Test",
                "sentence": "Test.",
                "sentence_en": "Test translation.",
            },
        ])

        result = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        assert result.example_en is not None

    def test_example_en_not_none_from_cache(
        self, enrichment_db, spanish_sense: dict
    ):
        """Cached results also have non-None example_en."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Test",
                "sentence": "Test.",
                "sentence_en": "Cached translation.",
            },
        ])

        # First call populates cache
        enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        # Second call uses cache
        result = enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        assert result.example_en is not None

    def test_persisted_example_en_not_null(
        self, enrichment_db, spanish_sense: dict
    ):
        """Database sense_examples.sentence_en is never NULL."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Test",
                "sentence": "Test.",
                "sentence_en": "DB translation.",
            },
        ])

        enrich_sense(
            db=enrichment_db,
            sense_id=spanish_sense["id"],
            language=spanish_sense["language"],
            word=spanish_sense["word"],
            translations=spanish_sense["translations"],
            sense_type=spanish_sense["type"],
            model=mock_model,
        )

        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT sentence_en FROM sense_examples WHERE sense_id = %s",
                (spanish_sense["id"],),
            )
            row = cursor.fetchone()

        assert row["sentence_en"] is not None


class TestMultiLanguageSupport:
    """Tests for Spanish and German language support."""

    def test_german_enrichment_works(
        self, enrichment_db, german_sense: dict
    ):
        """Enrichment works for German senses."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Gebaude zum Wohnen.",
                "sentence": "Das Haus ist gross.",
                "sentence_en": "The house is big.",
            },
        ])

        result = enrich_sense(
            db=enrichment_db,
            sense_id=german_sense["id"],
            language=german_sense["language"],
            word=german_sense["word"],
            translations=german_sense["translations"],
            sense_type=german_sense["type"],
            model=mock_model,
        )

        assert "Haus" in result.example or "Gebaude" in result.definition
        assert result.example_en is not None

    def test_german_definition_in_german(
        self, enrichment_db, german_sense: dict
    ):
        """German definitions are in German, not English."""
        from src.enrichment.service import enrich_sense

        mock_model = MockGenerativeModel([
            {
                "definition": "Ein Gebaude, in dem Menschen wohnen.",
                "sentence": "Test.",
                "sentence_en": "Test.",
            },
        ])

        result = enrich_sense(
            db=enrichment_db,
            sense_id=german_sense["id"],
            language=german_sense["language"],
            word=german_sense["word"],
            translations=german_sense["translations"],
            sense_type=german_sense["type"],
            model=mock_model,
        )

        # Definition should be in German
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT definition FROM sense_definitions WHERE sense_id = %s",
                (german_sense["id"],),
            )
            row = cursor.fetchone()
        assert "Gebaude" in row["definition"] or "wohnen" in row["definition"]
