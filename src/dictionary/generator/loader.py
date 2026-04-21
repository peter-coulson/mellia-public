"""
Dictionary Loader

Downloads and processes wiktextract JSONL files, storing in normalized schema.

Usage:
    python -m src.dictionary.generator.loader --language es
"""

import gzip
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator

from src.dictionary.generator.schema import create_tables, clear_language
from src.dictionary.generator.ipa_selector import (
    select_peninsular,
    select_south_america,
    select_standard_german,
)
from src.dictionary.generator.sense_processor import process_entry, serialize_translations, ProcessedSense
from src.dictionary.sense_grouping import get_max_cards_for_rank


@dataclass
class LoaderStats:
    """Statistics from dictionary loading."""
    words_processed: int = 0
    senses_created: int = 0
    errors: int = 0


def load_language(
    db_path: str,
    language: str,
    source_path: str | None = None,
    progress_callback: Callable[[int, str], None] | None = None,
    batch_size: int = 1000,
) -> LoaderStats:
    """
    Load a language dictionary into the normalized schema.

    Args:
        db_path: Path to SQLite database
        language: Language code ('es' or 'de')
        source_path: Path to local JSONL/JSONL.gz file (optional, downloads if not provided)
        progress_callback: Optional callback(count, word) for progress
        batch_size: Entries to process before committing

    Returns:
        LoaderStats with processing statistics
    """
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")

    # Create tables if needed
    create_tables(conn)

    # Clear existing data for this language
    clear_language(conn, language)

    stats = LoaderStats()

    # Load frequency data for this language
    frequency_map = _load_frequency_map(language)

    # Stream entries from source
    if source_path:
        entries = _stream_local_file(source_path)
    else:
        # For now, require local file - async download can be added later
        raise ValueError("source_path is required (async download not yet implemented)")

    # Buffer to collect all entries for the same word (multiple POS)
    current_word: str | None = None
    current_entries: list[dict] = []
    batch_count = 0

    def flush_word(word: str, word_entries: list[dict]) -> None:
        """Process all entries for a word, apply cap across combined senses."""
        nonlocal stats, batch_count

        frequency_rank = frequency_map.get(word)

        # Collect IPA from all entries (take first non-None)
        ipa_peninsular = None
        ipa_south_america = None
        ipa_standard = None

        for entry in word_entries:
            sounds = entry.get("sounds", [])
            if language == "es":
                if not ipa_peninsular:
                    ipa_peninsular = select_peninsular(sounds)
                if not ipa_south_america:
                    ipa_south_america = select_south_america(sounds)
            elif language == "de":
                if not ipa_standard:
                    ipa_standard = select_standard_german(sounds)

        # Insert into dictionary_words
        conn.execute(
            """
            INSERT OR REPLACE INTO dictionary_words
            (language, word, frequency_rank, ipa_peninsular, ipa_south_america, ipa_standard)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (language, word, frequency_rank, ipa_peninsular, ipa_south_america, ipa_standard)
        )

        # Collect senses from all entries (all POS), without per-entry capping
        all_senses: list[ProcessedSense] = []
        seen_ids: set[str] = set()

        for entry in word_entries:
            # Process without cap (pass None) - we'll cap the combined result
            senses = process_entry(entry, word, frequency_rank=None)
            for sense in senses:
                # Deduplicate by sense_group_id
                if sense.sense_group_id not in seen_ids:
                    all_senses.append(sense)
                    seen_ids.add(sense.sense_group_id)

        # Apply cap to combined senses
        max_cards = get_max_cards_for_rank(frequency_rank)
        if max_cards and len(all_senses) > max_cards:
            # Prioritize English-sourced senses
            all_senses.sort(key=lambda s: (-s.has_english_source, -len(s.translations)))
            all_senses = all_senses[:max_cards]

        # Insert senses (use ON CONFLICT UPDATE to preserve id)
        for sense in all_senses:
            conn.execute(
                """
                INSERT INTO dictionary_senses
                (language, word, sense_group_id, primary_translation, translations,
                 example, example_english, type, gender, has_english_source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (language, word, sense_group_id) DO UPDATE SET
                    primary_translation = excluded.primary_translation,
                    translations = excluded.translations,
                    example = excluded.example,
                    example_english = excluded.example_english,
                    type = excluded.type,
                    gender = excluded.gender,
                    has_english_source = excluded.has_english_source
                """,
                (
                    language,
                    word,
                    sense.sense_group_id,
                    sense.primary_translation,
                    serialize_translations(sense.translations),
                    sense.example,
                    sense.example_english,
                    sense.type,
                    sense.gender,
                    1 if sense.has_english_source else 0,
                )
            )
            stats.senses_created += 1

        stats.words_processed += 1
        batch_count += 1

        # Commit in batches
        if batch_count >= batch_size:
            conn.commit()
            batch_count = 0
            if progress_callback:
                progress_callback(stats.words_processed, word)

    for entry in entries:
        try:
            word = entry.get("word")
            if not word:
                stats.errors += 1
                continue

            # If new word, flush previous word's entries
            if word != current_word:
                if current_word is not None and current_entries:
                    flush_word(current_word, current_entries)
                current_word = word
                current_entries = []

            current_entries.append(entry)

        except Exception:
            stats.errors += 1
            continue

    # Flush final word
    if current_word is not None and current_entries:
        flush_word(current_word, current_entries)

    # Final commit
    conn.commit()
    conn.close()

    if progress_callback:
        progress_callback(stats.words_processed, "complete")

    return stats


def _stream_local_file(path: str) -> Iterator[dict]:
    """Stream entries from a local JSONL or JSONL.gz file."""
    file_path = Path(path)

    if path.endswith('.gz'):
        with gzip.open(file_path, 'rt', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError:
                        continue
    else:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError:
                        continue


def _load_frequency_map(language: str) -> dict[str, int]:
    """Load frequency rankings as a word -> rank map."""
    try:
        from src.dictionary.frequency import get_frequency_service
        service = get_frequency_service()
        freq_data = service.load_language(language)
        # Build reverse map: word -> rank (1-indexed)
        return {word: idx + 1 for idx, word in enumerate(freq_data.words)}
    except Exception:
        return {}


if __name__ == "__main__":
    import argparse
    import sys

    def parse_args() -> argparse.Namespace:
        parser = argparse.ArgumentParser(
            description="Load dictionary into normalized schema"
        )
        parser.add_argument(
            "--language", "-l",
            required=True,
            choices=["es", "de"],
            help="Language code"
        )
        parser.add_argument(
            "--source", "-s",
            help="Path to JSONL or JSONL.gz source file"
        )
        parser.add_argument(
            "--db", "-d",
            default="flashcards.db",
            help="Database path (default: flashcards.db)"
        )
        parser.add_argument(
            "--batch-size", "-b",
            type=int,
            default=1000,
            help="Batch size for commits (default: 1000)"
        )
        return parser.parse_args()

    def progress(count: int, word: str) -> None:
        if word == "complete":
            print(f"\rProcessed {count} words - complete!", file=sys.stderr)
        else:
            print(f"\rProcessed {count} words (current: {word[:20]})...",
                  end="", file=sys.stderr, flush=True)

    def main() -> None:
        args = parse_args()

        # Find source file
        source = args.source
        if not source:
            # Try common local file names
            candidates = [
                f"en-wikt-{'spanish' if args.language == 'es' else 'german'}.jsonl.gz",
                f"en-wikt-{args.language}.jsonl.gz",
            ]
            for candidate in candidates:
                if Path(candidate).exists():
                    source = candidate
                    break

        if not source:
            print("Error: No source file specified and no default found", file=sys.stderr)
            print("Use --source to specify a JSONL or JSONL.gz file", file=sys.stderr)
            sys.exit(1)

        print(f"Loading {args.language} dictionary from {source}...", file=sys.stderr)

        stats = load_language(
            db_path=args.db,
            language=args.language,
            source_path=source,
            progress_callback=progress,
            batch_size=args.batch_size,
        )

        print("\n", file=sys.stderr)
        print("Dictionary loading complete:", file=sys.stderr)
        print(f"  Words processed: {stats.words_processed}", file=sys.stderr)
        print(f"  Senses created: {stats.senses_created}", file=sys.stderr)
        print(f"  Errors: {stats.errors}", file=sys.stderr)

    main()
