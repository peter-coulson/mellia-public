"""
Queue operations endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg2.extras import RealDictCursor

from src.api.dependencies import get_current_user, get_db
from src.api.models import SkipWord, SkipSense, PriorityWordAdd
from src.config.languages import LANGUAGES
from src.config.translation_filters import filter_translations
from src.dictionary.service import DictionaryService
from src.queue.service import QueueService


router = APIRouter(prefix="/api", tags=["queue"])


@router.get("/queue/search")
async def search_queue_words(
    language: str,
    q: str = Query(..., min_length=1),
    limit: int = Query(default=20, le=50),
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Search dictionary words.

    Returns words with meaning and sense count.
    Used for searching words in the dictionary.
    """
    dict_service = DictionaryService(db)

    # Get detailed search results from dictionary
    results = dict_service.search_words_detailed(language, q, limit)

    return {"words": results, "count": len(results)}


@router.post("/queue/skip-word")
async def skip_word(
    skip: SkipWord,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Skip an entire word."""
    # Check if already skipped (NULL doesn't work with ON CONFLICT)
    with db.cursor() as cur:
        cur.execute(
            "SELECT id FROM skipped WHERE user_id = %s AND language = %s AND word = %s AND sense_id IS NULL",
            (user_id, skip.language, skip.word)
        )
        existing = cur.fetchone()

    if existing:
        skip_id = existing[0]
    else:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO skipped (user_id, language, word, sense_id) VALUES (%s, %s, %s, NULL) RETURNING id",
                (user_id, skip.language, skip.word)
            )
            result = cur.fetchone()
            skip_id = result[0] if result else None
        db.commit()

    return {"skipped": True, "word": skip.word, "skip_id": skip_id}


@router.post("/queue/skip-sense")
async def skip_sense(
    skip: SkipSense,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Skip a specific sense of a word."""
    # Check if already skipped
    with db.cursor() as cur:
        cur.execute(
            "SELECT id FROM skipped WHERE user_id = %s AND language = %s AND sense_id = %s",
            (user_id, skip.language, skip.sense_id)
        )
        existing = cur.fetchone()

    if existing:
        skip_id = existing[0]
    else:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO skipped (user_id, language, word, sense_id) VALUES (%s, %s, %s, %s) RETURNING id",
                (user_id, skip.language, skip.word, skip.sense_id)
            )
            result = cur.fetchone()
            skip_id = result[0] if result else None
        db.commit()

    return {"skipped": True, "word": skip.word, "sense_id": skip.sense_id, "skip_id": skip_id}


@router.get("/queue/skipped")
async def list_skipped(
    language: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """List skipped words and senses."""
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT * FROM skipped WHERE user_id = %s AND language = %s",
            (user_id, language)
        )
        rows = cur.fetchall()

    return {"skipped": [dict(row) for row in rows]}


