"""
User preferences endpoints.
"""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException

from src.api.dependencies import get_current_user, get_db
from src.api.models import LanguagePreferences as LanguagePreferencesRequest
from src.config.app import DEFAULT_IMAGE_STYLE, get_image_styles
from src.config.languages import LANGUAGES, VOICES
from src.preferences.service import PreferencesService


router = APIRouter(prefix="/api/preferences", tags=["preferences"])


@router.get("/{language}")
async def get_language_preferences(
    language: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get user's preferences for a language."""
    service = PreferencesService(db)
    prefs = service.get_preferences(user_id, language)
    return asdict(prefs)


@router.put("/{language}")
async def update_language_preferences(
    language: str,
    prefs: LanguagePreferencesRequest,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Update user's preferences for a language."""
    service = PreferencesService(db)

    try:
        service.set_preferences(
            user_id=user_id,
            language=language,
            pronunciation_region=prefs.pronunciation_region,
            voice_gender=prefs.voice_gender,
            default_image_style=prefs.default_image_style,
            review_back_style=prefs.review_back_style,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"updated": True, "language": language}


@router.get("/{language}/regions")
async def list_regions(language: str):
    """List available pronunciation regions for a language."""
    if language not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {language}")

    regions = LANGUAGES[language].get("regions", {})
    return {
        "language": language,
        "default": LANGUAGES[language].get("default_region"),
        "regions": [
            {"code": code, **info}
            for code, info in regions.items()
        ],
    }


@router.get("/{language}/styles")
async def list_image_styles(language: str):
    """List available image styles."""
    return {
        "language": language,
        "default": DEFAULT_IMAGE_STYLE,
        "styles": get_image_styles(),
    }


@router.get("/{language}/voices")
async def list_voices(language: str):
    """List available voices for a language (male and female)."""
    if language not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {language}")

    lang_config = VOICES.get(language, {})
    if not lang_config:
        return {"language": language, "default_voice_id": None, "voices": []}

    default_gender = lang_config.get("default_gender", "female")
    default_voice = lang_config.get(default_gender, {})

    voices = [
        {"id": lang_config["female"]["id"], "name": lang_config["female"]["name"], "gender": "female"},
        {"id": lang_config["male"]["id"], "name": lang_config["male"]["name"], "gender": "male"},
    ]

    return {
        "language": language,
        "default_voice_id": default_voice.get("id"),
        "voices": voices,
    }
