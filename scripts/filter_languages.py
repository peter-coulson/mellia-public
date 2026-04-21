#!/usr/bin/env python3
"""
Filter wiktextract dump by language.

Extracts entries for specific languages from the raw dump.
Streams through gzipped file to avoid memory issues.

Usage:
    python -m scripts.filter_languages --languages fr,it,pt
"""

import argparse
import gzip
import json
from pathlib import Path

RAW_DUMP = Path("/tmp/wiktextract/raw-wiktextract-data.jsonl.gz")
OUTPUT_DIR = Path("/tmp/wiktextract/filtered")

# Language codes to Wiktionary language names
LANGUAGE_MAP = {
    "fr": "French",
    "it": "Italian",
    "pt": "Portuguese",
    "nl": "Dutch",
    "es": "Spanish",
    "de": "German",
}


def filter_languages(languages: list[str]) -> dict[str, int]:
    """Filter dump for specified languages, return entry counts."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Open output files
    output_files = {}
    for lang in languages:
        output_path = OUTPUT_DIR / f"{LANGUAGE_MAP.get(lang, lang)}.jsonl"
        output_files[lang] = open(output_path, "w")

    counts = {lang: 0 for lang in languages}
    total_processed = 0

    print(f"Filtering for languages: {languages}")
    print(f"Reading from: {RAW_DUMP}")

    with gzip.open(RAW_DUMP, "rt", encoding="utf-8") as f:
        for line in f:
            total_processed += 1

            if total_processed % 100000 == 0:
                print(f"  Processed {total_processed:,} entries... {dict(counts)}")

            try:
                entry = json.loads(line)
                lang_code = entry.get("lang_code", "")

                if lang_code in languages:
                    output_files[lang_code].write(line)
                    counts[lang_code] += 1

            except json.JSONDecodeError:
                continue

    # Close output files
    for f in output_files.values():
        f.close()

    print(f"\nCompleted! Processed {total_processed:,} total entries")
    for lang, count in counts.items():
        output_path = OUTPUT_DIR / f"{LANGUAGE_MAP.get(lang, lang)}.jsonl"
        print(f"  {lang}: {count:,} entries -> {output_path}")

    return counts


def main():
    parser = argparse.ArgumentParser(description="Filter wiktextract dump by language")
    parser.add_argument(
        "--languages", "-l",
        default="fr,it,pt",
        help="Comma-separated language codes (default: fr,it,pt)"
    )
    args = parser.parse_args()

    if not RAW_DUMP.exists():
        print(f"Raw dump not found: {RAW_DUMP}")
        print("Download it first:")
        print("  curl -L -o /tmp/wiktextract/raw-wiktextract-data.jsonl.gz \\")
        print("    https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz")
        return

    languages = [l.strip() for l in args.languages.split(",")]
    filter_languages(languages)


if __name__ == "__main__":
    main()
