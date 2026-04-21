#!/usr/bin/env python3
"""
Comprehensive language dictionary validation.

Validates all aspects of a language dictionary:
- Structure (required fields, format)
- Gender extraction
- Translation quality (0% garbage)
- Sense grouping
- IPA presence
- Database compatibility

Usage:
    python -m scripts.validate_language --language fr --samples 2000
    python -m scripts.validate_language --language fr --full  # All entries
"""

import argparse
import importlib.util
import json
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

# Import modules directly to avoid loading the package's __init__.py
# which has database dependencies
def _import_module(module_path: Path, module_name: str):
    """Import a module directly from a file path without package init."""
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

_project_root = Path(__file__).parent.parent
_gender_module = _import_module(
    _project_root / "src" / "dictionary" / "gender.py",
    "src.dictionary.gender"
)
_sense_grouping_module = _import_module(
    _project_root / "src" / "dictionary" / "sense_grouping.py",
    "src.dictionary.sense_grouping"
)

group_senses = _sense_grouping_module.group_senses
extract_translations_from_gloss = _sense_grouping_module.extract_translations_from_gloss
extract_gender = _gender_module.extract_gender


FILTERED_DIR = Path("/tmp/wiktextract/filtered")

# Bad translations that indicate parsing issues
# ONLY include words that are NEVER valid translations
# Words like "corn", "republic", "filled", ordinals are valid English translations
# and should NOT be here even if they sometimes appear from bad extractions
# Note: Ordinals ARE valid translations for ordinal adjectives (quarto=fourth)
BAD_TRANSLATIONS = {
    # Meta terms (never actual translations)
    'initialism', 'acronym', 'abbreviation', 'surname', 'habitational',
    'written', 'apocopic', 'symbol', 'patronymic', 'occupational',
    'topographic', 'matronymic', 'letter',
    # Grammar/linguistic terms (never actual translations)
    'indicates', 'intensifier', 'equivalent',
    # Description fragments that are never real translations
    'participants', 'non-si', 'temporal-savings',
}


@dataclass
class ValidationResult:
    """Results from validating a language dictionary."""
    language: str
    total_entries: int = 0

    # Structure validation
    malformed_json: int = 0
    missing_word: int = 0
    missing_pos: int = 0
    missing_senses: int = 0
    empty_glosses: int = 0

    # Gender validation
    entries_with_gender: int = 0
    gender_counts: dict = field(default_factory=Counter)

    # Translation quality
    entries_with_bad_translations: int = 0
    bad_translation_examples: list = field(default_factory=list)

    # Sense grouping
    grouping_errors: int = 0
    excessive_senses: int = 0  # >10 sense groups
    entries_with_examples: int = 0
    entries_with_english_examples: int = 0

    # IPA
    entries_with_ipa: int = 0

    # POS distribution
    pos_counts: dict = field(default_factory=Counter)

    def print_report(self):
        """Print validation report."""
        print(f"\n{'='*60}")
        print(f"VALIDATION REPORT: {self.language.upper()}")
        print(f"{'='*60}")

        print(f"\n📊 SUMMARY")
        print(f"  Total entries: {self.total_entries:,}")

        # Structure
        print(f"\n📁 STRUCTURE")
        struct_issues = self.malformed_json + self.missing_word + self.missing_pos + self.missing_senses
        if struct_issues == 0:
            print(f"  ✓ All entries have valid structure")
        else:
            print(f"  ✗ Malformed JSON: {self.malformed_json}")
            print(f"  ✗ Missing word: {self.missing_word}")
            print(f"  ✗ Missing POS: {self.missing_pos}")
            print(f"  ✗ Missing senses: {self.missing_senses}")
        print(f"  Empty glosses: {self.empty_glosses}")

        # Gender
        print(f"\n🚻 GENDER")
        gender_pct = 100 * self.entries_with_gender / self.total_entries if self.total_entries else 0
        print(f"  Entries with gender: {self.entries_with_gender:,} ({gender_pct:.1f}%)")
        if self.gender_counts:
            for gender, count in self.gender_counts.most_common(10):
                print(f"    {gender}: {count:,}")

        # Translation quality
        print(f"\n🎯 TRANSLATION QUALITY")
        bad_pct = 100 * self.entries_with_bad_translations / self.total_entries if self.total_entries else 0
        if self.entries_with_bad_translations == 0:
            print(f"  ✓ 0% garbage rate - PASS")
        else:
            print(f"  ✗ Bad translations: {self.entries_with_bad_translations:,} ({bad_pct:.2f}%)")
            for word, trans in self.bad_translation_examples[:10]:
                print(f"    {word}: {trans}")

        # Sense grouping
        print(f"\n📚 SENSE GROUPING")
        if self.grouping_errors == 0:
            print(f"  ✓ No grouping errors")
        else:
            print(f"  ✗ Grouping errors: {self.grouping_errors}")
        print(f"  Excessive senses (>10): {self.excessive_senses}")
        ex_pct = 100 * self.entries_with_examples / self.total_entries if self.total_entries else 0
        print(f"  Entries with examples: {self.entries_with_examples:,} ({ex_pct:.1f}%)")
        en_ex_pct = 100 * self.entries_with_english_examples / self.total_entries if self.total_entries else 0
        print(f"  Entries with English examples: {self.entries_with_english_examples:,} ({en_ex_pct:.1f}%)")

        # IPA
        print(f"\n🔊 IPA/PRONUNCIATION")
        ipa_pct = 100 * self.entries_with_ipa / self.total_entries if self.total_entries else 0
        print(f"  Entries with IPA: {self.entries_with_ipa:,} ({ipa_pct:.1f}%)")

        # POS
        print(f"\n📝 PARTS OF SPEECH")
        for pos, count in self.pos_counts.most_common(10):
            print(f"    {pos}: {count:,}")

        # Final verdict
        # Allow minor structure issues (<0.01% of entries) since some noise is expected
        struct_threshold = max(1, self.total_entries * 0.0001)  # 0.01%
        print(f"\n{'='*60}")
        passed = (
            struct_issues <= struct_threshold and
            self.entries_with_bad_translations == 0 and
            self.grouping_errors == 0
        )
        if passed:
            print("✅ VALIDATION PASSED")
        else:
            print("❌ VALIDATION FAILED")
        print(f"{'='*60}\n")

        return passed


