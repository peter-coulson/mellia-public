"""
Card CRUD endpoints.
"""

from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg2.extras import RealDictCursor
import psycopg2

from src.api.dependencies import get_current_user, get_db, check_rate_limit_card_creation
from src.api.models import CardCreate, CardUpdate
from src.card.service import CardService
from src.card.pipeline import CardPipeline, DeckNotFoundError
from src.card.models import CardFilters
from src.card.status import compute_card_elements_status, compute_card_elements_status_fast
from src.data.rate_limiting import RateLimiter
from src.deck.service import DeckService
from src.jobs.queue import JobQueue
from src.media.generator import create_media_generator
from src.config.languages import get_all_voice_ids, get_default_voice_id
from src.storage.r2 import R2Client


router = APIRouter(prefix="/api", tags=["cards"])


@router.post("/cards")
async def create_card(
    card: CardCreate,
    user_id: str = Depends(check_rate_limit_card_creation),
    db = Depends(get_db),
):
    """Create a new card.

    Rate limited: 20 cards per hour per user.
    """
    pipeline = CardPipeline(db)

    try:
        result = pipeline.create_card_with_job(
            user_id=user_id,
            deck_id=card.deck_id,
            word=card.word,
            sense_id=card.sense_id,
            prompt=card.prompt,
            image_style=card.image_style,
        )
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")
    except psycopg2.IntegrityError:
        raise HTTPException(status_code=400, detail="Card already exists for this sense")

    # Record rate limit attempt after successful creation
    limiter = RateLimiter(db)
    limiter.record_attempt(user_id, "card_creation")

    return {"id": result.card_id, "job_id": result.job_id, "status": result.status}


