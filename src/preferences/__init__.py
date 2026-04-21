"""
Preferences module for user language preferences.

Exports:
- PreferencesService: Main service for preference operations
- LanguagePreferences: User language preferences dataclass
"""

from src.preferences.models import LanguagePreferences
from src.preferences.service import PreferencesService

__all__ = [
    # Service
    "PreferencesService",
    # Dataclasses
    "LanguagePreferences",
]
