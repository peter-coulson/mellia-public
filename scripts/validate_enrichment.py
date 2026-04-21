#!/usr/bin/env python3
"""Programmatic validation for enriched senses.

Runs regex/SQL patterns to catch obvious quality issues without LLM calls.

Usage:
    python scripts/validate_enrichment.py --languages es,de,fr,it,pt
    python scripts/validate_enrichment.py --languages es --show-samples

Patterns detected:
- Grammar metadata: "form of", "third-person", etc.
- Conjugation terms: "indicative", "subjunctive", "preterite", etc.
- Short definitions: < 20 characters
- Missing/empty examples
- Self-referential: definition starts with the word being defined
- Language leakage: target language words in English translation
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

# Database connection (set DATABASE_PUBLIC_URL in .env — Railway external URL)
PROD_DB_URL = os.environ["DATABASE_PUBLIC_URL"]

# QA results file
QA_RESULTS_PATH = Path(__file__).parent.parent / "data" / "qa_results.json"

# =============================================================================
# VALIDATION PATTERNS
# =============================================================================

# Grammar metadata patterns (definitions that describe grammatical forms, not meanings)
GRAMMAR_METADATA_PATTERNS = [
    r"\bform of\b",
    r"\bthird-person\b",
    r"\bfirst-person\b",
    r"\bsecond-person\b",
    r"\bsingular of\b",
    r"\bplural of\b",
    r"\bfeminine of\b",
    r"\bmasculine of\b",
    r"\bpast participle\b",
    r"\bpresent participle\b",
    r"\binfinitive of\b",
    r"\bgerund of\b",
    r"\bimperative of\b",
]

# Conjugation terms (should not appear in monolingual definitions)
CONJUGATION_PATTERNS = [
    r"\bindicative\b",
    r"\bsubjunctive\b",
    r"\bpreterite\b",
    r"\bimperfect\b",
    r"\bconditional\b",
    r"\bperfect\b",
    r"\bpluperfect\b",
    r"\bfuture\b",
    r"\bimperative\b",
]

# Common target language words that shouldn't appear in English translations
LANGUAGE_LEAKAGE = {
    "es": [
        r"\bel\b",
        r"\bla\b",
        r"\blos\b",
        r"\blas\b",
        r"\bun\b",
        r"\buna\b",
        r"\bde\b",
        r"\bque\b",
        r"\by\b",
        r"\ben\b",
        r"\bpor\b",
        r"\bpara\b",
        r"\bcon\b",
        r"\bno\b",
        r"\bse\b",
        r"\bsu\b",
        r"\bes\b",
        r"\bdel\b",
        r"\bal\b",
    ],
    "de": [
        r"\bder\b",
        r"\bdie\b",
        r"\bdas\b",
        r"\bden\b",
        r"\bdem\b",
        r"\bdes\b",
        r"\bein\b",
        r"\beine\b",
        r"\bund\b",
        r"\bist\b",
        r"\bzu\b",
        r"\bauf\b",
        r"\bmit\b",
        r"\bvon\b",
        r"\bfür\b",
        r"\bnicht\b",
        r"\bsich\b",
        r"\bals\b",
        r"\bauch\b",
    ],
    "fr": [
        r"\ble\b",
        r"\bla\b",
        r"\bles\b",
        r"\bun\b",
        r"\bune\b",
        r"\bde\b",
        r"\bdu\b",
        r"\bdes\b",
        r"\bque\b",
        r"\bet\b",
        r"\ben\b",
        r"\bpour\b",
        r"\bavec\b",
        r"\bne\b",
        r"\bpas\b",
        r"\bse\b",
        r"\best\b",
        r"\bsur\b",
        r"\bpar\b",
    ],
    "it": [
        r"\bil\b",
        r"\blo\b",
        r"\bla\b",
        r"\bi\b",
        r"\bgli\b",
        r"\ble\b",
        r"\bun\b",
        r"\buno\b",
        r"\buna\b",
        r"\bdi\b",
        r"\bche\b",
        r"\be\b",
        r"\bin\b",
        r"\bper\b",
        r"\bcon\b",
        r"\bnon\b",
        r"\bsi\b",
        r"\bè\b",
        r"\bdel\b",
    ],
    "pt": [
        r"\bo\b",
        r"\ba\b",
        r"\bos\b",
        r"\bas\b",
        r"\bum\b",
        r"\buma\b",
        r"\bde\b",
        r"\bque\b",
        r"\be\b",
        r"\bem\b",
        r"\bpara\b",
        r"\bcom\b",
        r"\bnão\b",
        r"\bse\b",
        r"\bé\b",
        r"\bdo\b",
        r"\bda\b",
        r"\bno\b",
        r"\bna\b",
    ],
}

# Minimum definition length
MIN_DEFINITION_LENGTH = 20


def load_qa_results() -> dict:
    """Load existing QA results from JSON file."""
    if QA_RESULTS_PATH.exists():
        with open(QA_RESULTS_PATH) as f:
            return json.load(f)
    return {
        "programmatic": {"checked_sense_ids": [], "issues": []},
        "llm": {"checked_sense_ids": [], "issues": []},
    }


def save_qa_results(results: dict) -> None:
    """Save QA results to JSON file."""
    QA_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(QA_RESULTS_PATH, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def get_enriched_senses(conn, languages: list[str]) -> list[dict]:
    """Get all enriched senses for specified languages."""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                ds.id AS sense_id,
                ds.language,
                ds.word,
                ds.primary_translation,
                ds.translations,
                ds.type,
                sd.definition,
                se.sentence,
                se.sentence_en
            FROM dictionary_senses ds
            JOIN sense_definitions sd ON ds.id = sd.sense_id
            JOIN sense_examples se ON ds.id = se.sense_id
            WHERE ds.language = ANY(%s)
            ORDER BY ds.language, ds.word
            """,
            (languages,),
        )
        return cur.fetchall()


