"""
Dictionary Query Service

Provides read access to the normalized dictionary tables:
- dictionary_words: word-level data with IPA
- dictionary_senses: sense-level data with translations

All IPA is pre-computed at load time - no runtime selection needed.
"""

import json
from dataclasses import dataclass

from psycopg2.extras import RealDictCursor

from src.config.translation_filters import filter_translations
from src.dictionary.sense_grouping import SenseGroup


@dataclass
class DictionaryEntry:
    """A dictionary word with its sense groups."""
    word: str
    sense_groups: list[SenseGroup]
    ipa_peninsular: str | None = None
    ipa_south_america: str | None = None
    ipa_standard: str | None = None


def get_ipa_column(language: str, region: str) -> str:
    """Map user's region preference to IPA column name."""
    if language == 'es':
        if region == 'peninsular':
            return 'ipa_peninsular'
        else:  # colombian, mexican, rioplatense → all use south_america
            return 'ipa_south_america'
    elif language == 'de':
        return 'ipa_standard'
    return 'ipa_standard'


class DictionaryService:
    """
    Read-only service for querying dictionary tables.

    Uses normalized schema with pre-computed IPA.
    """

    def __init__(self, db):
        self.db = db

    def get_entry(self, language: str, word: str) -> DictionaryEntry | None:
        """Load a dictionary entry with its sense groups."""
        # Get word-level data
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT word, ipa_peninsular, ipa_south_america, ipa_standard
                FROM dictionary_words
                WHERE language = %s AND word = %s
                """,
                (language, word),
            )
            word_row = cur.fetchone()

        if word_row is None:
            return None

        # Get sense groups
        sense_groups = self.get_sense_groups(language, word)

        return DictionaryEntry(
            word=word_row["word"],
            sense_groups=sense_groups,
            ipa_peninsular=word_row["ipa_peninsular"],
            ipa_south_america=word_row["ipa_south_america"],
            ipa_standard=word_row["ipa_standard"],
        )

    def get_sense_groups(self, language: str, word: str) -> list[SenseGroup]:
        """Get sense groups for a word from dictionary_senses."""
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, translations, example, example_english, type, has_english_source
                FROM dictionary_senses
                WHERE language = %s AND word = %s
                """,
                (language, word),
            )
            rows = cur.fetchall()

        result = []
        for row in rows:
            # Parse translations JSON array
            translations_json = row["translations"]
            try:
                translations = json.loads(translations_json) if translations_json else []
            except json.JSONDecodeError:
                translations = []

            # Apply query-time translation filtering
            translations = filter_translations(translations, language, source_word=word)

            # Skip senses where all translations were filtered out
            if not translations:
                continue

            result.append(SenseGroup(
                translations=translations,
                example=row["example"],
                type=row["type"],
                has_english_source=bool(row["has_english_source"]),
                example_english=row["example_english"],
                sense_id=row["id"],
            ))

        return result

    def search_words(
        self, language: str, prefix: str, limit: int = 20
    ) -> list[str]:
        """Autocomplete search using prefix matching."""
        if not prefix:
            return []

        escaped_prefix = (
            prefix.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )

        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT word
                FROM dictionary_words
                WHERE language = %s AND word LIKE %s ESCAPE '\\'
                ORDER BY word
                LIMIT %s
                """,
                (language, f"{escaped_prefix}%", limit),
            )
            rows = cur.fetchall()

        return [row["word"] for row in rows]

    def search_words_detailed(
        self, language: str, prefix: str, limit: int = 20
    ) -> list[dict]:
        """Search with detailed results including meaning and sense count.

        Applies translation filtering to ensure sense counts reflect what
        users will actually see when expanding a word.
        """
        if not prefix:
            return []

        escaped_prefix = (
            prefix.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )

        # Get candidate words (fetch more than limit since some may be filtered out)
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT word
                FROM dictionary_words
                WHERE language = %s AND word LIKE %s ESCAPE '\\'
                ORDER BY word
                LIMIT %s
                """,
                (language, f"{escaped_prefix}%", limit * 2),
            )
            word_rows = cur.fetchall()

        if not word_rows:
            return []

        words = [row["word"] for row in word_rows]

        # Batch fetch all senses for these words
        placeholders = ",".join(["%s"] * len(words))
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT word, translations, primary_translation
                FROM dictionary_senses
                WHERE language = %s AND word IN ({placeholders})
                """,
                [language] + words,
            )
            sense_rows = cur.fetchall()

        # Group senses by word and apply filtering
        word_senses: dict[str, list[dict]] = {w: [] for w in words}
        for row in sense_rows:
            word = row["word"]
            translations_json = row["translations"]
            try:
                translations = json.loads(translations_json) if translations_json else []
            except json.JSONDecodeError:
                translations = []

            # Apply query-time translation filtering
            filtered = filter_translations(translations, language, source_word=word)

            # Only count senses that have valid translations after filtering
            if filtered:
                word_senses[word].append({
                    "translations": filtered,
                    "primary": row["primary_translation"],
                })

        # Build results, filtering out words with no valid senses
        results = []
        for word in words:
            senses = word_senses[word]
            if not senses:
                continue  # Skip words where all senses were filtered out

            # Use primary_translation from first sense, or first filtered translation
            first_sense = senses[0]
            meaning = first_sense["primary"] or (first_sense["translations"][0] if first_sense["translations"] else "")

            results.append({
                "word": word,
                "meaning": meaning,
                "sense_count": len(senses),
            })

            if len(results) >= limit:
                break

        return results

    def word_exists(self, language: str, word: str) -> bool:
        """Fast existence check for a word."""
        with self.db.cursor() as cur:
            cur.execute(
                """
                SELECT 1
                FROM dictionary_words
                WHERE language = %s AND word = %s
                LIMIT 1
                """,
                (language, word),
            )
            return cur.fetchone() is not None

    def get_ipa(self, language: str, word: str, region: str) -> str | None:
        """
        Get IPA pronunciation for word and region.

        IPA is pre-computed at load time - this just reads the correct column.
        """
        column = get_ipa_column(language, region)

        # Build query dynamically (safe since column name is from our function)
        with self.db.cursor() as cur:
            cur.execute(
                f"""
                SELECT {column}
                FROM dictionary_words
                WHERE language = %s AND word = %s
                """,
                (language, word),
            )
            row = cur.fetchone()

        if row is None:
            return None

        return row[0]
