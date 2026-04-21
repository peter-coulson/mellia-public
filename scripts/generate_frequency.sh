#!/bin/bash
# Generate frequency lists for baseline queue
# Creates frequency/es.json and frequency/de.json
#
# Usage: ./scripts/generate_frequency.sh
#
# This script:
# 1. Creates a temporary venv with wordfreq
# 2. Generates top 5k word rankings per language
# 3. Outputs JSON files to frequency/
# 4. Cleans up the temp venv
#
# After running, upload to R2:
#   aws s3 cp frequency/ s3://large-file-storage/frequency/ --recursive --endpoint-url https://xxx.r2.cloudflarestorage.com

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
OUTPUT_DIR="$PROJECT_DIR/frequency"
TEMP_VENV=$(mktemp -d)

cleanup() {
    echo "Cleaning up..."
    rm -rf "$TEMP_VENV"
}
trap cleanup EXIT

echo "Creating temporary environment..."
python3 -m venv "$TEMP_VENV"
source "$TEMP_VENV/bin/activate"
pip install -q wordfreq

echo "Generating frequency lists..."
python3 << EOF
import json
from pathlib import Path
from wordfreq import zipf_frequency, top_n_list

BASELINE_SIZE = 5000
OUTPUT_DIR = Path("$OUTPUT_DIR")
PROJECT_DIR = Path("$PROJECT_DIR")
OUTPUT_DIR.mkdir(exist_ok=True)

# Language code -> dictionary filename
LANGUAGES = {
    "es": "Español",
    "de": "Deutsch",
    "fr": "Français",
    "it": "Italiano",
    "pt": "Português",
}

for code, dict_name in LANGUAGES.items():
    print(f"Processing {dict_name} ({code})...")

    # Try to load dictionary words for intersection
    dict_path = PROJECT_DIR / "dictionaries" / f"{dict_name}.jsonl"
    dictionary_words = set()

    if dict_path.exists():
        print(f"  Loading dictionary from {dict_path}")
        with open(dict_path) as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    if word := entry.get("word"):
                        dictionary_words.add(word)
                except json.JSONDecodeError:
                    continue
        print(f"  Found {len(dictionary_words):,} dictionary words")
    else:
        print(f"  Dictionary not found, using wordfreq top words only")

    # Get candidates: either intersection with dict, or wordfreq top words
    if dictionary_words:
        candidates = dictionary_words
    else:
        candidates = set(top_n_list(code, 20000))

    # Score and rank by frequency
    scored = []
    for word in candidates:
        freq = zipf_frequency(word, code)
        if freq > 0:
            scored.append((word, freq))

    scored.sort(key=lambda x: -x[1])

    # Take top N words as ordered list (most common first)
    top_words = scored[:BASELINE_SIZE]
    word_list = [word for word, _ in top_words]

    # Write output as list (frequency.py expects list or {"words": [...]})
    output_path = OUTPUT_DIR / f"{code}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(word_list, f, ensure_ascii=False)

    print(f"  Wrote {len(word_list):,} words to {output_path}")

    # Show top 10 as sanity check
    print(f"  Top 10: {', '.join(word_list[:10])}")

print("\nDone!")
EOF

echo ""
echo "Frequency files generated in $OUTPUT_DIR/"
echo ""
echo "Next steps:"
echo "  1. Review the generated files"
echo "  2. Upload to R2:"
echo "     aws s3 cp $OUTPUT_DIR/ s3://large-file-storage/frequency/ --recursive --endpoint-url https://\$R2_ACCOUNT_ID.r2.cloudflarestorage.com"