@router.get("/cards/{card_id}")
async def get_card(
    card_id: int,
    include_status: bool = Query(default=False),
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get a card by ID.

    Args:
        card_id: Card ID to retrieve
        include_status: If true, includes detailed element status with R2 checks.
                       Use for card detail page. Defaults to false for speed.

    Response includes:
        audio_jobs: Summary of audio generation jobs for this card
            - total: Total number of audio jobs
            - completed: Number of completed jobs
            - pending: Number of pending jobs
            - failed: Number of failed jobs
            - user_voice_ready: True if user's preferred voice is ready
    """
    service = CardService(db)
    card = service.get_card(card_id, user_id)

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    result = asdict(card)

    # Add element status if requested
    if include_status:
        # Detailed mode with R2 checks
        storage = R2Client()
        elements = await compute_card_elements_status(result, db, storage)
        result["elements"] = elements.to_dict()
    else:
        # Fast mode without R2 checks
        elements = compute_card_elements_status_fast(result, db)
        result["elements"] = elements.to_dict()

    # Add audio jobs summary
    job_queue = JobQueue(db)
    user_voice_id = _get_user_voice_id(db, user_id, card.language)
    result["audio_jobs"] = job_queue.get_audio_jobs_summary(card_id, user_voice_id)

    return result


def _get_user_voice_id(db, user_id: str, language: str) -> str | None:
    """Get user's preferred voice ID for a language."""
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT elevenlabs_voice_id FROM user_language_preferences
            WHERE user_id = %s AND language = %s
            """,
            (user_id, language),
        )
        row = cur.fetchone()
    if row and row["elevenlabs_voice_id"]:
        return row["elevenlabs_voice_id"]
    return get_default_voice_id(language)


@router.patch("/cards/{card_id}")
async def update_card(
    card_id: int,
    updates: CardUpdate,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Update a card."""
    service = CardService(db)
    card = service.update_card(
        card_id=card_id,
        user_id=user_id,
        prompt=updates.prompt,
        image_style=updates.image_style,
    )

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    return {"id": card_id, "updated": True}


@router.delete("/cards/{card_id}")
async def delete_card(
    card_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Soft delete a card."""
    service = CardService(db)
    result = service.delete_card(card_id, user_id)

    if not result:
        # Could be not found or already deleted
        # Check if card exists
        card = service.get_card(card_id, user_id, include_deleted=True)
        if not card:
            raise HTTPException(status_code=404, detail="Card not found")
        else:
            raise HTTPException(status_code=400, detail="Card is already deleted")

    return asdict(result)


@router.post("/cards/{card_id}/regenerate-sentence-audio")
async def regenerate_sentence_audio(
    card_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Regenerate sentence audio for a card.

    This will:
    1. Get the example sentence from sense_examples (the source of truth)
    2. Delete old sentence audio if the sentence changed (for all voice types)
    3. Generate new audio for all voice types (skipping any that already exist)
    """
    # Get card with example from sense_examples
    # Note: This query needs sense_examples join, so we keep the SQL here
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                c.id, c.word, c.language, c.sense_id,
                se.sentence as example
            FROM cards c
            LEFT JOIN sense_examples se ON se.sense_id = c.sense_id
            WHERE c.id = %s AND c.user_id = %s AND c.deleted_at IS NULL
            """,
            (card_id, user_id)
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Card not found")

    card = dict(row)
    language = card["language"]
    example = card["example"]

    if not example:
        raise HTTPException(status_code=400, detail="No example sentence available for this card")

    # Get all voice IDs for this language
    voice_ids = get_all_voice_ids(language)
    if not voice_ids:
        raise HTTPException(status_code=400, detail=f"No voices configured for language: {language}")

    # Create media generator and regenerate
    generator = await create_media_generator(db)
    try:
        results = await generator.regenerate_sentence_audio(
            card_id=card_id,
            new_sentence=example,
            language=language,
            voice_ids=voice_ids,
            old_sentence=None,  # No legacy comparison needed
        )
    finally:
        await generator.close()

    return {
        "card_id": card_id,
        "sentence": example,
        "voice_count": len(voice_ids),
        "generated": len(results["generated"]),
        "skipped": len(results["skipped"]),
        "deleted": len(results["deleted"]),
        "errors": results["errors"],
    }


@router.post("/cards/{card_id}/regenerate-enrichment")
async def regenerate_enrichment(
    card_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Regenerate enrichment (definition + example) for a card.

    This will re-run the LLM enrichment process to populate
    sense_definitions and sense_examples for the card's sense_id.
    """
    from src.enrichment.service import enrich_sense, get_model
    from src.dictionary.service import DictionaryService
    from src.config.translation_filters import filter_translations

    # Get card data
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT c.id, c.word, c.language, c.sense_id
            FROM cards c
            WHERE c.id = %s AND c.user_id = %s AND c.deleted_at IS NULL
            """,
            (card_id, user_id)
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Card not found")

    card = dict(row)
    sense_id = card["sense_id"]
    language = card["language"]
    word = card["word"]

    # Get sense data from dictionary
    dict_service = DictionaryService(db)
    sense_groups = dict_service.get_sense_groups(language, word)
    sense_data = None
    for sg in sense_groups:
        if sg.sense_id == sense_id:
            sense_data = sg
            break

    if not sense_data:
        raise HTTPException(status_code=400, detail="Sense not found in dictionary")

    # Delete existing cache entries to force regeneration
    with db.cursor() as cur:
        cur.execute("DELETE FROM sense_definitions WHERE sense_id = %s", (sense_id,))
        cur.execute("DELETE FROM sense_examples WHERE sense_id = %s", (sense_id,))
    db.commit()

    # Run enrichment
    try:
        model = get_model()
        filtered_translations = filter_translations(
            sense_data.translations, language, source_word=word
        )
        result = enrich_sense(
            db=db,
            sense_id=sense_id,
            language=language,
            word=word,
            translations=filtered_translations,
            sense_type=sense_data.type or "",
            model=model,
        )
        return {
            "card_id": card_id,
            "sense_id": sense_id,
            "definition": result.definition if result else None,
            "example": result.example if result else None,
            "success": result is not None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Enrichment failed: {str(e)}")


@router.get("/decks/{deck_id}/cards")
async def list_deck_cards(
    deck_id: int,
    status: Optional[str] = None,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """List cards in a deck, optionally filtered by status."""
    deck_service = DeckService(db)
    deck = deck_service.get_deck(deck_id, user_id)

    if not deck or deck.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Deck not found")

    card_service = CardService(db)
    cards = card_service.list_deck_cards(deck_id, user_id, status)

    return {"cards": [asdict(c) for c in cards], "count": len(cards)}


@router.get("/cards")
async def list_all_cards(
    deck_id: Optional[int] = None,
    status: Optional[str] = None,
    language: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """List all active cards for user, optionally filtered by deck, status, or language."""
    # Verify deck if specified
    if deck_id is not None:
        deck_service = DeckService(db)
        deck = deck_service.get_deck(deck_id, user_id)
        if not deck:
            raise HTTPException(status_code=404, detail="Deck not found")

    service = CardService(db)
    filters = CardFilters(
        deck_id=deck_id,
        language=language,
        status=status,
        limit=limit,
        offset=offset,
    )

    result = service.list_cards(user_id, filters)

    return {
        "cards": [asdict(c) for c in result.cards],
        "count": result.count,
        "total": result.total,
        "limit": result.limit,
        "offset": result.offset,
        "has_more": result.has_more,
    }


# =============================================================================
# Helper functions for card creation with enrichment
# =============================================================================

import logging

logger = logging.getLogger(__name__)


def create_card_with_enrichment(
    db,
    user_id: str,
    deck_id: int,
    word: str,
    sense_id: int,
    prompt: str,
    image_style: str = "ghibli",
) -> int:
    """Create a card and trigger enrichment for its sense.

    This function:
    1. Creates the card in the database
    2. Triggers enrichment for the sense (non-blocking on failure)
    3. Returns the card ID

    Enrichment failures are logged but do NOT block card creation.

    Note: This is a legacy helper function. Prefer using CardPipeline.create_card_with_job()
    for new code.

    Args:
        db: SQLite database connection
        user_id: User ID
        deck_id: Deck ID
        word: The word
        sense_id: Dictionary sense ID (source of truth for translations, type)
        prompt: Image generation prompt
        image_style: Image style (default 'ghibli')

    Returns:
        The created card ID
    """
    pipeline = CardPipeline(db)

    try:
        result = pipeline.create_card_with_job(
            user_id=user_id,
            deck_id=deck_id,
            word=word,
            sense_id=sense_id,
            prompt=prompt,
            image_style=image_style,
            trigger_enrichment=True,
        )
        return result.card_id
    except DeckNotFoundError:
        raise ValueError(f"Deck {deck_id} not found")


def get_card(
    db,
    card_id: int,
    user_id: str,
) -> dict | None:
    """Get a card by ID.

    Note: This is a legacy helper function. Prefer using CardService.get_card()
    for new code.

    Args:
        db: SQLite database connection
        card_id: Card ID
        user_id: User ID (for access control)

    Returns:
        Card dict if found and owned by user, None otherwise
    """
    service = CardService(db)
    card = service.get_card(card_id, user_id, include_deleted=True)
    if not card:
        return None
    return asdict(card)
