"""
Preferences domain models.

Dataclasses for user language preferences.
"""

from dataclasses import dataclass


@dataclass
class LanguagePreferences:
    """User preferences for a specific language."""
    language: str
    pronunciation_region: str | None
    voice_gender: str | None
    elevenlabs_voice_id: str | None
    default_image_style: str | None
    review_back_style: str | None  # 'translation' or 'monolingual'

    @classmethod
    def from_row(cls, row: dict, language: str) -> "LanguagePreferences":
        """Create LanguagePreferences from database row dict."""
        return cls(
            language=language,
            pronunciation_region=row.get("pronunciation_region"),
            voice_gender=row.get("voice_gender"),
            elevenlabs_voice_id=row.get("elevenlabs_voice_id"),
            default_image_style=row.get("default_image_style"),
            review_back_style=row.get("review_back_style"),
        )
