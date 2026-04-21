"""
Dictionary Schema Module

Defines the normalized SQL schema for dictionary storage.
Used at dictionary generation time (not runtime).
"""

import sqlite3

# Schema definition as SQL strings
DICTIONARY_WORDS_SCHEMA = """
CREATE TABLE IF NOT EXISTS dictionary_words (
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  frequency_rank INTEGER,
  ipa_peninsular TEXT,
  ipa_south_america TEXT,
  ipa_standard TEXT,
  PRIMARY KEY (language, word)
)
"""

DICTIONARY_SENSES_SCHEMA = """
CREATE TABLE IF NOT EXISTS dictionary_senses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_group_id TEXT NOT NULL,
  primary_translation TEXT,
  translations TEXT,
  definition TEXT,
  example TEXT,
  example_english TEXT,
  type TEXT,
  gender TEXT,
  has_english_source INTEGER DEFAULT 1,
  UNIQUE (language, word, sense_group_id),
  FOREIGN KEY (language, word) REFERENCES dictionary_words(language, word)
)
"""

INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_words_frequency ON dictionary_words(language, frequency_rank)",
    "CREATE INDEX IF NOT EXISTS idx_senses_word ON dictionary_senses(language, word)",
    "CREATE INDEX IF NOT EXISTS idx_senses_type ON dictionary_senses(language, type)",
    "CREATE INDEX IF NOT EXISTS idx_senses_translation ON dictionary_senses(language, primary_translation)",
]


def create_tables(conn: sqlite3.Connection) -> None:
    """
    Create dictionary tables and indexes.

    Idempotent - safe to call multiple times.

    Args:
        conn: SQLite connection
    """
    cursor = conn.cursor()
    cursor.execute(DICTIONARY_WORDS_SCHEMA)
    cursor.execute(DICTIONARY_SENSES_SCHEMA)
    for index_sql in INDEXES:
        cursor.execute(index_sql)
    conn.commit()


def drop_tables(conn: sqlite3.Connection) -> None:
    """
    Drop dictionary tables (for rebuild).

    Args:
        conn: SQLite connection
    """
    cursor = conn.cursor()
    # Drop indexes first (though they'll be dropped with tables anyway)
    cursor.execute("DROP INDEX IF EXISTS idx_words_frequency")
    cursor.execute("DROP INDEX IF EXISTS idx_senses_word")
    cursor.execute("DROP INDEX IF EXISTS idx_senses_type")
    cursor.execute("DROP INDEX IF EXISTS idx_senses_translation")
    # Drop tables (senses first due to FK)
    cursor.execute("DROP TABLE IF EXISTS dictionary_senses")
    cursor.execute("DROP TABLE IF EXISTS dictionary_words")
    conn.commit()


def validate_schema(conn: sqlite3.Connection) -> bool:
    """
    Check if dictionary schema exists and is valid.

    Args:
        conn: SQLite connection

    Returns:
        True if both tables exist with correct columns
    """
    cursor = conn.cursor()

    # Check dictionary_words table
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='dictionary_words'"
    )
    if not cursor.fetchone():
        return False

    # Check dictionary_senses table
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='dictionary_senses'"
    )
    if not cursor.fetchone():
        return False

    # Optionally check for required columns
    cursor.execute("PRAGMA table_info(dictionary_words)")
    word_columns = {row[1] for row in cursor.fetchall()}
    required_word_cols = {'language', 'word', 'frequency_rank', 'ipa_peninsular', 'ipa_south_america', 'ipa_standard'}
    if not required_word_cols.issubset(word_columns):
        return False

    cursor.execute("PRAGMA table_info(dictionary_senses)")
    sense_columns = {row[1] for row in cursor.fetchall()}
    required_sense_cols = {'id', 'language', 'word', 'sense_group_id', 'primary_translation', 'translations', 'definition', 'gender'}
    if not required_sense_cols.issubset(sense_columns):
        return False

    return True


def clear_language(conn: sqlite3.Connection, language: str) -> int:
    """
    Clear all dictionary data for a specific language.

    Useful for rebuilding a single language without affecting others.

    Args:
        conn: SQLite connection
        language: Language code to clear

    Returns:
        Number of words deleted
    """
    cursor = conn.cursor()
    # Delete senses first (FK)
    cursor.execute("DELETE FROM dictionary_senses WHERE language = ?", (language,))
    cursor.execute("DELETE FROM dictionary_words WHERE language = ?", (language,))
    deleted = cursor.rowcount
    conn.commit()
    return deleted
