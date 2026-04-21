#!/usr/bin/env python3
"""Copy production database to local for QA testing.

Usage:
    python scripts/copy_prod_to_local.py [--tables all|enrichment]

Options:
    --tables enrichment  Copy only sense_definitions and sense_examples (default)
    --tables all         Copy all tables (full clone)
"""

import argparse
import os
import sys
from io import StringIO

import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv

load_dotenv()

# Set DATABASE_PUBLIC_URL (Railway external URL) and LOCAL_DATABASE_URL in .env
PROD_URL = os.environ["DATABASE_PUBLIC_URL"]
LOCAL_URL = os.environ.get("LOCAL_DATABASE_URL", "postgresql://localhost/spanish_cards")

ENRICHMENT_TABLES = ["sense_definitions", "sense_examples"]

# Dictionary + enrichment (most common use case for QA)
DICTIONARY_TABLES = [
    "dictionary_words",
    "dictionary_senses",
    "sense_definitions",
    "sense_examples",
]

ALL_TABLES = [
    "users",
    "dictionary_words",
    "dictionary_senses",
    "decks",
    "cards",
    "reviews",
    "skipped",
    "priority_words",
    "user_language_preferences",
    "rate_limits",
    "jobs",
    "sense_definitions",
    "sense_examples",
]


def copy_table(prod_conn, local_conn, table_name: str, disable_fk: bool = False) -> int:
    """Copy a table from prod to local using COPY protocol."""

    # Get column names
    with prod_conn.cursor() as cur:
        cur.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = %s ORDER BY ordinal_position
        """, (table_name,))
        columns = [row[0] for row in cur.fetchall()]

    if not columns:
        print(f"  {table_name}: table not found in prod")
        return 0

    # Export from prod to buffer
    buffer = StringIO()
    with prod_conn.cursor() as cur:
        cur.copy_expert(
            sql.SQL("COPY {} TO STDOUT WITH CSV HEADER").format(sql.Identifier(table_name)),
            buffer
        )

    row_count = buffer.getvalue().count('\n') - 1  # subtract header
    if row_count <= 0:
        print(f"  {table_name}: 0 rows (empty)")
        return 0

    # Clear local table and import
    with local_conn.cursor() as cur:
        if disable_fk:
            cur.execute("SET session_replication_role = 'replica';")

        cur.execute(sql.SQL("TRUNCATE {} CASCADE").format(sql.Identifier(table_name)))

        buffer.seek(0)
        cur.copy_expert(
            sql.SQL("COPY {} FROM STDIN WITH CSV HEADER").format(sql.Identifier(table_name)),
            buffer
        )

        if disable_fk:
            cur.execute("SET session_replication_role = 'origin';")

    local_conn.commit()

    print(f"  {table_name}: {row_count:,} rows copied")
    return row_count


def main():
    parser = argparse.ArgumentParser(description="Copy prod DB to local")
    parser.add_argument("--tables", choices=["all", "enrichment", "dictionary"], default="dictionary",
                        help="Which tables to copy (dictionary = dict + enrichment)")
    args = parser.parse_args()

    if args.tables == "all":
        tables = ALL_TABLES
    elif args.tables == "dictionary":
        tables = DICTIONARY_TABLES
    else:
        tables = ENRICHMENT_TABLES

    print("Connecting to prod...", flush=True)
    prod_conn = psycopg2.connect(PROD_URL)

    print("Connecting to local...", flush=True)
    try:
        local_conn = psycopg2.connect(LOCAL_URL)
    except psycopg2.OperationalError as e:
        print(f"ERROR: Cannot connect to local database: {e}")
        print("\nMake sure PostgreSQL is running locally:")
        print("  brew services start postgresql")
        sys.exit(1)

    print(f"\nCopying {len(tables)} tables from prod to local...\n", flush=True)

    total_rows = 0
    for table in tables:
        try:
            rows = copy_table(prod_conn, local_conn, table, disable_fk=True)
            total_rows += rows
        except Exception as e:
            print(f"  {table}: ERROR - {e}")
            local_conn.rollback()

    prod_conn.close()
    local_conn.close()

    print(f"\nDone! Copied {total_rows:,} total rows.", flush=True)


if __name__ == "__main__":
    main()
