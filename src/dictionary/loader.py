"""
Dictionary Loader

Downloads and processes wiktextract dictionary files from R2.
Streams JSONL entries, groups senses, and stores in normalized schema:
- dictionary_words: word-level data with IPA
- dictionary_senses: sense-level data with translations

Usage:
    python -m src.dictionary.loader --language es
"""

import json
from dataclasses import dataclass
from typing import AsyncIterator, Callable

import httpx
from psycopg2.extras import RealDictCursor

from src.config.languages import get_language
from src.dictionary.sense_grouping import group_senses, sense_group_id, SenseGroup
from src.dictionary.frequency import get_frequency_service
from src.dictionary.generator.ipa_selector import (
    select_peninsular,
    select_south_america,
    select_standard_german,
)


@dataclass
class LoaderStats:
    """Statistics from dictionary loading."""
    entries_processed: int = 0
    entries_with_senses: int = 0
    total_sense_groups: int = 0
    errors: int = 0


class DictionaryLoader:
    """
    Loads dictionary entries from wiktextract JSONL files.

    Downloads from R2, processes each entry through sense grouping,
    and stores in the dictionary_words table.
    """

    def __init__(self, db, language: str):
        """
        Initialize dictionary loader.

        Args:
            db: PostgreSQL database connection (psycopg2)
            language: Language code (e.g., 'es', 'de')
        """
        self.db = db
        self.language = language
        self.language_config = get_language(language)
        self.stats = LoaderStats()

        # Load frequency data for ranking words
        try:
            freq_service = get_frequency_service()
            freq_data = freq_service.load_language(language)
            self.frequency_map = freq_data.rank_map
        except Exception:
            self.frequency_map = {}

    async def stream_from_file(self, file_path: str) -> AsyncIterator[dict]:
        """
        Stream dictionary entries from a local JSONL file.

        Yields:
            Parsed JSON entries from the JSONL file.
        """
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    yield entry
                except json.JSONDecodeError:
                    self.stats.errors += 1
                    continue

    async def download_dictionary(self, file_path: str | None = None) -> AsyncIterator[dict]:
        """
        Stream dictionary entries from R2 or local file.

        Args:
            file_path: Optional local file path. If provided, reads from file instead of URL.

        Yields:
            Parsed JSON entries from the JSONL file.

        Raises:
            httpx.HTTPError: If download fails
        """
        # If local file provided, stream from it
        if file_path:
            async for entry in self.stream_from_file(file_path):
                yield entry
            return

        url = self.language_config["dictionary_url"]

        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, read=None)) as client:
            async with client.stream("GET", url) as response:
                response.raise_for_status()

                buffer = ""
                async for chunk in response.aiter_text():
                    buffer += chunk

                    # Process complete lines
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()

                        if not line:
                            continue

                        try:
                            entry = json.loads(line)
                            yield entry
                        except json.JSONDecodeError as e:
                            self.stats.errors += 1
                            # Log but continue - don't fail on single bad line
                            continue

                # Handle any remaining content
                if buffer.strip():
                    try:
                        entry = json.loads(buffer.strip())
                        yield entry
                    except json.JSONDecodeError:
                        self.stats.errors += 1

    def load_entry(self, entry: dict) -> None:
        """
        Process and store a single dictionary entry.

        Inserts into normalized schema:
        - dictionary_words: word-level data with IPA
        - dictionary_senses: each sense group as a row

        Args:
            entry: Wiktextract JSON entry
        """
        word = entry.get("word")
        if not word:
            self.stats.errors += 1
            return

        # Skip alphabet character entries (e.g., "a" as "first letter of alphabet")
        # These have pos="character" and don't represent learnable vocabulary
        if entry.get("pos") == "character":
            return

        # Extract IPA pronunciations
        sounds = entry.get("sounds", [])
        ipa_peninsular = None
        ipa_south_america = None
        ipa_standard = None

        if self.language == "es":
            ipa_peninsular = select_peninsular(sounds)
            ipa_south_america = select_south_america(sounds)
        elif self.language == "de":
            ipa_standard = select_standard_german(sounds)

        # Get frequency rank for this word
        frequency_rank = self.frequency_map.get(word)

        # Insert/update word-level data
        with self.db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO dictionary_words
                (language, word, frequency_rank, ipa_peninsular, ipa_south_america, ipa_standard)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (language, word) DO UPDATE SET
                    frequency_rank = COALESCE(EXCLUDED.frequency_rank, dictionary_words.frequency_rank),
                    ipa_peninsular = COALESCE(EXCLUDED.ipa_peninsular, dictionary_words.ipa_peninsular),
                    ipa_south_america = COALESCE(EXCLUDED.ipa_south_america, dictionary_words.ipa_south_america),
                    ipa_standard = COALESCE(EXCLUDED.ipa_standard, dictionary_words.ipa_standard)
                """,
                (self.language, word, frequency_rank, ipa_peninsular, ipa_south_america, ipa_standard)
            )

        # Group senses into learnable card meanings (with frequency-based capping)
        sense_groups = group_senses(entry, frequency_rank=frequency_rank, language=self.language)

        # Check how many senses already exist for this word (from other entries like different POS)
        # and limit to remaining cap to enforce word-level capping
        if frequency_rank is not None:
            from src.dictionary.sense_grouping import get_max_cards_for_rank
            max_cards = get_max_cards_for_rank(frequency_rank)
            if max_cards:
                with self.db.cursor() as cur:
                    cur.execute(
                        "SELECT COUNT(*) FROM dictionary_senses WHERE language = %s AND word = %s",
                        (self.language, word)
                    )
                    existing_count = cur.fetchone()[0]
                remaining = max(0, max_cards - existing_count)
                sense_groups = sense_groups[:remaining]

        # Insert each sense group into dictionary_senses
        for sg in sense_groups:
            sg_id = sense_group_id(word, sg.translations)
            primary_translation = sg.translations[0] if sg.translations else None
            translations_json = json.dumps(sg.translations, ensure_ascii=False)

            with self.db.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO dictionary_senses
                    (language, word, sense_group_id, primary_translation, translations,
                     example, example_english, type, gender, has_english_source)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (language, word, sense_group_id) DO UPDATE SET
                        primary_translation = EXCLUDED.primary_translation,
                        translations = EXCLUDED.translations,
                        example = COALESCE(EXCLUDED.example, dictionary_senses.example),
                        example_english = COALESCE(EXCLUDED.example_english, dictionary_senses.example_english),
                        type = EXCLUDED.type,
                        gender = EXCLUDED.gender,
                        has_english_source = EXCLUDED.has_english_source
                    """,
                    (
                        self.language,
                        word,
                        sg_id,
                        primary_translation,
                        translations_json,
                        sg.example,
                        sg.example_english,
                        sg.type,
                        sg.gender,
                        sg.has_english_source,  # PostgreSQL BOOLEAN
                    )
                )

        # Update stats
        self.stats.entries_processed += 1
        if sense_groups:
            self.stats.entries_with_senses += 1
            self.stats.total_sense_groups += len(sense_groups)

    def clear_dictionary(self) -> None:
        """
        Clear all dictionary data for this language.

        Removes all words and senses to ensure a clean reload.
        Must be called before load_all() to avoid stale data.
        """
        with self.db.cursor() as cur:
            cur.execute(
                "DELETE FROM sense_examples WHERE sense_id IN "
                "(SELECT id FROM dictionary_senses WHERE language = %s)",
                (self.language,)
            )
            cur.execute(
                "DELETE FROM dictionary_senses WHERE language = %s",
                (self.language,)
            )
            cur.execute(
                "DELETE FROM dictionary_words WHERE language = %s",
                (self.language,)
            )
        self.db.commit()

    async def load_all(
        self,
        progress_callback: Callable[[int, str], None] | None = None,
        batch_size: int = 1000,
        file_path: str | None = None,
    ) -> int:
        """
        Download and load all dictionary entries.

        Clears existing dictionary data before loading to ensure no stale
        senses remain (important for frequency-based capping).

        Args:
            progress_callback: Optional callback(count, word) for progress updates
            batch_size: Number of entries to process before committing
            file_path: Optional local file path to load from instead of URL

        Returns:
            Total number of entries loaded
        """
        # Clear existing dictionary data to avoid stale senses
        self.clear_dictionary()

        self.stats = LoaderStats()
        count = 0

        async for entry in self.download_dictionary(file_path=file_path):
            self.load_entry(entry)
            count += 1

            # Commit in batches for performance
            if count % batch_size == 0:
                self.db.commit()
                if progress_callback:
                    word = entry.get("word", "")
                    progress_callback(count, word)

        # Final commit
        self.db.commit()

        if progress_callback:
            progress_callback(count, "complete")

        return count


