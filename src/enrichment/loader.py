"""
Enrichment Definition Loader

Parses Wiktionary extracts and populates source_definitions table.
Filters to only include words that exist in dictionary_words table.

Usage:
    python -m src.enrichment.loader --language es --source rae --file sources/wiktionary/es-extract.jsonl
"""

import argparse
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)


class LoaderError(Exception):
    """Error during definition loading."""

    pass


@dataclass
class LoaderStats:
    """Statistics from definition loading."""

    loaded: int = 0
    skipped: int = 0
    errors: int = 0


def load_definitions(
    db,
    language: str,
    source: str,
    file_path: Path,
    progress_callback: Callable[[int, str], None] | None = None,
    batch_size: int = 1000,
) -> LoaderStats:
    """
    Load definitions from JSONL file into source_definitions table.

    Only loads definitions for words that exist in dictionary_words table.

    Args:
        db: PostgreSQL database connection (psycopg2)
        language: Language code (e.g., 'es', 'de')
        source: Source identifier (e.g., 'rae', 'duden', 'wiktionary_es')
        file_path: Path to JSONL source file
        progress_callback: Optional callback(count, word) for progress updates
        batch_size: Number of entries to process before committing

    Returns:
        LoaderStats with accurate counts

    Raises:
        LoaderError: If file not found or other critical error
        FileNotFoundError: If source file doesn't exist
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    stats = LoaderStats()

    # Get set of dictionary words for this language (for filtering)
    with db.cursor() as cur:
        cur.execute(
            "SELECT word FROM dictionary_words WHERE language = %s", (language,)
        )
        dictionary_words = {row[0] for row in cur.fetchall()}

    count = 0

    with open(file_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            # Parse JSON
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as e:
                stats.errors += 1
                logger.warning(f"Invalid JSON on line {line_num}: {e}")
                continue

            # Extract word
            word = entry.get("word")
            if not word:
                stats.errors += 1
                logger.warning(f"Missing 'word' field on line {line_num}")
                continue

            # Filter: only load entries matching target language
            # Wiktionary extracts contain multiple languages (es, an, ast, ca, etc.)
            entry_lang = entry.get("lang_code")
            if entry_lang and entry_lang != language:
                stats.skipped += 1
                continue

            # Filter: only load words in dictionary
            if word not in dictionary_words:
                stats.skipped += 1
                continue

            # Extract definitions - support multiple formats
            # Format 1: Simple array at top level: {"word": "x", "definitions": ["def1", "def2"]}
            # Format 2: Wiktionary senses: {"word": "x", "senses": [{"glosses": ["def1"]}, ...]}
            definitions = entry.get("definitions", [])
            if not definitions:
                # Try Wiktionary format
                senses = entry.get("senses", [])
                for sense in senses:
                    glosses = sense.get("glosses", [])
                    definitions.extend(glosses)
            if not definitions:
                stats.skipped += 1
                continue

            # Insert or replace (handles duplicates gracefully)
            try:
                with db.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO source_definitions
                        (language, word, source, definitions)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (language, word, source) DO UPDATE SET
                            definitions = EXCLUDED.definitions
                        """,
                        (language, word, source, json.dumps(definitions, ensure_ascii=False)),
                    )
                stats.loaded += 1
            except Exception:
                # Duplicate or other error - ignore
                pass

            count += 1

            # Commit in batches for performance
            if count % batch_size == 0:
                db.commit()
                if progress_callback:
                    progress_callback(count, word)

    # Final commit
    db.commit()

    if progress_callback:
        progress_callback(count, "complete")

    # Log skipped count
    if stats.skipped > 0:
        logger.info(f"Skipped {stats.skipped} words not in dictionary")

    return stats


def get_definition_candidates(
    db,
    language: str,
    word: str,
) -> list[dict]:
    """
    Query source_definitions for all definitions matching (language, word).

    Flattens definitions array into individual candidates.

    Args:
        db: PostgreSQL database connection (psycopg2)
        language: Language code
        word: Word to look up (case-sensitive)

    Returns:
        List of dicts with 'source' and 'definition' keys
    """
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT source, definitions
            FROM source_definitions
            WHERE language = %s AND word = %s
            """,
            (language, word),
        )
        rows = cur.fetchall()

    candidates = []
    for row in rows:
        source = row["source"]
        definitions_json = row["definitions"]

        try:
            definitions = json.loads(definitions_json)
        except (json.JSONDecodeError, TypeError):
            definitions = []

        # Flatten: each definition becomes a separate candidate
        for definition in definitions:
            candidates.append({"source": source, "definition": definition})

    return candidates


def parse_cli_args(args: list[str] | None = None) -> argparse.Namespace:
    """
    Parse command-line arguments.

    Args:
        args: List of arguments (for testing), or None to use sys.argv

    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description="Load definitions from JSONL file into source_definitions table"
    )
    parser.add_argument(
        "--language",
        "-l",
        required=True,
        help="Language code (e.g., 'es' for Spanish, 'de' for German)",
    )
    parser.add_argument(
        "--source",
        "-s",
        required=True,
        help="Source identifier (e.g., 'rae', 'duden', 'wiktionary_es')",
    )
    parser.add_argument(
        "--file",
        "-f",
        required=True,
        help="Path to JSONL source file",
    )
    parser.add_argument(
        "--batch-size",
        "-b",
        type=int,
        default=1000,
        help="Batch size for commits (default: 1000)",
    )
    return parser.parse_args(args)


def progress(count: int, word: str) -> None:
    """Print progress to stderr."""
    import sys

    if word == "complete":
        print(f"\rLoaded {count} entries - complete!", file=sys.stderr)
    else:
        print(
            f"\rProcessed {count} entries (current: {word[:20]})...",
            end="",
            file=sys.stderr,
            flush=True,
        )


def main() -> None:
    """CLI entry point."""
    import sys

    from src.data.db import ensure_db_exists, get_connection

    args = parse_cli_args()

    # Ensure database exists
    created = ensure_db_exists()
    if created:
        print("Created new database", file=sys.stderr)
    db = get_connection()

    try:
        print(
            f"Loading {args.language} definitions from {args.source}...",
            file=sys.stderr,
        )

        stats = load_definitions(
            db=db,
            language=args.language,
            source=args.source,
            file_path=Path(args.file),
            progress_callback=progress,
            batch_size=args.batch_size,
        )

        # Print final stats
        print("\n", file=sys.stderr)
        print("Definition loading complete:", file=sys.stderr)
        print(f"  Loaded: {stats.loaded}", file=sys.stderr)
        print(f"  Skipped (not in dictionary): {stats.skipped}", file=sys.stderr)
        print(f"  Errors: {stats.errors}", file=sys.stderr)

    finally:
        db.close()


if __name__ == "__main__":
    main()
