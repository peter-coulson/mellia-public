"""Fetch sense data for a batch of IDs for QA."""

import os
import sys
import psycopg2
import json
from dotenv import load_dotenv

load_dotenv()

# Set DATABASE_PUBLIC_URL in .env (Railway external URL)
DATABASE_URL = os.environ["DATABASE_PUBLIC_URL"]


def fetch_batch(ids: list[int]) -> list[dict]:
    """Fetch sense data for a batch of IDs."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT sd.id, ds.language, ds.word, ds.primary_translation, ds.type,
                   sd.definition, sd.definition_source,
                   se.sentence, se.sentence_en
            FROM sense_definitions sd
            JOIN dictionary_senses ds ON sd.sense_id = ds.id
            LEFT JOIN sense_examples se ON se.sense_id = ds.id
            WHERE sd.id = ANY(%s)
            ORDER BY sd.id
        ''', (ids,))

        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row[0],
                'language': row[1],
                'word': row[2],
                'translation': row[3],
                'type': row[4],
                'definition': row[5],
                'source': row[6],
                'example': row[7],
                'example_en': row[8],
            })
        return results
    finally:
        conn.close()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python qa_fetch_batch.py <batch_file>')
        sys.exit(1)

    batch_file = sys.argv[1]
    with open(batch_file, 'r') as f:
        ids = [int(x) for x in f.read().strip().split(',')]

    data = fetch_batch(ids)
    print(json.dumps(data, indent=2, ensure_ascii=False))
