"""
Sense Processor

Pure functions for processing wiktextract entries into SQL-ready sense data.
This module has NO database access - it transforms dictionary data into a format
suitable for database insertion.

Key functions:
- process_entry(): Main function to convert entry into ProcessedSense objects
- serialize_translations(): Convert translations list to JSON for storage
"""

import json
from dataclasses import dataclass

from src.dictionary.sense_grouping import group_senses, sense_group_id, SenseGroup


@dataclass
class ProcessedSense:
    """
    SQL-ready sense data extracted from a wiktextract entry.

    This dataclass represents a single sense ready for database insertion,
    with all fields normalized and the sense_group_id pre-computed.
    """
    sense_group_id: str          # 12-char hex hash for deduplication
    primary_translation: str     # First translation (for indexing)
    translations: list[str]      # Full list (will be JSON-serialized)
    example: str | None
    example_english: str | None
    type: str | None             # Part of speech
    gender: str | None           # Grammatical gender: m, f, mf, n, m-p, f-p (nouns only)
    has_english_source: bool


def process_entry(
    entry: dict,
    word: str,
    frequency_rank: int | None = None,
) -> list[ProcessedSense]:
    """
    Process a wiktextract entry into SQL-ready sense data.

    This wraps the existing sense grouping logic and converts output
    to ProcessedSense format suitable for database insertion.

    Args:
        entry: Raw wiktextract JSON entry
        word: The word being processed (needed for sense_group_id)
        frequency_rank: 1-indexed frequency rank for tiered capping

    Returns:
        List of ProcessedSense objects ready for SQL INSERT
    """
    sense_groups = group_senses(entry, frequency_rank)

    result = []
    for sg in sense_groups:
        sg_id = sense_group_id(word, sg.translations)
        primary = sg.translations[0] if sg.translations else ""

        result.append(ProcessedSense(
            sense_group_id=sg_id,
            primary_translation=primary,
            translations=sg.translations,
            example=sg.example,
            example_english=sg.example_english,
            type=sg.type,
            gender=sg.gender,
            has_english_source=sg.has_english_source,
        ))

    return result


def serialize_translations(translations: list[str]) -> str:
    """
    Serialize translations list to JSON for database storage.

    Args:
        translations: List of translation strings

    Returns:
        JSON string representation of the list
    """
    return json.dumps(translations, ensure_ascii=False)
