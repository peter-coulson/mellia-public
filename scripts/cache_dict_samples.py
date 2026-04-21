#!/usr/bin/env python3
"""
Cache raw Wiktionary entries for fast parsing tests.

Saves a sample of entries to /tmp/dict_samples/ for instant testing
without needing to stream from R2 each time.
"""

import asyncio
import json
import os
import random
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

SAMPLE_DIR = Path("/tmp/dict_samples")
SAMPLE_SIZE = 2000  # Entries per language

# Set R2_DICTIONARIES_URL in .env (public R2 bucket hosting the wiktextract JSONL files)
DICTIONARIES_BASE_URL = os.environ["R2_DICTIONARIES_URL"].rstrip("/")

LANGUAGE_URLS = {
    "es": f"{DICTIONARIES_BASE_URL}/Spanish.jsonl",
    "de": f"{DICTIONARIES_BASE_URL}/Deutsch.jsonl",
}


async def cache_language(language: str, url: str) -> None:
    """Download and cache a sample of entries for a language."""
    print(f"Caching {language}...")

    entries = []
    high_freq_entries = []  # Prioritize common words

    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, read=None)) as client:
        async with client.stream("GET", url) as response:
            response.raise_for_status()

            buffer = ""
            count = 0
            async for chunk in response.aiter_text():
                buffer += chunk

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        entry = json.loads(line)
                        word = entry.get("word", "")

                        # Prioritize short, common-looking words
                        if len(word) <= 10 and word.isalpha():
                            high_freq_entries.append(entry)
                        else:
                            entries.append(entry)

                        count += 1
                        if count % 10000 == 0:
                            print(f"  Processed {count} entries...")

                        # Stop after collecting enough
                        if len(high_freq_entries) >= SAMPLE_SIZE * 2:
                            break
                    except json.JSONDecodeError:
                        continue

                if len(high_freq_entries) >= SAMPLE_SIZE * 2:
                    break

    # Select sample, preferring high-frequency entries
    sample = high_freq_entries[:SAMPLE_SIZE]
    if len(sample) < SAMPLE_SIZE:
        remaining = SAMPLE_SIZE - len(sample)
        sample.extend(random.sample(entries, min(remaining, len(entries))))

    # Save to file
    output_path = SAMPLE_DIR / f"{language}_sample.jsonl"
    with open(output_path, "w") as f:
        for entry in sample:
            f.write(json.dumps(entry) + "\n")

    print(f"  Cached {len(sample)} entries to {output_path}")


async def main():
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

    for language, url in LANGUAGE_URLS.items():
        await cache_language(language, url)

    print("\nCache complete!")
    print(f"Samples saved to: {SAMPLE_DIR}")


if __name__ == "__main__":
    asyncio.run(main())
