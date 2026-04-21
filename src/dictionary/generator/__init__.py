"""Dictionary generator package for building dictionary databases."""

from .ipa_selector import select_peninsular, select_south_america, select_standard_german
from .sense_processor import ProcessedSense, process_entry, serialize_translations
from .schema import create_tables, drop_tables, validate_schema, clear_language
from .loader import load_language, LoaderStats

__all__ = [
    # IPA selection
    "select_peninsular",
    "select_south_america",
    "select_standard_german",
    # Sense processing
    "ProcessedSense",
    "process_entry",
    "serialize_translations",
    # Schema
    "create_tables",
    "drop_tables",
    "validate_schema",
    "clear_language",
    # Loader
    "load_language",
    "LoaderStats",
]