def check_grammar_metadata(definition: str) -> str | None:
    """Check for grammar metadata patterns in definition."""
    definition_lower = definition.lower()
    for pattern in GRAMMAR_METADATA_PATTERNS:
        if re.search(pattern, definition_lower):
            match = re.search(pattern, definition_lower)
            return match.group(0) if match else pattern
    return None


def check_conjugation_terms(definition: str) -> str | None:
    """Check for conjugation terms in definition."""
    definition_lower = definition.lower()
    for pattern in CONJUGATION_PATTERNS:
        if re.search(pattern, definition_lower):
            match = re.search(pattern, definition_lower)
            return match.group(0) if match else pattern
    return None


def check_short_definition(definition: str) -> bool:
    """Check if definition is too short."""
    return len(definition.strip()) < MIN_DEFINITION_LENGTH


def check_empty_example(sentence: str | None, sentence_en: str | None) -> str | None:
    """Check for missing or empty examples."""
    if not sentence or not sentence.strip():
        return "missing_sentence"
    if not sentence_en or not sentence_en.strip():
        return "missing_sentence_en"
    return None


def check_self_referential(word: str, definition: str) -> bool:
    """Check if definition starts with the word being defined."""
    # Get first word of definition
    definition_words = definition.strip().split()
    if not definition_words:
        return False
    first_word = definition_words[0].lower().rstrip(".,;:!?")
    return first_word == word.lower()


def check_language_leakage(language: str, sentence_en: str) -> str | None:
    """Check for target language words in English translation."""
    if language not in LANGUAGE_LEAKAGE:
        return None

    sentence_en_lower = sentence_en.lower()
    for pattern in LANGUAGE_LEAKAGE[language]:
        if re.search(pattern, sentence_en_lower, re.IGNORECASE):
            match = re.search(pattern, sentence_en_lower, re.IGNORECASE)
            return match.group(0) if match else pattern
    return None


def validate_sense(sense: dict) -> list[dict]:
    """Run all validation checks on a single sense.

    Returns list of issues found.
    """
    issues = []
    sense_id = sense["sense_id"]
    language = sense["language"]
    word = sense["word"]
    definition = sense["definition"] or ""
    sentence = sense["sentence"]
    sentence_en = sense["sentence_en"]

    # Grammar metadata check
    grammar_match = check_grammar_metadata(definition)
    if grammar_match:
        issues.append(
            {
                "sense_id": sense_id,
                "type": "grammar_metadata",
                "pattern": grammar_match,
                "language": language,
                "word": word,
            }
        )

    # Conjugation terms check
    conjugation_match = check_conjugation_terms(definition)
    if conjugation_match:
        issues.append(
            {
                "sense_id": sense_id,
                "type": "conjugation_term",
                "pattern": conjugation_match,
                "language": language,
                "word": word,
            }
        )

    # Short definition check
    if check_short_definition(definition):
        issues.append(
            {
                "sense_id": sense_id,
                "type": "short_definition",
                "length": len(definition),
                "language": language,
                "word": word,
            }
        )

    # Empty example check
    empty_issue = check_empty_example(sentence, sentence_en)
    if empty_issue:
        issues.append(
            {
                "sense_id": sense_id,
                "type": empty_issue,
                "language": language,
                "word": word,
            }
        )

    # Self-referential check
    if check_self_referential(word, definition):
        issues.append(
            {
                "sense_id": sense_id,
                "type": "self_referential",
                "language": language,
                "word": word,
            }
        )

    # Language leakage check
    if sentence_en:
        leakage_match = check_language_leakage(language, sentence_en)
        if leakage_match:
            issues.append(
                {
                    "sense_id": sense_id,
                    "type": "language_leakage",
                    "pattern": leakage_match,
                    "language": language,
                    "word": word,
                }
            )

    return issues


