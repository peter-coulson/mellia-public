#!/usr/bin/env python3
"""Bulk enrich senses with definitions and examples.

Usage:
    python scripts/bulk_enrich.py --limit 200 --languages es,de,fr,it,pt --workers 10

This script connects to the production database and runs enrichment
for the top N senses per language (by word frequency).
"""

import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool
from dotenv import load_dotenv

load_dotenv()

# Database connection (use DATABASE_PUBLIC_URL for external/Railway access)
# Required: set DATABASE_PUBLIC_URL in .env before running
PROD_DB_URL = os.environ["DATABASE_PUBLIC_URL"]

# Thread-safe print
print_lock = Lock()


def get_unenriched_senses(conn, language: str, limit: int) -> list[dict]:
    """Get top N unenriched senses for a language, ordered by word frequency."""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT
                ds.id,
                ds.language,
                ds.word,
                ds.translations,
                ds.type
            FROM dictionary_senses ds
            JOIN dictionary_words dw ON ds.language = dw.language AND ds.word = dw.word
            LEFT JOIN sense_definitions sd ON ds.id = sd.sense_id
            WHERE ds.language = %s
              AND sd.id IS NULL
              AND dw.frequency_rank IS NOT NULL
            ORDER BY dw.frequency_rank ASC
            LIMIT %s
        """, (language, limit))
        return cur.fetchall()


def enrich_sense_direct(pool, sense: dict, idx: int, total: int) -> tuple[bool, str]:
    """Run enrichment for a single sense and persist to DB.

    Returns (success, message).
    """
    import json
    from src.enrichment.generator import generate_enrichment, GeneratorError
    from src.config.translation_filters import filter_translations

    sense_id = sense["id"]
    language = sense["language"]
    word = sense["word"]
    translations = json.loads(sense["translations"]) if sense["translations"] else []
    filtered_translations = filter_translations(translations, language, source_word=word)
    sense_type = sense["type"] or "unknown"

    conn = pool.getconn()
    try:
        result = generate_enrichment(
            language=language,
            word=word,
            translations=filtered_translations,
            sense_type=sense_type,
        )

        # Persist definition
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO sense_definitions (sense_id, definition, definition_source)
                VALUES (%s, %s, 'llm_generated')
                ON CONFLICT (sense_id) DO UPDATE SET
                    definition = EXCLUDED.definition,
                    definition_source = EXCLUDED.definition_source
            """, (sense_id, result.definition))

            # Persist example
            cur.execute("""
                INSERT INTO sense_examples (sense_id, sentence, sentence_en, example_source)
                VALUES (%s, %s, %s, 'llm_generated')
                ON CONFLICT (sense_id) DO UPDATE SET
                    sentence = EXCLUDED.sentence,
                    sentence_en = EXCLUDED.sentence_en,
                    example_source = EXCLUDED.example_source
            """, (sense_id, result.sentence, result.sentence_en))

        conn.commit()
        with print_lock:
            print(f"  [{idx}/{total}] ✓ {word}", flush=True)
        return True, word

    except GeneratorError as e:
        with print_lock:
            print(f"  [{idx}/{total}] ✗ {word}: {e}", flush=True)
        return False, word
    except Exception as e:
        conn.rollback()
        with print_lock:
            print(f"  [{idx}/{total}] ✗ {word}: {e}", flush=True)
        return False, word
    finally:
        pool.putconn(conn)


def main():
    parser = argparse.ArgumentParser(description="Bulk enrich senses")
    parser.add_argument("--limit", type=int, default=200, help="Senses per language")
    parser.add_argument("--languages", type=str, default="es,de,fr,it,pt",
                        help="Comma-separated language codes")
    parser.add_argument("--workers", type=int, default=10, help="Parallel workers")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done")
    args = parser.parse_args()

    languages = [l.strip() for l in args.languages.split(",")]

    print(f"Connecting to prod database (pool size: {args.workers + 1})...", flush=True)
    pool = ThreadedConnectionPool(1, args.workers + 1, PROD_DB_URL)
    conn = pool.getconn()  # For queries

    total_success = 0
    total_failed = 0
    start_time = time.time()

    for lang in languages:
        print(f"\n{'='*60}", flush=True)
        print(f"Processing {lang.upper()} (limit: {args.limit}, workers: {args.workers})", flush=True)
        print("="*60, flush=True)

        senses = get_unenriched_senses(conn, lang, args.limit)
        print(f"Found {len(senses)} unenriched senses", flush=True)

        if args.dry_run:
            for s in senses[:5]:
                print(f"  Would enrich: {s['word']} ({s['type']})")
            if len(senses) > 5:
                print(f"  ... and {len(senses) - 5} more")
            continue

        if not senses:
            continue

        lang_success = 0
        lang_failed = 0

        # Parallel execution
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(enrich_sense_direct, pool, sense, i, len(senses)): sense
                for i, sense in enumerate(senses, 1)
            }

            for future in as_completed(futures):
                success, _ = future.result()
                if success:
                    lang_success += 1
                else:
                    lang_failed += 1

        elapsed_lang = time.time() - start_time
        rate = len(senses) / elapsed_lang if elapsed_lang > 0 else 0
        print(f"\n{lang.upper()} complete: {lang_success} success, {lang_failed} failed ({rate:.1f} senses/s)", flush=True)
        total_success += lang_success
        total_failed += lang_failed

    pool.putconn(conn)
    pool.closeall()

    elapsed = time.time() - start_time
    print(f"\n{'='*60}", flush=True)
    print(f"DONE: {total_success} success, {total_failed} failed in {elapsed:.1f}s", flush=True)
    print("="*60, flush=True)


if __name__ == "__main__":
    main()
