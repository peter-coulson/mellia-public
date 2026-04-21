"""
Dictionary module for Mellia.

Provides dictionary loading, querying, and sense grouping functionality.
"""

from src.dictionary.sense_grouping import (
    SenseGroup,
    sense_group_id,
    group_senses,
)
from src.dictionary.ipa_selection import (
    select_ipa,
    get_all_ipa,
    get_ipa_with_tags,
)
from src.dictionary.service import (
    DictionaryEntry,
    DictionaryService,
)
from src.dictionary.loader import (
    DictionaryLoader,
    LoaderStats,
    load_dictionary,
)

__all__ = [
    # Sense grouping
    "SenseGroup",
    "sense_group_id",
    "group_senses",
    # IPA selection
    "select_ipa",
    "get_all_ipa",
    "get_ipa_with_tags",
    # Service
    "DictionaryEntry",
    "DictionaryService",
    # Loader
    "DictionaryLoader",
    "LoaderStats",
    "load_dictionary",
]