async def load_dictionary(
    db,
    language: str,
    progress_callback: Callable[[int, str], None] | None = None,
) -> LoaderStats:
    """
    Convenience function to load a dictionary.

    Args:
        db: PostgreSQL database connection (psycopg2)
        language: Language code (e.g., 'es', 'de')
        progress_callback: Optional callback for progress updates

    Returns:
        LoaderStats with processing statistics
    """
    loader = DictionaryLoader(db, language)
    await loader.load_all(progress_callback=progress_callback)
    return loader.stats


if __name__ == "__main__":
    import argparse
    import asyncio
    import sys

    from src.data.db import get_connection, ensure_db_exists

    def parse_args() -> argparse.Namespace:
        parser = argparse.ArgumentParser(
            description="Load dictionary from wiktextract JSONL file"
        )
        parser.add_argument(
            "--language", "-l",
            required=True,
            help="Language code (e.g., 'es' for Spanish, 'de' for German)"
        )
        parser.add_argument(
            "--batch-size", "-b",
            type=int,
            default=1000,
            help="Commit batch size (default: 1000)"
        )
        parser.add_argument(
            "--file", "-f",
            help="Local JSONL file path (if not provided, downloads from configured URL)"
        )
        return parser.parse_args()

    def progress(count: int, word: str) -> None:
        """Print progress to stderr."""
        if word == "complete":
            print(f"\rLoaded {count} entries - complete!", file=sys.stderr)
        else:
            print(f"\rProcessed {count} entries (current: {word[:20]})...",
                  end="", file=sys.stderr, flush=True)

    async def main() -> None:
        args = parse_args()

        # Ensure database exists
        created = ensure_db_exists()
        if created:
            print(f"Created new database", file=sys.stderr)

        # Get database connection
        db = get_connection()

        try:
            source = args.file if args.file else "URL"
            print(f"Loading {args.language} dictionary from {source}...", file=sys.stderr)

            loader = DictionaryLoader(db, args.language)
            await loader.load_all(
                progress_callback=progress,
                batch_size=args.batch_size,
                file_path=args.file,
            )

            # Print final stats
            print(f"\n", file=sys.stderr)
            print(f"Dictionary loading complete:", file=sys.stderr)
            print(f"  Entries processed: {loader.stats.entries_processed}", file=sys.stderr)
            print(f"  Entries with senses: {loader.stats.entries_with_senses}", file=sys.stderr)
            print(f"  Total sense groups: {loader.stats.total_sense_groups}", file=sys.stderr)
            print(f"  Errors: {loader.stats.errors}", file=sys.stderr)

        finally:
            db.close()

    asyncio.run(main())