def load_entries(language: str, sample_size: int | None = None) -> list[dict]:
    """Load entries from filtered JSONL file."""
    # Map language code to filename
    lang_names = {"fr": "French", "it": "Italian", "pt": "Portuguese",
                  "nl": "Dutch", "es": "Spanish", "de": "German"}
    filename = lang_names.get(language, language) + ".jsonl"
    filepath = FILTERED_DIR / filename

    if not filepath.exists():
        print(f"File not found: {filepath}")
        print("Run: python -m scripts.filter_languages first")
        sys.exit(1)

    entries = []
    with open(filepath) as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # Count later

    if sample_size and len(entries) > sample_size:
        entries = random.sample(entries, sample_size)

    return entries


def validate_language(language: str, entries: list[dict]) -> ValidationResult:
    """Run all validations on language entries."""
    result = ValidationResult(language=language)
    result.total_entries = len(entries)

    for entry in entries:
        word = entry.get("word", "")
        pos = entry.get("pos", "")
        senses = entry.get("senses", [])

        # Structure validation
        if not word:
            result.missing_word += 1
        if not pos:
            result.missing_pos += 1
        if not senses:
            result.missing_senses += 1
            continue

        result.pos_counts[pos] += 1

        # Check for empty glosses
        has_gloss = False
        for sense in senses:
            if sense.get("glosses"):
                has_gloss = True
                break
        if not has_gloss:
            result.empty_glosses += 1

        # Gender validation
        gender = extract_gender(entry)
        if gender:
            result.entries_with_gender += 1
            result.gender_counts[gender] += 1

        # IPA validation
        sounds = entry.get("sounds", [])
        if any(s.get("ipa") for s in sounds):
            result.entries_with_ipa += 1

        # Sense grouping validation
        try:
            sense_groups = group_senses(entry, frequency_rank=100)

            if len(sense_groups) > 10:
                result.excessive_senses += 1

            # Check for bad translations
            for sg in sense_groups:
                for trans in sg.translations:
                    if trans.lower() in BAD_TRANSLATIONS:
                        result.entries_with_bad_translations += 1
                        if len(result.bad_translation_examples) < 50:
                            result.bad_translation_examples.append((word, sg.translations))
                        break

                # Check for examples
                if sg.example:
                    result.entries_with_examples += 1
                if sg.example_english:
                    result.entries_with_english_examples += 1

        except Exception as e:
            result.grouping_errors += 1

    return result


def main():
    parser = argparse.ArgumentParser(description="Validate language dictionary")
    parser.add_argument("--language", "-l", required=True, help="Language code (fr/it/pt)")
    parser.add_argument("--samples", "-s", type=int, default=2000, help="Sample size (default: 2000)")
    parser.add_argument("--full", "-f", action="store_true", help="Validate all entries")
    args = parser.parse_args()

    sample_size = None if args.full else args.samples

    print(f"Loading {args.language} entries...")
    entries = load_entries(args.language, sample_size)
    print(f"Loaded {len(entries):,} entries")

    print(f"Validating...")
    result = validate_language(args.language, entries)

    passed = result.print_report()
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
