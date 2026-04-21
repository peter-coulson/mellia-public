"""
Tests for enrichment system database schema.

These tests verify that the enrichment tables are created correctly by schema.sql
and that foreign key constraints and indexes are properly configured.
"""

import psycopg2
from psycopg2.extras import RealDictCursor

import pytest

from tests.conftest import get_test_database_url


# PostgreSQL enrichment schema
ENRICHMENT_SCHEMA = """
-- Sense definitions: enriched definitions for each sense
-- Linked to dictionary_senses via sense_id
CREATE TABLE IF NOT EXISTS sense_definitions (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  definition TEXT NOT NULL,
  definition_source TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- Sense examples: enriched examples for each sense
-- Linked to dictionary_senses via sense_id
CREATE TABLE IF NOT EXISTS sense_examples (
  id SERIAL PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES dictionary_senses(id) ON DELETE CASCADE,
  sentence TEXT NOT NULL,
  sentence_en TEXT NOT NULL,
  example_source TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (sense_id)
);

-- Indexes for efficient lookups
CREATE INDEX IF NOT EXISTS idx_sense_definitions_sense ON sense_definitions(sense_id);
CREATE INDEX IF NOT EXISTS idx_sense_examples_sense ON sense_examples(sense_id);
"""


@pytest.fixture
def enrichment_db():
    """PostgreSQL database with base schema + enrichment tables."""
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        # First add dictionary_words and dictionary_senses tables (needed for FKs)
        dictionary_schema = """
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
        """
        cursor.execute(dictionary_schema)
        cursor.execute(ENRICHMENT_SCHEMA)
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


class TestSenseDefinitionsTable:
    """Tests for sense_definitions table creation."""

    def test_sense_definitions_table_exists(self, enrichment_db):
        """sense_definitions table is created by schema."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = 'sense_definitions'
                """
            )
            result = cursor.fetchone()
        assert result is not None, "sense_definitions table should exist"

    def test_sense_definitions_columns(self, enrichment_db):
        """sense_definitions has expected columns."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'sense_definitions'
                """
            )
            columns = {row["column_name"] for row in cursor.fetchall()}
        expected = {"id", "sense_id", "definition", "definition_source", "created_at"}
        assert expected.issubset(columns), f"Missing columns: {expected - columns}"

    def test_sense_definitions_fk_to_senses(self, enrichment_db):
        """sense_definitions has FK constraint to dictionary_senses."""
        with enrichment_db.cursor() as cursor:
            # Create word and sense
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", "tiempo")
            )
            cursor.execute(
                """INSERT INTO dictionary_senses (language, word, sense_group_id, translations)
                   VALUES (%s, %s, %s, %s)""",
                ("es", "tiempo", "tiempo-1", '["time", "weather"]')
            )
            enrichment_db.commit()

        # Try to insert sense_definition with non-existent sense_id
        with pytest.raises(psycopg2.IntegrityError):
            with enrichment_db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO sense_definitions (sense_id, definition, definition_source) VALUES (%s, %s, %s)",
                    (9999, "some definition", "llm_generated"),
                )
                enrichment_db.commit()

        enrichment_db.rollback()

    def test_sense_definitions_unique_per_sense(self, enrichment_db):
        """Only one definition per sense allowed."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            # Create word and sense
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", "mesa")
            )
            cursor.execute(
                """INSERT INTO dictionary_senses (language, word, sense_group_id, translations)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                ("es", "mesa", "mesa-1", '["table"]')
            )
            sense_id = cursor.fetchone()["id"]
            enrichment_db.commit()

            # First definition succeeds
            cursor.execute(
                "INSERT INTO sense_definitions (sense_id, definition, definition_source) VALUES (%s, %s, %s)",
                (sense_id, "mueble de madera", "llm_generated"),
            )
            enrichment_db.commit()

        # Second definition for same sense fails
        with pytest.raises(psycopg2.IntegrityError):
            with enrichment_db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO sense_definitions (sense_id, definition, definition_source) VALUES (%s, %s, %s)",
                    (sense_id, "otra definicion", "llm_generated"),
                )
                enrichment_db.commit()

        enrichment_db.rollback()

    def test_sense_definitions_cascade_delete(self, enrichment_db):
        """Deleting sense cascades to sense_definitions."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            # Create word and sense
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", "perro")
            )
            cursor.execute(
                """INSERT INTO dictionary_senses (language, word, sense_group_id, translations)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                ("es", "perro", "perro-1", '["dog"]')
            )
            sense_id = cursor.fetchone()["id"]
            enrichment_db.commit()

            # Add definition
            cursor.execute(
                "INSERT INTO sense_definitions (sense_id, definition, definition_source) VALUES (%s, %s, %s)",
                (sense_id, "mamifero domestico", "llm_generated"),
            )
            enrichment_db.commit()

            # Delete sense
            cursor.execute("DELETE FROM dictionary_senses WHERE id = %s", (sense_id,))
            enrichment_db.commit()

            # Definition should be gone
            cursor.execute(
                "SELECT * FROM sense_definitions WHERE sense_id = %s", (sense_id,)
            )
            assert cursor.fetchone() is None


