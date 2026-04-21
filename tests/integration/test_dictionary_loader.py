"""
Integration tests for DictionaryLoader.

Tests the full loader pipeline including:
- Frequency rank lookup
- Passing frequency_rank to group_senses
- Tiered sense capping (5-4-3-2 algorithm)
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import tempfile
from pathlib import Path

import pytest

from src.dictionary.loader import DictionaryLoader
from tests.conftest import get_test_database_url


@pytest.fixture
def loader_db():
    """PostgreSQL database with dictionary schema."""
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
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
        """)
        conn.commit()

        # Clean up any existing test data
        cursor.execute("DELETE FROM dictionary_senses")
        cursor.execute("DELETE FROM dictionary_words")
        conn.commit()

    yield conn

    # Cleanup after test
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM dictionary_senses")
        cursor.execute("DELETE FROM dictionary_words")
        conn.commit()

    conn.close()


def create_mock_entry_with_many_senses(word: str, num_senses: int = 10) -> dict:
    """
    Create a mock wiktextract entry with many distinct senses.

    Each sense has a unique English translation to ensure they don't get merged.
    """
    senses = []
    translations = []

    for i in range(num_senses):
        senses.append({
            "glosses": [f"Meaning {i+1} for {word}"],
            "tags": ["noun"],
        })
        translations.append({
            "lang_code": "en",
            "lang": "Ingles",
            "word": f"meaning{i+1}",
            "sense_index": str(i+1),
        })

    return {
        "word": word,
        "pos": "noun",
        "lang_code": "es",
        "lang": "Espanol",
        "senses": senses,
        "translations": translations,
        "sounds": [{"ipa": "[test]"}],
    }


class TestFrequencyCapping:
    """Test that loader applies frequency-based sense capping."""

    def test_top_100_word_capped_at_5_senses(self, loader_db):
        """Words in top 100 should have max 5 senses."""
        loader = DictionaryLoader(loader_db, "es")

        # Mock frequency map with rank 12 (top 100)
        loader.frequency_map = {"por": 12}

        # Create entry with 10 senses
        entry = create_mock_entry_with_many_senses("por", num_senses=10)

        # Load it
        loader.load_entry(entry)
        loader_db.commit()

        # Verify capped at 5
        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM dictionary_senses WHERE word = 'por'"
            )
            count = cursor.fetchone()["cnt"]

        assert count == 5, f"Expected 5 senses for rank 12 word, got {count}"

    def test_rank_101_500_capped_at_4_senses(self, loader_db):
        """Words ranked 101-500 should have max 4 senses."""
        loader = DictionaryLoader(loader_db, "es")
        loader.frequency_map = {"comun": 250}

        entry = create_mock_entry_with_many_senses("comun", num_senses=10)
        loader.load_entry(entry)
        loader_db.commit()

        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM dictionary_senses WHERE word = 'comun'"
            )
            count = cursor.fetchone()["cnt"]

        assert count == 4, f"Expected 4 senses for rank 250 word, got {count}"

    def test_rank_501_1000_capped_at_3_senses(self, loader_db):
        """Words ranked 501-1000 should have max 3 senses."""
        loader = DictionaryLoader(loader_db, "es")
        loader.frequency_map = {"ejemplo": 750}

        entry = create_mock_entry_with_many_senses("ejemplo", num_senses=10)
        loader.load_entry(entry)
        loader_db.commit()

        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM dictionary_senses WHERE word = 'ejemplo'"
            )
            count = cursor.fetchone()["cnt"]

        assert count == 3, f"Expected 3 senses for rank 750 word, got {count}"

    def test_rank_1001_5000_capped_at_2_senses(self, loader_db):
        """Words ranked 1001-5000 should have max 2 senses."""
        loader = DictionaryLoader(loader_db, "es")
        loader.frequency_map = {"raro": 2500}

        entry = create_mock_entry_with_many_senses("raro", num_senses=10)
        loader.load_entry(entry)
        loader_db.commit()

        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM dictionary_senses WHERE word = 'raro'"
            )
            count = cursor.fetchone()["cnt"]

        assert count == 2, f"Expected 2 senses for rank 2500 word, got {count}"

    def test_unranked_word_no_cap(self, loader_db):
        """Words without frequency rank should not be capped."""
        loader = DictionaryLoader(loader_db, "es")
        loader.frequency_map = {}  # Empty - no frequency data

        entry = create_mock_entry_with_many_senses("rarissimo", num_senses=10)
        loader.load_entry(entry)
        loader_db.commit()

        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM dictionary_senses WHERE word = 'rarissimo'"
            )
            count = cursor.fetchone()["cnt"]

        # Should have all 10 senses (no cap)
        assert count == 10, f"Expected 10 senses for unranked word, got {count}"


class TestFrequencyRankStorage:
    """Test that loader stores frequency rank in dictionary_words."""

    def test_stores_frequency_rank(self, loader_db):
        """Loader should store frequency_rank in dictionary_words table."""
        loader = DictionaryLoader(loader_db, "es")
        loader.frequency_map = {"test": 42}

        entry = create_mock_entry_with_many_senses("test", num_senses=3)
        loader.load_entry(entry)
        loader_db.commit()

        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT frequency_rank FROM dictionary_words WHERE word = 'test'"
            )
            rank = cursor.fetchone()["frequency_rank"]

        assert rank == 42


class TestEnglishSourcePrioritization:
    """Test that English-sourced senses are prioritized during capping."""

    def test_prioritizes_english_sources_when_capping(self, loader_db):
        """When capping, should keep English-sourced senses over fallback."""
        loader = DictionaryLoader(loader_db, "es")
        loader.frequency_map = {"tiempo": 50}  # Top 100 = max 5

        # Create entry with 3 English senses + 5 fallback senses
        entry = {
            "word": "tiempo",
            "pos": "noun",
            "lang_code": "es",
            "lang": "Espanol",
            "senses": [
                {"glosses": ["Magnitud fisica"], "tags": ["noun"]},
                {"glosses": ["Estado atmosferico"], "tags": ["noun"]},
                {"glosses": ["Epoca"], "tags": ["noun"]},
                {"glosses": ["Duracion"], "tags": ["noun"]},
                {"glosses": ["Fallback 1"], "tags": ["noun"]},
                {"glosses": ["Fallback 2"], "tags": ["noun"]},
                {"glosses": ["Fallback 3"], "tags": ["noun"]},
                {"glosses": ["Fallback 4"], "tags": ["noun"]},
            ],
            "translations": [
                {"lang_code": "en", "word": "time", "sense_index": "1"},
                {"lang_code": "en", "word": "weather", "sense_index": "2"},
                {"lang_code": "en", "word": "period", "sense_index": "3"},
                {"lang_code": "en", "word": "duration", "sense_index": "4"},
                # No English for senses 5-8 (fallbacks)
            ],
            "sounds": [{"ipa": "[tjempo]"}],
        }

        loader.load_entry(entry)
        loader_db.commit()

        # Should have max 5 senses
        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM dictionary_senses WHERE word = 'tiempo'"
            )
            count = cursor.fetchone()["cnt"]
        assert count == 5, f"Expected 5 senses (capped), got {count}"

        # Check that English-sourced senses are prioritized
        with loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT translations, has_english_source
                FROM dictionary_senses
                WHERE word = 'tiempo'
                ORDER BY has_english_source DESC
                """
            )
            results = cursor.fetchall()

        # First senses should have has_english_source=True
        english_count = sum(1 for r in results if r["has_english_source"])
        assert english_count >= 4, f"Expected at least 4 English-sourced senses, got {english_count}"