def main():
    parser = argparse.ArgumentParser(description="Validate enriched senses programmatically")
    parser.add_argument(
        "--languages",
        type=str,
        default="es,de,fr,it,pt",
        help="Comma-separated language codes",
    )
    parser.add_argument(
        "--show-samples",
        action="store_true",
        help="Show sample issues for each type",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Only check senses not already in qa_results.json",
    )
    args = parser.parse_args()

    languages = [lang.strip() for lang in args.languages.split(",")]

    print(f"Connecting to database...", flush=True)
    conn = psycopg2.connect(PROD_DB_URL)

    print(f"Loading existing QA results...", flush=True)
    qa_results = load_qa_results()
    existing_checked = set(qa_results["programmatic"]["checked_sense_ids"])

    print(f"Fetching enriched senses for: {', '.join(languages)}...", flush=True)
    senses = get_enriched_senses(conn, languages)
    print(f"Found {len(senses)} enriched senses", flush=True)

    # Filter for incremental mode
    if args.incremental:
        senses = [s for s in senses if s["sense_id"] not in existing_checked]
        print(f"After filtering already-checked: {len(senses)} senses to validate", flush=True)

    # Run validation
    all_issues = []
    checked_ids = set()
    issue_counts = defaultdict(lambda: defaultdict(int))  # {language: {issue_type: count}}

    for sense in senses:
        issues = validate_sense(sense)
        all_issues.extend(issues)
        checked_ids.add(sense["sense_id"])

        for issue in issues:
            issue_counts[issue["language"]][issue["type"]] += 1

    # Merge with existing results
    qa_results["programmatic"]["checked_sense_ids"] = list(
        existing_checked | checked_ids
    )
    # Add new issues (avoid duplicates by sense_id + type)
    existing_issue_keys = {
        (i["sense_id"], i["type"]) for i in qa_results["programmatic"]["issues"]
    }
    for issue in all_issues:
        key = (issue["sense_id"], issue["type"])
        if key not in existing_issue_keys:
            qa_results["programmatic"]["issues"].append(issue)

    # Save results
    save_qa_results(qa_results)
    print(f"\nSaved results to {QA_RESULTS_PATH}", flush=True)

    # Print summary
    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)

    total_issues = 0
    for lang in languages:
        lang_counts = issue_counts[lang]
        if lang_counts:
            print(f"\n{lang.upper()}:")
            for issue_type, count in sorted(lang_counts.items(), key=lambda x: -x[1]):
                print(f"  {issue_type}: {count}")
                total_issues += count

    print(f"\nTotal issues found: {total_issues}")
    print(f"Total senses validated: {len(checked_ids)}")
    print(f"Total senses in QA file: {len(qa_results['programmatic']['checked_sense_ids'])}")

    # Calculate pass rate
    senses_with_issues = len({i["sense_id"] for i in all_issues})
    pass_rate = (len(checked_ids) - senses_with_issues) / len(checked_ids) * 100 if checked_ids else 0
    print(f"Pass rate: {pass_rate:.1f}% ({len(checked_ids) - senses_with_issues}/{len(checked_ids)} senses)")

    # Show samples if requested
    if args.show_samples and all_issues:
        print("\n" + "=" * 70)
        print("SAMPLE ISSUES")
        print("=" * 70)

        # Group by type
        issues_by_type = defaultdict(list)
        for issue in all_issues:
            issues_by_type[issue["type"]].append(issue)

        for issue_type, issues in sorted(issues_by_type.items()):
            print(f"\n{issue_type} (showing up to 3):")
            for issue in issues[:3]:
                sense = next(
                    (s for s in senses if s["sense_id"] == issue["sense_id"]), None
                )
                if sense:
                    print(f"  [{issue['language']}] {issue['word']}")
                    print(f"    Definition: {sense['definition'][:80]}...")
                    if "pattern" in issue:
                        print(f"    Pattern: {issue['pattern']}")

    conn.close()


if __name__ == "__main__":
    main()
