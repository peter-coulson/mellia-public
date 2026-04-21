"""
Dictionary search and lookup endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg2.extras import RealDictCursor

from src.api.dependencies import get_current_user, get_db
from src.config.languages import LANGUAGES
from src.dictionary.service import DictionaryService
from src.dictionary.sense_grouping import sense_group_id


router = APIRouter(prefix="/api/dictionary", tags=["dictionary"])


@router.get("/{language}/search")
async def search_dictionary(
    language: str,
    q: str = Query(..., min_length=1),
    limit: int = Query(default=20, le=100),
    db = Depends(get_db),
):
    """Search dictionary for words matching prefix."""
    dict_service = DictionaryService(db)
    words = dict_service.search_words(language, q, limit)
    return {"words": words, "count": len(words)}


@router.get("/{language}/words/{word}")
async def get_dictionary_entry(
    language: str,
    word: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get dictionary entry with sense groups."""
    dict_service = DictionaryService(db)
    entry = dict_service.get_entry(language, word)

    if not entry:
        raise HTTPException(status_code=404, detail="Word not found in dictionary")

    # Get user's region preference for IPA selection
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT pronunciation_region FROM user_language_preferences WHERE user_id = %s AND language = %s",
            (user_id, language)
        )
        prefs = cur.fetchone()

    region = prefs["pronunciation_region"] if prefs else LANGUAGES.get(language, {}).get("default_region")

    # Get best IPA for user's region
    ipa = dict_service.get_ipa(language, word, region) if region else None

    return {
        "word": entry.word,
        "ipa": ipa,
        "sense_groups": [
            {
                "sense_group_id": sg.translations[0] if sg.translations else "",  # Simplified - use proper ID
                "translations": sg.translations,
                "example": sg.example,
                "type": sg.type,
            }
            for sg in entry.sense_groups
        ],
    }


@router.get("/{language}/words/{word}/senses")
async def get_word_senses(
    language: str,
    word: str,
    db = Depends(get_db),
):
    """Get sense groups for a word (for queue preview)."""
    dict_service = DictionaryService(db)

    sense_groups = dict_service.get_sense_groups(language, word)

    if not sense_groups:
        raise HTTPException(status_code=404, detail="Word not found in dictionary")

    return {
        "word": word,
        "senses": [
            {
                "sense_group_id": sense_group_id(word, sg.translations),
                "translations": sg.translations,
                "example": sg.example,
                "type": sg.type,
            }
            for sg in sense_groups
        ],
    }
