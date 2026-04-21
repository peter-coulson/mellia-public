#!/usr/bin/env python3
"""
Fast parsing test harness.

Test parsing changes on cached samples without DB reload.

Usage:
    # Test specific word
    python -m scripts.test_parsing --word "perro" --language es

    # Test random sample
    python -m scripts.test_parsing --sample 30 --language es

    # Test with verbose output
    python -m scripts.test_parsing --word "sein" --language de --verbose

    # Show only issues
    python -m scripts.test_parsing --sample 50 --language es --issues-only
"""

import argparse
import json
import random
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.dictionary.sense_grouping import (
    extract_translations_from_gloss,
    group_senses,
    _is_likely_english_gloss,
    _extract_sense_data,
)

SAMPLE_DIR = Path("/tmp/dict_samples")

# Known garbage patterns - words that should NOT appear as translations
# Note: Some legitimate words (like "singular", "law", "form") may appear as actual
# translations for grammar/legal vocabulary. The patterns here are for words
# that are ONLY garbage when extracted (like "accusative" which is never a
# useful translation).
GARBAGE_PATTERNS = {
    "grammar": {"accusative", "dative", "genitive", "nominative",
                "reflexive", "transitive", "intransitive", "infinitive",
                "gerund", "participle", "indicative", "subjunctive"},
    # Note: "singular", "plural", "feminine", "masculine", "form" removed - these
    # are legitimate vocabulary words in their own right
    "meta": {"abbreviation", "used"},
    # Note: "particularly", "especially", "often", etc. removed - now
    # filtered at extraction time in sense_grouping.py
}


def load_cached_entries(language: str) -> list[dict]:
    """Load cached entries for a language."""
    cache_file = SAMPLE_DIR / f"{language}_sample.jsonl"
    if not cache_file.exists():
        print(f"Cache not found: {cache_file}")
        print("Run: python -m scripts.cache_dict_samples")
        sys.exit(1)

    entries = []
    with open(cache_file) as f:
        for line in f:
            entries.append(json.loads(line))
    return entries


def analyze_entry(entry: dict, verbose: bool = False) -> dict:
    """Analyze parsing results for an entry."""
    word = entry.get("word", "")
    pos = entry.get("pos", "")
    senses = entry.get("senses", [])

    result = {
        "word": word,
        "pos": pos,
        "raw_senses": len(senses),
        "issues": [],
        "translations": [],
    }

    # Get grouped senses
    sense_groups = group_senses(entry, frequency_rank=100)
    result["grouped_senses"] = len(sense_groups)

    for sg in sense_groups:
        result["translations"].append(sg.translations)

        # Check for garbage
        for trans in sg.translations:
            trans_lower = trans.lower()
            for category, patterns in GARBAGE_PATTERNS.items():
                if trans_lower in patterns:
                    result["issues"].append(f"{category}: '{trans}'")

    if verbose:
        print(f"\n{'='*60}")
        print(f"Word: {word} | POS: {pos}")
        print(f"Raw senses: {len(senses)}")
        for i, sense in enumerate(senses[:3]):
            gloss = sense.get("glosses", [""])[0][:80]
            print(f"  Sense {i}: {gloss}")
            is_english = _is_likely_english_gloss(sense.get("glosses", [""])[0])
            print(f"    Is English: {is_english}")
        print(f"Extracted translations: {result['translations']}")
        if result["issues"]:
            print(f"Issues: {result['issues']}")

    return result


def main():
    parser = argparse.ArgumentParser(description="Test dictionary parsing")
    parser.add_argument("--word", "-w", help="Test specific word")
    parser.add_argument("--sample", "-s", type=int, help="Test N random words")
    parser.add_argument("--language", "-l", default="es", help="Language (es/de)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--issues-only", "-i", action="store_true", help="Only show entries with issues")
    args = parser.parse_args()

    if not args.word and not args.sample:
        print("Specify --word or --sample")
        sys.exit(1)

    entries = load_cached_entries(args.language)
    print(f"Loaded {len(entries)} cached entries for {args.language}")

    if args.word:
        # Find specific word
        matches = [e for e in entries if e.get("word") == args.word]
        if not matches:
            print(f"Word '{args.word}' not in cache. Try a different word or refresh cache.")
            sys.exit(1)
        for entry in matches:
            analyze_entry(entry, verbose=True)
    else:
        # Random sample
        sample = random.sample(entries, min(args.sample, len(entries)))

        stats = {"total": 0, "with_issues": 0, "issue_types": {}}

        for entry in sample:
            result = analyze_entry(entry, verbose=args.verbose)
            stats["total"] += 1

            if result["issues"]:
                stats["with_issues"] += 1
                for issue in result["issues"]:
                    category = issue.split(":")[0]
                    stats["issue_types"][category] = stats["issue_types"].get(category, 0) + 1

                if args.issues_only or args.verbose:
                    print(f"{result['word']:20} | {result['translations']} | {result['issues']}")
            elif not args.issues_only and not args.verbose:
                print(f"{result['word']:20} | {result['translations']}")

        print(f"\n{'='*60}")
        print(f"Summary: {stats['with_issues']}/{stats['total']} entries have issues ({100*stats['with_issues']/stats['total']:.1f}%)")
        if stats["issue_types"]:
            print("Issue breakdown:")
            for category, count in sorted(stats["issue_types"].items(), key=lambda x: -x[1]):
                print(f"  {category}: {count}")


if __name__ == "__main__":
    main()