@router.get("/queue/skipped/summary")
async def get_skipped_summary(
    language: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Get aggregated skipped words with counts.

    Returns words grouped with skipped_count and total_count for each.
    """
    queue_service = QueueService(db)
    words = queue_service.get_skipped_summary(user_id, language)

    return {
        "language": language,
        "words": words,
        "count": len(words),
    }


@router.delete("/queue/skipped/{skip_id}")
async def restore_skipped(
    skip_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Restore a skipped word or sense."""
    with db.cursor() as cur:
        cur.execute(
            "DELETE FROM skipped WHERE id = %s AND user_id = %s",
            (skip_id, user_id)
        )
        rowcount = cur.rowcount
    db.commit()

    if rowcount == 0:
        raise HTTPException(status_code=404, detail="Skipped item not found")

    return {"restored": True}


@router.get("/queue/next")
async def get_next_queue_item(
    language: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get the next sense to create a card for."""
    queue_service = QueueService(db)
    item = queue_service.get_next_sense(user_id, language)

    if not item:
        return {"item": None, "message": "No more words in queue"}

    return {
        "item": {
            "word": item.word,
            "sense_id": item.sense_id,
            "translations": item.sense_group.translations,
            "example": item.sense_group.example,
            "type": item.sense_group.type,
        }
    }


@router.get("/add/{deck_id}/next")
async def get_next_sense_for_deck(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Get the next sense to create a card for in a specific deck.

    Returns the next word/sense from the queue, formatted for the Add page UI.
    """
    # Get deck to find language
    with db.cursor() as cur:
        cur.execute(
            "SELECT language FROM decks WHERE id = %s AND user_id = %s AND deleted_at IS NULL",
            (deck_id, user_id)
        )
        deck = cur.fetchone()

    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")

    language = deck[0]

    # Get user's region preference for IPA selection
    with db.cursor() as cur:
        cur.execute(
            "SELECT pronunciation_region FROM user_language_preferences WHERE user_id = %s AND language = %s",
            (user_id, language)
        )
        prefs = cur.fetchone()
    region = prefs[0] if prefs else LANGUAGES[language]["default_region"]

    # Get next sense from queue
    queue_service = QueueService(db)
    item = queue_service.get_next_sense(user_id, language)

    if not item:
        raise HTTPException(status_code=404, detail="No more senses in queue")

    # Get IPA for the word
    dict_service = DictionaryService(db)
    ipa = dict_service.get_ipa(language, item.word, region) or ""

    # Count remaining senses for this word
    sense_groups = dict_service.get_sense_groups(language, item.word)
    remaining_senses = 0
    for sg in sense_groups:
        with db.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM cards WHERE user_id = %s AND sense_id = %s",
                (user_id, sg.sense_id)
            )
            existing = cur.fetchone()
        if not existing:
            remaining_senses += 1

    return {
        "word": item.word,
        "ipa": ipa,
        "audio_url": None,  # Generated after card creation
        "sense": {
            "sense_id": item.sense_id,
            "meaning": ", ".join(item.sense_group.translations),
            "example": item.sense_group.example,
            "exampleEnglish": item.sense_group.example_english,
        },
        "remaining_senses": remaining_senses,
    }


@router.get("/queue/preview")
async def get_queue_preview(
    language: str,
    limit: int = Query(default=20, le=100),
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Preview upcoming words in the queue."""
    queue_service = QueueService(db)
    result = queue_service.get_queue_browser(user_id, language, limit)
    return {"items": result["words"], "count": len(result["words"])}


@router.get("/queue/browser")
async def get_queue_browser(
    language: str,
    limit: int = Query(default=100, le=500),
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Get queue data for browser UI.

    Returns flat list of upcoming words with sense counts.
    """
    queue_service = QueueService(db)
    result = queue_service.get_queue_browser(user_id, language, limit)

    return {
        "language": language,
        "words": result["words"],
        "total": result["total"],
    }


@router.get("/queue/priority")
async def get_priority_words(
    language: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Get priority words list.

    Returns words added to priority queue with available sense counts.
    Words are returned in FIFO order (oldest first).
    """
    queue_service = QueueService(db)
    words = queue_service.get_priority_words(user_id, language)

    return {
        "language": language,
        "words": words,
        "count": len(words),
    }


@router.post("/queue/priority")
async def add_priority_word(
    priority: PriorityWordAdd,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Add word to priority queue.

    Word must exist in the dictionary.
    """
    queue_service = QueueService(db)
    added = queue_service.add_priority_word(user_id, priority.language, priority.word)

    if not added:
        raise HTTPException(status_code=404, detail="Word not found in dictionary")

    return {"added": True, "word": priority.word}


@router.delete("/queue/priority/{word}")
async def remove_priority_word(
    word: str,
    language: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Remove word from priority queue."""
    queue_service = QueueService(db)
    removed = queue_service.remove_priority_word(user_id, language, word)

    if not removed:
        raise HTTPException(status_code=404, detail="Word not in priority queue")

    return {"removed": True, "word": word}


@router.get("/queue/{language}/{word}")
async def get_word_detail(
    language: str,
    word: str,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Get word details with all senses and their statuses.

    Returns word data including IPA, audio URL, and all senses with status
    (available, skipped, or has_card).
    """
    from src.config.languages import get_voice_id, get_default_region
    from src.media.audio import get_word_audio_url
    import os
    import json

    dict_service = DictionaryService(db)

    # Check if word exists in dictionary
    entry = dict_service.get_entry(language, word)
    if not entry:
        raise HTTPException(status_code=404, detail="Word not found in dictionary")

    # Get user's region preference for IPA selection
    with db.cursor() as cur:
        cur.execute(
            "SELECT pronunciation_region, elevenlabs_voice_id FROM user_language_preferences WHERE user_id = %s AND language = %s",
            (user_id, language)
        )
        prefs = cur.fetchone()

    region = prefs[0] if prefs else get_default_region(language)
    user_voice_id = prefs[1] if prefs and prefs[1] else None

    # Get IPA based on region
    ipa = dict_service.get_ipa(language, word, region) or ""

    # Get voice_id for audio URL (user preference or default)
    voice_id = user_voice_id or get_voice_id(language, region)

    # Build audio URL
    r2_public_url = os.environ.get("R2_PUBLIC_URL", "")
    audio_url = get_word_audio_url(r2_public_url, language, voice_id, word) if r2_public_url and voice_id else None

    # Check if entire word is skipped
    with db.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM skipped WHERE user_id = %s AND language = %s AND word = %s AND sense_id IS NULL",
            (user_id, language, word)
        )
        word_skipped = cur.fetchone()

    # Get skipped sense IDs for this word
    skipped_senses = set()
    with db.cursor() as cur:
        cur.execute(
            "SELECT sense_id FROM skipped WHERE user_id = %s AND language = %s AND word = %s AND sense_id IS NOT NULL",
            (user_id, language, word)
        )
        rows = cur.fetchall()
    for row in rows:
        skipped_senses.add(row[0])

    # Get user's card sense IDs for this word
    card_senses = set()
    with db.cursor() as cur:
        cur.execute(
            "SELECT sense_id FROM cards WHERE user_id = %s AND language = %s AND word = %s AND deleted_at IS NULL",
            (user_id, language, word)
        )
        rows = cur.fetchall()
    for row in rows:
        card_senses.add(row[0])

    # Get senses from dictionary_senses
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT id, translations, example, example_english, type, primary_translation
            FROM dictionary_senses
            WHERE language = %s AND word = %s
            """,
            (language, word)
        )
        sense_rows = cur.fetchall()

    # Get cached definitions from sense_definitions
    sense_definitions = {}
    sense_ids = [row[0] for row in sense_rows]
    if sense_ids:
        placeholders = ",".join("%s" for _ in sense_ids)
        with db.cursor() as cur:
            cur.execute(
                f"SELECT sense_id, definition FROM sense_definitions WHERE sense_id IN ({placeholders})",
                sense_ids
            )
            def_rows = cur.fetchall()
        for row in def_rows:
            sense_definitions[row[0]] = row[1]

    # Build senses list with status
    senses = []
    for row in sense_rows:
        sense_id = row[0]
        translations_json = row[1]
        example = row[2]
        primary_translation = row[5]

        # Parse translations
        try:
            translations = json.loads(translations_json) if translations_json else []
        except json.JSONDecodeError:
            translations = []

        # Apply query-time translation filtering
        translations = filter_translations(translations, language, source_word=word)

        # Skip senses where all translations were filtered out
        if not translations:
            continue

        # Determine meaning (primary_translation or first translation)
        meaning = primary_translation or translations[0]

        # Determine status
        if word_skipped:
            status = "skipped"
        elif sense_id in card_senses:
            status = "has_card"
        elif sense_id in skipped_senses:
            status = "skipped"
        else:
            status = "available"

        senses.append({
            "id": str(sense_id),
            "meaning": meaning,
            "translations": translations,  # Include full translations array
            "definition": sense_definitions.get(sense_id),
            "example": example,
            "status": status,
        })

    return {
        "word": word,
        "ipa": ipa,
        "audio_url": audio_url,
        "senses": senses,
    }
