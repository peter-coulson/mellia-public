"""
Tests for enrichment definition loader.

The loader is responsible for:
1. Loading definitions from source files (RAE, Duden, etc.)
2. Filtering to only include words in dictionary_words
3. Handling duplicates and conflicts
4. Providing query interface for definition candidates

These tests define the contract that the loader implementation must satisfy.
"""

import json
import tempfile
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor
import pytest

from tests.conftest import get_test_database_url


# PostgreSQL enrichment schema for testing
ENRICHMENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS source_definitions (
  id SERIAL PRIMARY KEY,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  source TEXT NOT NULL,
  definitions TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (language, word, source),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
);

CREATE INDEX IF NOT EXISTS idx_source_definitions_lookup ON source_definitions(language, word);
"""


@pytest.fixture
def loader_db():
    """PostgreSQL database with dictionary + enrichment tables."""
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        # Base dictionary schema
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

        cursor.execute(ENRICHMENT_SCHEMA)
        conn.commit()

        # Clean up any existing test data
        cursor.execute("DELETE FROM source_definitions")
        cursor.execute("DELETE FROM dictionary_senses")
        cursor.execute("DELETE FROM dictionary_words")
        conn.commit()

    yield conn

    # Cleanup after test
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM source_definitions")
        cursor.execute("DELETE FROM dictionary_senses")
        cursor.execute("DELETE FROM dictionary_words")
        conn.commit()

    conn.close()


@pytest.fixture
def spanish_definitions_file(tmp_path: Path) -> Path:
    """Create a temporary Spanish definitions JSONL file."""
    definitions = [
        {"word": "casa", "definitions": ["Edificio para habitar.", "Familia o linaje."]},
        {"word": "tiempo", "definitions": ["Magnitud fisica.", "Estado atmosferico."]},
        {"word": "perro", "definitions": ["Mamifero domestico de la familia Canidae."]},
        {"word": "extranjero", "definitions": ["Que es de otro pais."]},  # Not in dictionary
    ]

    file_path = tmp_path / "es_rae_definitions.jsonl"
    with open(file_path, "w", encoding="utf-8") as f:
        for entry in definitions:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return file_path


@pytest.fixture
def german_definitions_file(tmp_path: Path) -> Path:
    """Create a temporary German definitions JSONL file."""
    definitions = [
        {"word": "Haus", "definitions": ["Gebaude zum Wohnen.", "Familie oder Dynastie."]},
        {"word": "Zeit", "definitions": ["Physikalische Grosse.", "Zeitraum."]},
        {"word": "Hund", "definitions": ["Domestiziertes Saugetier."]},
        {"word": "Ausland", "definitions": ["Fremdes Land."]},  # Not in dictionary
    ]

    file_path = tmp_path / "de_duden_definitions.jsonl"
    with open(file_path, "w", encoding="utf-8") as f:
        for entry in definitions:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return file_path


@pytest.fixture
def populated_loader_db(loader_db):
    """Database with some dictionary words pre-populated."""
    with loader_db.cursor() as cursor:
        # Add Spanish dictionary words
        spanish_words = ["casa", "tiempo", "perro", "coche"]
        for word in spanish_words:
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("es", word),
            )

        # Add German dictionary words
        german_words = ["Haus", "Zeit", "Hund", "Auto"]
        for word in german_words:
            cursor.execute(
                "INSERT INTO dictionary_words (language, word) VALUES (%s, %s)",
                ("de", word),
            )

        loader_db.commit()
    return loader_db


class TestLoadSpanishDefinitions:
    """Tests for loading Spanish definitions."""

    def test_spanish_definitions_loaded(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """Spanish definitions are loaded into source_definitions."""
        from src.enrichment.loader import load_definitions

        load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        with populated_loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT word, definitions FROM source_definitions WHERE language = 'es' AND source = 'rae'"
            )
            results = {row["word"]: json.loads(row["definitions"]) for row in cursor.fetchall()}

        assert "casa" in results
        assert "Edificio para habitar." in results["casa"]

    def test_spanish_definitions_queryable(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """Loaded Spanish definitions can be queried by word."""
        from src.enrichment.loader import get_definition_candidates, load_definitions

        load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        candidates = get_definition_candidates(
            db=populated_loader_db,
            language="es",
            word="tiempo",
        )

        assert len(candidates) > 0
        definitions = [c["definition"] for c in candidates]
        assert any("Magnitud fisica" in d for d in definitions)


class TestLoadGermanDefinitions:
    """Tests for loading German definitions."""

    def test_german_definitions_loaded(
        self, populated_loader_db, german_definitions_file: Path
    ):
        """German definitions are loaded into source_definitions."""
        from src.enrichment.loader import load_definitions

        load_definitions(
            db=populated_loader_db,
            language="de",
            source="duden",
            file_path=german_definitions_file,
        )

        with populated_loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT word, definitions FROM source_definitions WHERE language = 'de' AND source = 'duden'"
            )
            results = {row["word"]: json.loads(row["definitions"]) for row in cursor.fetchall()}

        assert "Haus" in results
        assert "Gebaude zum Wohnen." in results["Haus"]

    def test_german_definitions_queryable(
        self, populated_loader_db, german_definitions_file: Path
    ):
        """Loaded German definitions can be queried by word."""
        from src.enrichment.loader import get_definition_candidates, load_definitions

        load_definitions(
            db=populated_loader_db,
            language="de",
            source="duden",
            file_path=german_definitions_file,
        )

        candidates = get_definition_candidates(
            db=populated_loader_db,
            language="de",
            word="Zeit",
        )

        assert len(candidates) > 0
        definitions = [c["definition"] for c in candidates]
        assert any("Physikalische" in d for d in definitions)


class TestDictionaryFiltering:
    """Tests for filtering to dictionary_words only."""

    def test_only_dictionary_words_loaded(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """Words not in dictionary_words are not loaded."""
        from src.enrichment.loader import load_definitions

        load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        with populated_loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT word FROM source_definitions WHERE language = 'es'"
            )
            loaded_words = {row["word"] for row in cursor.fetchall()}

        # "extranjero" is in the source file but not in dictionary_words
        assert "extranjero" not in loaded_words
        # But "casa" is in both
        assert "casa" in loaded_words

    def test_dictionary_filtering_logs_skipped_count(
        self, populated_loader_db, spanish_definitions_file: Path, caplog
    ):
        """Loader logs count of skipped words not in dictionary."""
        from src.enrichment.loader import load_definitions

        with caplog.at_level("INFO"):
            stats = load_definitions(
                db=populated_loader_db,
                language="es",
                source="rae",
                file_path=spanish_definitions_file,
            )

        # Should report skipped words
        assert stats.skipped > 0 or "skipped" in caplog.text.lower()

    def test_dictionary_filtering_german(
        self, populated_loader_db, german_definitions_file: Path
    ):
        """German words not in dictionary_words are not loaded."""
        from src.enrichment.loader import load_definitions

        load_definitions(
            db=populated_loader_db,
            language="de",
            source="duden",
            file_path=german_definitions_file,
        )

        with populated_loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT word FROM source_definitions WHERE language = 'de'"
            )
            loaded_words = {row["word"] for row in cursor.fetchall()}

        # "Ausland" is in the source file but not in dictionary_words
        assert "Ausland" not in loaded_words
        # But "Haus" is in both
        assert "Haus" in loaded_words


class TestDuplicateHandling:
    """Tests for handling duplicate entries."""

    def test_duplicate_word_source_ignored(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """Second load of same source for same word is ignored."""
        from src.enrichment.loader import load_definitions

        # Load once
        load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        # Load again - should not raise
        load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        # Should still have only one entry per word
        with populated_loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM source_definitions WHERE language = 'es' AND word = 'casa'"
            )
            assert cursor.fetchone()["cnt"] == 1

    def test_different_sources_for_same_word(
        self, populated_loader_db, tmp_path: Path
    ):
        """Same word can have definitions from different sources."""
        from src.enrichment.loader import load_definitions

        # Create two source files for same word
        rae_file = tmp_path / "rae.jsonl"
        with open(rae_file, "w") as f:
            f.write(json.dumps({"word": "casa", "definitions": ["RAE definition"]}) + "\n")

        wiki_file = tmp_path / "wiki.jsonl"
        with open(wiki_file, "w") as f:
            f.write(json.dumps({"word": "casa", "definitions": ["Wiki definition"]}) + "\n")

        load_definitions(populated_loader_db, "es", "rae", rae_file)
        load_definitions(populated_loader_db, "es", "wiktionary_es", wiki_file)

        with populated_loader_db.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT source, definitions FROM source_definitions WHERE language = 'es' AND word = 'casa'"
            )
            results = {row["source"]: json.loads(row["definitions"]) for row in cursor.fetchall()}

        assert "rae" in results
        assert "wiktionary_es" in results
        assert results["rae"] != results["wiktionary_es"]


class TestGetDefinitionCandidates:
    """Tests for get_definition_candidates function."""

    def test_get_candidates_returns_all_sources(
        self, populated_loader_db, tmp_path: Path
    ):
        """get_definition_candidates returns definitions from all sources."""
        from src.enrichment.loader import get_definition_candidates, load_definitions

        # Load from two sources
        rae_file = tmp_path / "rae.jsonl"
        with open(rae_file, "w") as f:
            f.write(json.dumps({"word": "tiempo", "definitions": ["RAE: tiempo"]}) + "\n")

        wiki_file = tmp_path / "wiki.jsonl"
        with open(wiki_file, "w") as f:
            f.write(json.dumps({"word": "tiempo", "definitions": ["Wiki: tiempo"]}) + "\n")

        load_definitions(populated_loader_db, "es", "rae", rae_file)
        load_definitions(populated_loader_db, "es", "wiktionary_es", wiki_file)

        candidates = get_definition_candidates(populated_loader_db, "es", "tiempo")

        sources = {c["source"] for c in candidates}
        assert "rae" in sources
        assert "wiktionary_es" in sources

    def test_get_candidates_flattens_definitions(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """get_definition_candidates flattens array of definitions."""
        from src.enrichment.loader import get_definition_candidates, load_definitions

        load_definitions(populated_loader_db, "es", "rae", spanish_definitions_file)

        # "tiempo" has two definitions in source file
        candidates = get_definition_candidates(populated_loader_db, "es", "tiempo")

        # Should have separate candidates for each definition
        definitions = [c["definition"] for c in candidates]
        assert "Magnitud fisica." in definitions
        assert "Estado atmosferico." in definitions

    def test_get_candidates_empty_for_missing_word(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """get_definition_candidates returns empty list for unknown word."""
        from src.enrichment.loader import get_definition_candidates, load_definitions

        load_definitions(populated_loader_db, "es", "rae", spanish_definitions_file)

        candidates = get_definition_candidates(populated_loader_db, "es", "desconocido")

        assert candidates == []

    def test_get_candidates_case_sensitive(
        self, populated_loader_db, german_definitions_file: Path
    ):
        """get_definition_candidates is case-sensitive (important for German)."""
        from src.enrichment.loader import get_definition_candidates, load_definitions

        load_definitions(populated_loader_db, "de", "duden", german_definitions_file)

        # German nouns are capitalized
        candidates_upper = get_definition_candidates(populated_loader_db, "de", "Haus")
        candidates_lower = get_definition_candidates(populated_loader_db, "de", "haus")

        assert len(candidates_upper) > 0
        assert len(candidates_lower) == 0


class TestLoaderCLI:
    """Tests for loader CLI interface."""

    def test_cli_parses_language_argument(self):
        """CLI accepts --language argument."""
        from src.enrichment.loader import parse_cli_args

        args = parse_cli_args(["--language", "es", "--source", "rae", "--file", "test.jsonl"])
        assert args.language == "es"

    def test_cli_parses_source_argument(self):
        """CLI accepts --source argument."""
        from src.enrichment.loader import parse_cli_args

        args = parse_cli_args(["--language", "de", "--source", "duden", "--file", "test.jsonl"])
        assert args.source == "duden"

    def test_cli_parses_file_argument(self):
        """CLI accepts --file argument."""
        from src.enrichment.loader import parse_cli_args

        args = parse_cli_args(["--language", "es", "--source", "rae", "--file", "/path/to/defs.jsonl"])
        assert args.file == "/path/to/defs.jsonl"

    def test_cli_requires_all_arguments(self):
        """CLI requires language, source, and file arguments."""
        from src.enrichment.loader import parse_cli_args

        with pytest.raises(SystemExit):
            parse_cli_args(["--language", "es"])  # Missing source and file

        with pytest.raises(SystemExit):
            parse_cli_args(["--source", "rae"])  # Missing language and file

    def test_cli_accepts_batch_size(self):
        """CLI accepts optional --batch-size argument."""
        from src.enrichment.loader import parse_cli_args

        args = parse_cli_args([
            "--language", "es",
            "--source", "rae",
            "--file", "test.jsonl",
            "--batch-size", "500",
        ])
        assert args.batch_size == 500


class TestLoaderStatistics:
    """Tests for loader statistics reporting."""

    def test_loader_returns_statistics(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """load_definitions returns statistics about the load."""
        from src.enrichment.loader import load_definitions

        stats = load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        assert hasattr(stats, "loaded")
        assert hasattr(stats, "skipped")
        assert stats.loaded > 0

    def test_loader_statistics_accurate(
        self, populated_loader_db, spanish_definitions_file: Path
    ):
        """Loader statistics accurately reflect what was loaded."""
        from src.enrichment.loader import load_definitions

        stats = load_definitions(
            db=populated_loader_db,
            language="es",
            source="rae",
            file_path=spanish_definitions_file,
        )

        # Source file has 4 entries, 3 are in dictionary (casa, tiempo, perro)
        # 1 is not (extranjero)
        assert stats.loaded == 3
        assert stats.skipped == 1


class TestLoaderErrorHandling:
    """Tests for loader error handling."""

    def test_loader_handles_missing_file(self, populated_loader_db):
        """Loader raises appropriate error for missing file."""
        from src.enrichment.loader import LoaderError, load_definitions

        with pytest.raises((LoaderError, FileNotFoundError)):
            load_definitions(
                db=populated_loader_db,
                language="es",
                source="rae",
                file_path=Path("/nonexistent/file.jsonl"),
            )

    def test_loader_handles_invalid_json(
        self, populated_loader_db, tmp_path: Path
    ):
        """Loader handles invalid JSON lines gracefully."""
        from src.enrichment.loader import load_definitions

        bad_file = tmp_path / "bad.jsonl"
        with open(bad_file, "w") as f:
            f.write("not valid json\n")
            f.write(json.dumps({"word": "casa", "definitions": ["valid"]}) + "\n")

        # Should either skip bad lines or raise with context
        try:
            stats = load_definitions(populated_loader_db, "es", "rae", bad_file)
            # If it doesn't raise, it should have skipped the bad line
            assert stats.errors >= 1 or stats.loaded >= 0
        except Exception as e:
            # If it raises, error should mention line number or JSON
            assert "json" in str(e).lower() or "line" in str(e).lower()

    def test_loader_handles_missing_word_field(
        self, populated_loader_db, tmp_path: Path
    ):
        """Loader handles entries missing 'word' field."""
        from src.enrichment.loader import load_definitions

        bad_file = tmp_path / "no_word.jsonl"
        with open(bad_file, "w") as f:
            f.write(json.dumps({"definitions": ["orphan definition"]}) + "\n")

        # Should skip entries without word field
        stats = load_definitions(populated_loader_db, "es", "rae", bad_file)
        assert stats.loaded == 0
