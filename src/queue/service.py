"""
Queue Service

Determines what word/sense to show the user next for card creation.
Uses normalized dictionary schema (dictionary_words + dictionary_senses).

The queue is implicit - dictionary_senses in frequency order, with exclusions
via the cards and skipped tables. No priority feature - users work through
frequency order.
"""

import json
from dataclasses import dataclass

from psycopg2.extras import RealDictCursor

from src.config.translation_filters import filter_translations
from src.dictionary.sense_grouping import SenseGroup


@dataclass
class QueueItem:
    """A single item in the card creation queue."""
    word: str
    sense_group: SenseGroup
    sense_id: int  # Database ID for FK reference (source of truth)


class QueueService:
    """
    Service for managing the card creation queue.

    The queue determines what word/sense to show the user next.
    Words are ordered by frequency rank from the dictionary.
    """

    def __init__(self, db):
        """
        Initialize the queue service.

        Args:
            db: Database connection
        """
        self.db = db

    def get_next_sense(self, user_id: str, language: str) -> QueueItem | None:
        """
        Get next unprocessed sense for card creation.

        Uses a SQL query to find candidate senses in frequency order,
        excluding senses that have cards or are skipped. Fetches a batch
        to handle cases where query-time filtering removes all translations.

        Args:
            user_id: User ID
            language: Language code (e.g., 'es')

        Returns:
            QueueItem with the next sense to process, or None if queue is empty
        """
        # Fetch a batch of candidates to handle filtered-out translations
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT ds.id, ds.word,
                       ds.translations, ds.example, ds.example_english, ds.type,
                       dw.frequency_rank
                FROM dictionary_senses ds
                JOIN dictionary_words dw
                    ON ds.language = dw.language AND ds.word = dw.word
                LEFT JOIN cards c
                    ON c.user_id = %(user_id)s AND c.sense_id = ds.id
                LEFT JOIN skipped s
                    ON s.user_id = %(user_id)s
                    AND s.language = ds.language
                    AND (s.sense_id = ds.id
                         OR (s.word = ds.word AND s.sense_id IS NULL))
                WHERE ds.language = %(language)s
                  AND dw.frequency_rank IS NOT NULL
                  AND dw.frequency_rank <= 5000
                  AND c.id IS NULL
                  AND s.id IS NULL
                ORDER BY dw.frequency_rank, ds.primary_translation
                LIMIT 10
                """,
                {"user_id": user_id, "language": language}
            )
            rows = cur.fetchall()

        # Find first row with valid translations after filtering
        for row in rows:
            word = row["word"]

            # Parse translations JSON
            try:
                translations = json.loads(row["translations"]) if row["translations"] else []
            except json.JSONDecodeError:
                translations = []

            # Apply query-time translation filtering
            translations = filter_translations(translations, language, source_word=word)

            # Skip senses where all translations were filtered out
            if not translations:
                continue

            sense_group = SenseGroup(
                translations=translations,
                example=row["example"],
                type=row["type"],
                example_english=row["example_english"],
                sense_id=row["id"],
            )

            return QueueItem(
                word=word,
                sense_group=sense_group,
                sense_id=row["id"],
            )

        return None

    def get_queue_browser(
        self,
        user_id: str,
        language: str,
        limit: int = 100,
    ) -> dict:
        """
        Get queue data for browser UI.

        Returns a flat list of upcoming words with sense counts.
        Applies translation filtering to ensure sense counts match what
        users will see when creating cards.

        Args:
            user_id: User ID
            language: Language code
            limit: Maximum number of words to return

        Returns:
            Dict with words list and total count
        """
        # Fetch candidate words with frequency rank (fetch extra to handle filtering)
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT DISTINCT ds.word, MIN(dw.frequency_rank) as freq_rank
                FROM dictionary_senses ds
                JOIN dictionary_words dw
                    ON ds.language = dw.language AND ds.word = dw.word
                LEFT JOIN cards c
                    ON c.user_id = %(user_id)s AND c.sense_id = ds.id
                LEFT JOIN skipped s
                    ON s.user_id = %(user_id)s
                    AND s.language = ds.language
                    AND (s.sense_id = ds.id
                         OR (s.word = ds.word AND s.sense_id IS NULL))
                WHERE ds.language = %(language)s
                  AND dw.frequency_rank IS NOT NULL
                  AND dw.frequency_rank <= 5000
                  AND c.id IS NULL
                  AND s.id IS NULL
                GROUP BY ds.word
                ORDER BY MIN(dw.frequency_rank), ds.word
                LIMIT %(limit)s
                """,
                {"user_id": user_id, "language": language, "limit": limit}
            )
            word_rows = cur.fetchall()

        if not word_rows:
            return {"words": [], "total": 0}

        candidate_words = [row["word"] for row in word_rows]

        # Batch fetch senses for these words (excluding already carded/skipped)
        placeholders = ",".join(["%s"] * len(candidate_words))
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT ds.word, ds.translations
                FROM dictionary_senses ds
                LEFT JOIN cards c
                    ON c.user_id = %s AND c.sense_id = ds.id
                LEFT JOIN skipped s
                    ON s.user_id = %s
                    AND s.language = ds.language
                    AND (s.sense_id = ds.id
                         OR (s.word = ds.word AND s.sense_id IS NULL))
                WHERE ds.language = %s
                  AND ds.word IN ({placeholders})
                  AND c.id IS NULL
                  AND s.id IS NULL
                """,
                [user_id, user_id, language] + candidate_words,
            )
            sense_rows = cur.fetchall()

        # Group senses by word and apply filtering
        word_sense_counts: dict[str, int] = {}
        for row in sense_rows:
            word = row["word"]
            translations_json = row["translations"]
            try:
                translations = json.loads(translations_json) if translations_json else []
            except json.JSONDecodeError:
                translations = []

            # Apply query-time translation filtering
            filtered = filter_translations(translations, language, source_word=word)

            # Only count senses with valid translations after filtering
            if filtered:
                word_sense_counts[word] = word_sense_counts.get(word, 0) + 1

        # Build results in frequency order, skipping words with no valid senses
        words = [
            {"word": row["word"], "sense_count": word_sense_counts.get(row["word"], 0)}
            for row in word_rows
            if word_sense_counts.get(row["word"], 0) > 0
        ]

        # Get total count of available words (approximation - doesn't apply filtering)
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT COUNT(DISTINCT ds.word) as total
                FROM dictionary_senses ds
                JOIN dictionary_words dw
                    ON ds.language = dw.language AND ds.word = dw.word
                LEFT JOIN cards c
                    ON c.user_id = %(user_id)s AND c.sense_id = ds.id
                LEFT JOIN skipped s
                    ON s.user_id = %(user_id)s
                    AND s.language = ds.language
                    AND (s.sense_id = ds.id
                         OR (s.word = ds.word AND s.sense_id IS NULL))
                WHERE ds.language = %(language)s
                  AND dw.frequency_rank IS NOT NULL
                  AND dw.frequency_rank <= 5000
                  AND c.id IS NULL
                  AND s.id IS NULL
                """,
                {"user_id": user_id, "language": language}
            )
            total_row = cur.fetchone()

        return {
            "words": words,
            "total": total_row["total"] if total_row else 0,
        }

    def skip_word(self, user_id: str, language: str, word: str) -> None:
        """
        Skip entire word (all senses).

        Args:
            user_id: User ID
            language: Language code
            word: Word to skip
        """
        with self.db.cursor() as cur:
            # Remove any specific sense skips for this word first
            cur.execute(
                """
                DELETE FROM skipped
                WHERE user_id = %s AND language = %s AND word = %s AND sense_id IS NOT NULL
                """,
                (user_id, language, word)
            )

            # Insert word-level skip (sense_id = NULL)
            cur.execute(
                """
                INSERT INTO skipped (user_id, language, word, sense_id)
                VALUES (%s, %s, %s, NULL)
                ON CONFLICT (user_id, language, word) WHERE sense_id IS NULL DO NOTHING
                """,
                (user_id, language, word)
            )
        self.db.commit()

    def skip_sense(
        self,
        user_id: str,
        language: str,
        word: str,
        sense_id: int,
    ) -> None:
        """
        Skip specific sense of a word.

        Args:
            user_id: User ID
            language: Language code
            word: The word
            sense_id: Database ID of the sense to skip
        """
        with self.db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO skipped (user_id, language, word, sense_id)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id, language, sense_id) DO NOTHING
                """,
                (user_id, language, word, sense_id)
            )
        self.db.commit()

    def restore_skipped(self, user_id: str, skip_id: int) -> bool:
        """
        Remove entry from skipped table (restore to queue).

        Args:
            user_id: User ID (for security - only allow restoring own skips)
            skip_id: ID of the skipped entry

        Returns:
            True if restored, False if not found or not owned by user
        """
        with self.db.cursor() as cur:
            cur.execute(
                "DELETE FROM skipped WHERE id = %s AND user_id = %s",
                (skip_id, user_id)
            )
            rowcount = cur.rowcount
        self.db.commit()
        return rowcount > 0

    def is_word_skipped(self, user_id: str, language: str, word: str) -> bool:
        """
        Check if entire word is skipped.

        Args:
            user_id: User ID
            language: Language code
            word: Word to check

        Returns:
            True if word is skipped (sense_id IS NULL)
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT 1 FROM skipped
                WHERE user_id = %s AND language = %s AND word = %s AND sense_id IS NULL
                """,
                (user_id, language, word)
            )
            row = cur.fetchone()
        return row is not None

    def is_sense_skipped(
        self,
        user_id: str,
        language: str,
        sense_id: int,
    ) -> bool:
        """
        Check if specific sense is skipped.

        Args:
            user_id: User ID
            language: Language code
            sense_id: Sense ID to check

        Returns:
            True if this specific sense is skipped
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT 1 FROM skipped
                WHERE user_id = %s AND language = %s AND sense_id = %s
                """,
                (user_id, language, sense_id)
            )
            row = cur.fetchone()
        return row is not None

    def get_skipped_items(
        self,
        user_id: str,
        language: str,
        limit: int = 50,
    ) -> list[dict]:
        """
        Get list of skipped words/senses for management UI.

        Args:
            user_id: User ID
            language: Language code
            limit: Maximum items to return

        Returns:
            List of dicts with id, word, sense_id, translations, created_at
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT s.id, s.word, s.sense_id, ds.translations, s.created_at
                FROM skipped s
                LEFT JOIN dictionary_senses ds ON ds.id = s.sense_id
                WHERE s.user_id = %s AND s.language = %s
                ORDER BY s.created_at DESC
                LIMIT %s
                """,
                (user_id, language, limit)
            )
            rows = cur.fetchall()

        return [
            {
                "id": row["id"],
                "word": row["word"],
                "sense_id": row["sense_id"],
                "translations": row["translations"],
                "created_at": row["created_at"],
                "is_word_skip": row["sense_id"] is None,
            }
            for row in rows
        ]

    def get_skipped_summary(
        self,
        user_id: str,
        language: str,
    ) -> list[dict]:
        """
        Get aggregated skipped words with counts for management UI.

        Args:
            user_id: User ID
            language: Language code

        Returns:
            List of dicts with word, skipped_count, total_count, is_word_skip
        """
        # Get all skipped entries
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT word, sense_id
                FROM skipped
                WHERE user_id = %s AND language = %s
                """,
                (user_id, language)
            )
            skipped_rows = cur.fetchall()

        if not skipped_rows:
            return []

        # Group by word
        word_skips: dict[str, dict] = {}
        for row in skipped_rows:
            word = row["word"]
            sense_id = row["sense_id"]

            if word not in word_skips:
                word_skips[word] = {
                    "sense_ids": set(),
                    "is_word_skip": False,
                }

            if sense_id is None:
                word_skips[word]["is_word_skip"] = True
            else:
                word_skips[word]["sense_ids"].add(sense_id)

        # Get total sense counts from dictionary_senses
        result = []
        for word, data in word_skips.items():
            # Get total senses for this word from dictionary_senses
            with self.db.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT COUNT(*) as count FROM dictionary_senses WHERE language = %s AND word = %s",
                    (language, word)
                )
                count_row = cur.fetchone()

            total_count = count_row["count"] if count_row else 0

            if data["is_word_skip"]:
                skipped_count = total_count  # All senses skipped
            else:
                skipped_count = len(data["sense_ids"])

            result.append({
                "word": word,
                "skipped_count": skipped_count,
                "total_count": total_count,
                "is_word_skip": data["is_word_skip"],
            })

        # Sort by word
        result.sort(key=lambda x: x["word"])

        return result

    def get_priority_words(
        self,
        user_id: str,
        language: str,
    ) -> list[dict]:
        """
        Get priority words with available sense counts, FIFO order.

        Only returns words that still have available senses (not all skipped/carded).

        Args:
            user_id: User ID
            language: Language code

        Returns:
            List of dicts with word, sense_count, created_at
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT pw.word, COUNT(ds.id) as sense_count, pw.created_at
                FROM priority_words pw
                JOIN dictionary_senses ds
                    ON ds.language = pw.language AND ds.word = pw.word
                LEFT JOIN cards c
                    ON c.user_id = %(user_id)s AND c.sense_id = ds.id
                LEFT JOIN skipped s
                    ON s.user_id = %(user_id)s
                    AND s.language = ds.language
                    AND (s.sense_id = ds.id
                         OR (s.word = ds.word AND s.sense_id IS NULL))
                WHERE pw.user_id = %(user_id)s
                  AND pw.language = %(language)s
                  AND c.id IS NULL
                  AND s.id IS NULL
                GROUP BY pw.word, pw.created_at
                HAVING COUNT(ds.id) > 0
                ORDER BY pw.created_at ASC
                """,
                {"user_id": user_id, "language": language}
            )
            rows = cur.fetchall()

        return [
            {
                "word": row["word"],
                "sense_count": row["sense_count"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def add_priority_word(
        self,
        user_id: str,
        language: str,
        word: str,
    ) -> bool:
        """
        Add word to priority queue.

        Args:
            user_id: User ID
            language: Language code
            word: Word to add

        Returns:
            True if added, False if word not in dictionary
        """
        # Check if word exists in dictionary
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT 1 FROM dictionary_words WHERE language = %s AND word = %s",
                (language, word)
            )
            exists = cur.fetchone()

        if not exists:
            return False

        # Insert (ignore if already exists)
        with self.db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO priority_words (user_id, language, word)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (user_id, language, word)
            )
        self.db.commit()
        return True

    def remove_priority_word(
        self,
        user_id: str,
        language: str,
        word: str,
    ) -> bool:
        """
        Remove word from priority queue.

        Args:
            user_id: User ID
            language: Language code
            word: Word to remove

        Returns:
            True if removed, False if not found
        """
        with self.db.cursor() as cur:
            cur.execute(
                "DELETE FROM priority_words WHERE user_id = %s AND language = %s AND word = %s",
                (user_id, language, word)
            )
            rowcount = cur.rowcount
        self.db.commit()
        return rowcount > 0
