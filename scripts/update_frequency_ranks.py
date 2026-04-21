#!/usr/bin/env python3
"""Update frequency_rank in dictionary_words from local frequency files.

Usage:
    python scripts/update_frequency_ranks.py --languages fr,it,pt

Uses efficient bulk UPDATE with VALUES clause.
"""

import argparse
import json
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Set DATABASE_PUBLIC_URL in .env (Railway external URL)
PROD_DB_URL = os.environ["DATABASE_PUBLIC_URL"]

FREQUENCY_DIR = Path(__file__).parent.parent / "frequency"


def load_frequency_file(language: str) -> list[tuple[str, int]]:
    """Load frequency file and return list of (word, rank) tuples."""
    file_path = FREQUENCY_DIR / f"{language}.json"
    if not file_path.exists():
        raise FileNotFoundError(f"Frequency file not found: {file_path}")

    with open(file_path, encoding="utf-8") as f:
        words = json.load(f)

    return [(word, rank) for rank, word in enumerate(words, start=1)]


def update_frequency_ranks_bulk(conn, language: str, word_ranks: list[tuple[str, int]]) -> int:
    """Update frequency_rank using efficient bulk UPDATE."""
    with conn.cursor() as cur:
        # Use a temp table for efficient bulk update
        cur.execute("""
            CREATE TEMP TABLE IF NOT EXISTS freq_update (
                word TEXT,
                rank INTEGER
            )
        """)
        cur.execute("TRUNCATE freq_update")

        # Bulk insert into temp table using execute_values
        from psycopg2.extras import execute_values
        execute_values(
            cur,
            "INSERT INTO freq_update (word, rank) VALUES %s",
            word_ranks,
            page_size=1000
        )

        # Single UPDATE with JOIN
        cur.execute("""
            UPDATE dictionary_words dw
            SET frequency_rank = fu.rank
            FROM freq_update fu
            WHERE dw.language = %s AND dw.word = fu.word
        """, (language,))

        updated = cur.rowcount
        conn.commit()
        return updated


def main():
    parser = argparse.ArgumentParser(description="Update frequency ranks in prod")
    parser.add_argument("--languages", type=str, default="fr,it,pt",
                        help="Comma-separated language codes")
    args = parser.parse_args()

    languages = [l.strip() for l in args.languages.split(",")]

    print(f"Connecting to prod database...")
    conn = psycopg2.connect(PROD_DB_URL)

    for lang in languages:
        print(f"\nProcessing {lang.upper()}...")

        try:
            word_ranks = load_frequency_file(lang)
            print(f"  Loaded {len(word_ranks)} words from frequency/{lang}.json")
        except FileNotFoundError as e:
            print(f"  ERROR: {e}")
            continue

        updated = update_frequency_ranks_bulk(conn, lang, word_ranks)
        print(f"  Updated {updated} words with frequency_rank")

    conn.close()
    print("\nDone!")


if __name__ == "__main__":
    main()