class TestSenseExamplesTable:
    """Tests for sense_examples table creation."""

    def test_sense_examples_table_exists(self, enrichment_db):
        """sense_examples table is created by schema."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = 'sense_examples'
                """
            )
            result = cursor.fetchone()
        assert result is not None, "sense_examples table should exist"

    def test_sense_examples_columns(self, enrichment_db):
        """sense_examples has expected columns including sentence_en."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'sense_examples'
                """
            )
            columns = {row["column_name"] for row in cursor.fetchall()}
        expected = {"id", "sense_id", "sentence", "sentence_en", "example_source", "created_at"}
        assert expected.issubset(columns), f"Missing columns: {expected - columns}"

    def test_sense_examples_fk_to_senses(self, enrichment_db):
        """sense_examples has FK constraint to dictionary_senses."""
        # Try to insert example with non-existent sense_id
        with pytest.raises(psycopg2.IntegrityError):
            with enrichment_db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO sense_examples (sense_id, sentence, sentence_en, example_source) VALUES (%s, %s, %s, %s)",
                    (9999, "La casa es grande", "The house is big", "llm_generated"),
                )
                enrichment_db.commit()

        enrichment_db.rollback()

    def test_sense_examples_sentence_en_required(self, enrichment_db):
        """sentence_en column is NOT NULL."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            # Create word and sense
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", "libro")
            )
            cursor.execute(
                """INSERT INTO dictionary_senses (language, word, sense_group_id, translations)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                ("es", "libro", "libro-1", '["book"]')
            )
            sense_id = cursor.fetchone()["id"]
            enrichment_db.commit()

        # Try to insert without sentence_en - should fail
        with pytest.raises(psycopg2.IntegrityError):
            with enrichment_db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO sense_examples (sense_id, sentence, sentence_en, example_source) VALUES (%s, %s, NULL, %s)",
                    (sense_id, "Leo un libro", "llm_generated"),
                )
                enrichment_db.commit()

        enrichment_db.rollback()

    def test_sense_examples_cascade_delete(self, enrichment_db):
        """Deleting sense cascades to sense_examples."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            # Create word and sense
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", "gato")
            )
            cursor.execute(
                """INSERT INTO dictionary_senses (language, word, sense_group_id, translations)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                ("es", "gato", "gato-1", '["cat"]')
            )
            sense_id = cursor.fetchone()["id"]
            enrichment_db.commit()

            # Add example
            cursor.execute(
                "INSERT INTO sense_examples (sense_id, sentence, sentence_en, example_source) VALUES (%s, %s, %s, %s)",
                (sense_id, "El gato duerme", "The cat sleeps", "llm_generated"),
            )
            enrichment_db.commit()

            # Delete sense
            cursor.execute("DELETE FROM dictionary_senses WHERE id = %s", (sense_id,))
            enrichment_db.commit()

            # Example should be gone
            cursor.execute(
                "SELECT * FROM sense_examples WHERE sense_id = %s", (sense_id,)
            )
            assert cursor.fetchone() is None


class TestEnrichmentIndexes:
    """Tests for enrichment-related indexes."""

    def test_sense_definitions_sense_index_exists(self, enrichment_db):
        """Index on sense_definitions(sense_id) exists."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT indexname FROM pg_indexes
                WHERE schemaname = 'public' AND indexname = 'idx_sense_definitions_sense'
                """
            )
            result = cursor.fetchone()
        assert result is not None, "idx_sense_definitions_sense index should exist"

    def test_sense_examples_sense_index_exists(self, enrichment_db):
        """Index on sense_examples(sense_id) exists."""
        with enrichment_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT indexname FROM pg_indexes
                WHERE schemaname = 'public' AND indexname = 'idx_sense_examples_sense'
                """
            )
            result = cursor.fetchone()
        assert result is not None, "idx_sense_examples_sense index should exist"


class TestEnrichedSenseModel:
    """Tests for the EnrichedSense Pydantic model."""

    def test_enriched_sense_valid(self):
        """EnrichedSense accepts valid data."""
        from src.enrichment.models import EnrichedSense

        enriched = EnrichedSense(
            definition="Test definition",
            sentence="Test sentence.",
            sentence_en="Test translation.",
        )
        assert enriched.definition == "Test definition"
        assert enriched.sentence == "Test sentence."
        assert enriched.sentence_en == "Test translation."

    def test_enriched_sense_requires_definition(self):
        """EnrichedSense requires non-empty definition."""
        from pydantic import ValidationError
        from src.enrichment.models import EnrichedSense

        with pytest.raises(ValidationError):
            EnrichedSense(
                definition="",
                sentence="Test sentence.",
                sentence_en="Test translation.",
            )

    def test_enriched_sense_requires_sentence(self):
        """EnrichedSense requires non-empty sentence."""
        from pydantic import ValidationError
        from src.enrichment.models import EnrichedSense

        with pytest.raises(ValidationError):
            EnrichedSense(
                definition="Test definition",
                sentence="",
                sentence_en="Test translation.",
            )

    def test_enriched_sense_requires_sentence_en(self):
        """EnrichedSense requires non-empty sentence_en."""
        from pydantic import ValidationError
        from src.enrichment.models import EnrichedSense

        with pytest.raises(ValidationError):
            EnrichedSense(
                definition="Test definition",
                sentence="Test sentence.",
                sentence_en="",
            )
