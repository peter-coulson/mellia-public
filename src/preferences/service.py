"""
Preferences service - business logic for user language preferences.

All SQL and data manipulation lives here. Routes handle HTTP concerns only.
"""

from datetime import datetime, timezone

from psycopg2.extras import RealDictCursor

from src.config.app import DEFAULT_IMAGE_STYLE
from src.config.languages import (
    LANGUAGES,
    get_voice_id,
    get_default_region,
    get_default_gender,
)

from .models import LanguagePreferences


class PreferencesService:
    """Service for user language preferences operations."""

    def __init__(self, db):
        self.db = db

    def get_preferences(self, user_id: str, language: str) -> LanguagePreferences:
        """
        Get user's preferences for a language.

        Always returns a LanguagePreferences object, using defaults if no
        stored preferences exist.

        Args:
            user_id: User ID
            language: Language code (e.g., 'es', 'de')

        Returns:
            LanguagePreferences with stored or default values
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM user_language_preferences WHERE user_id = %s AND language = %s",
                (user_id, language)
            )
            row = cur.fetchone()

        if not row:
            # Return defaults
            region = get_default_region(language)
            gender = get_default_gender(language)
            return LanguagePreferences(
                language=language,
                pronunciation_region=region,
                voice_gender=gender,
                elevenlabs_voice_id=get_voice_id(language, region, gender),
                default_image_style=DEFAULT_IMAGE_STYLE,
                review_back_style="translation",
            )

        # Compute voice_id from region + gender
        row_dict = dict(row)
        region = row_dict.get("pronunciation_region") or get_default_region(language)
        gender = row_dict.get("voice_gender") or get_default_gender(language)
        voice_id = get_voice_id(language, region, gender)

        return LanguagePreferences(
            language=language,
            pronunciation_region=row_dict.get("pronunciation_region"),
            voice_gender=row_dict.get("voice_gender"),
            elevenlabs_voice_id=voice_id,
            default_image_style=row_dict.get("default_image_style"),
            review_back_style=row_dict.get("review_back_style") or "translation",
        )

    def set_preferences(
        self,
        user_id: str,
        language: str,
        pronunciation_region: str | None = None,
        voice_gender: str | None = None,
        default_image_style: str | None = None,
        review_back_style: str | None = None,
    ) -> LanguagePreferences:
        """
        Update user's preferences for a language.

        Uses UPSERT to insert or update. Only non-None values are updated.

        Args:
            user_id: User ID
            language: Language code (e.g., 'es', 'de')
            pronunciation_region: Optional region preference
            voice_gender: Optional voice gender ('male' or 'female')
            default_image_style: Optional image style
            review_back_style: Optional review card back style ('translation' or 'monolingual')

        Returns:
            Updated LanguagePreferences

        Raises:
            ValueError: If language, region, or gender is invalid
        """
        # Validate language
        if language not in LANGUAGES:
            raise ValueError(f"Unsupported language: {language}")

        # Validate region if provided
        if pronunciation_region:
            valid_regions = LANGUAGES[language].get("regions", {})
            if pronunciation_region not in valid_regions:
                raise ValueError(f"Invalid region: {pronunciation_region}")

        # Validate gender if provided
        if voice_gender and voice_gender not in ("male", "female"):
            raise ValueError(f"Invalid voice gender: {voice_gender}. Must be 'male' or 'female'.")

        # Validate review_back_style if provided
        if review_back_style and review_back_style not in ("translation", "monolingual"):
            raise ValueError(f"Invalid review_back_style: {review_back_style}. Must be 'translation' or 'monolingual'.")

        # Get current values to compute voice_id
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT pronunciation_region, voice_gender FROM user_language_preferences WHERE user_id = %s AND language = %s",
                (user_id, language)
            )
            current = cur.fetchone()

        region = pronunciation_region or (current["pronunciation_region"] if current else None) or get_default_region(language)
        gender = voice_gender or (current["voice_gender"] if current else None) or get_default_gender(language)
        voice_id = get_voice_id(language, region, gender)

        with self.db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_language_preferences (user_id, language, pronunciation_region, voice_gender, elevenlabs_voice_id, default_image_style, review_back_style, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT(user_id, language) DO UPDATE SET
                    pronunciation_region = COALESCE(EXCLUDED.pronunciation_region, user_language_preferences.pronunciation_region),
                    voice_gender = COALESCE(EXCLUDED.voice_gender, user_language_preferences.voice_gender),
                    elevenlabs_voice_id = EXCLUDED.elevenlabs_voice_id,
                    default_image_style = COALESCE(EXCLUDED.default_image_style, user_language_preferences.default_image_style),
                    review_back_style = COALESCE(EXCLUDED.review_back_style, user_language_preferences.review_back_style),
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    user_id, language,
                    pronunciation_region, voice_gender, voice_id,
                    default_image_style, review_back_style, datetime.now(timezone.utc).isoformat()
                )
            )
        self.db.commit()

        # Return updated preferences
        return self.get_preferences(user_id, language)

    def get_all_preferences(self, user_id: str) -> list[LanguagePreferences]:
        """
        Get all language preferences for a user.

        Args:
            user_id: User ID

        Returns:
            List of LanguagePreferences for all languages the user has set
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM user_language_preferences WHERE user_id = %s",
                (user_id,)
            )
            rows = cur.fetchall()

        preferences = []
        for row in rows:
            row_dict = dict(row)
            language = row_dict["language"]
            region = row_dict.get("pronunciation_region") or get_default_region(language)
            gender = row_dict.get("voice_gender") or get_default_gender(language)
            voice_id = get_voice_id(language, region, gender)

            preferences.append(LanguagePreferences(
                language=language,
                pronunciation_region=row_dict.get("pronunciation_region"),
                voice_gender=row_dict.get("voice_gender"),
                elevenlabs_voice_id=voice_id,
                default_image_style=row_dict.get("default_image_style"),
                review_back_style=row_dict.get("review_back_style") or "translation",
            ))

        return preferences
