"""
Deck CRUD and soft delete/restore endpoints.
"""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from psycopg2.extras import RealDictCursor

from src.api.dependencies import get_current_user, get_db
from src.api.models import DeckCreate
from src.config.languages import LANGUAGES
from src.deck.service import DeckService, get_deck_name
from src.card.service import CardService
from src.card.models import get_card_status
from src.jobs.queue import JobStatus


router = APIRouter(prefix="/api", tags=["decks"])


@router.post("/decks")
async def create_deck(
    deck: DeckCreate,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Create a new deck."""
    if deck.language not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {deck.language}")

    service = DeckService(db)

    # Check if user already has a deck for this language
    existing, is_deleted = service.get_existing_deck_for_language(user_id, deck.language)

    if existing:
        if not is_deleted:
            raise HTTPException(
                status_code=400,
                detail=f"You already have a {LANGUAGES[deck.language]['name']} deck"
            )
        else:
            # Soft-deleted deck exists
            raise HTTPException(
                status_code=400,
                detail=f"A deleted {LANGUAGES[deck.language]['name']} deck exists. Restore it from Recently Deleted."
            )

    created_deck = service.create_deck(user_id, deck.language, deck.name)

    # Use custom name if provided, otherwise compute default
    name = created_deck.name if created_deck.name else get_deck_name(deck.language)
    return {"id": created_deck.id, "language": created_deck.language, "name": name}


@router.get("/decks")
async def list_decks(
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """List user's active decks (excludes deleted)."""
    service = DeckService(db)
    decks = service.list_decks(user_id)

    result = []
    for deck in decks:
        deck_dict = asdict(deck)
        # Use stored name if present, otherwise compute default
        if not deck_dict.get("name"):
            deck_dict["name"] = get_deck_name(deck.language)
        result.append(deck_dict)

    return {"decks": result}


@router.get("/decks/{deck_id}/generation-status")
async def get_deck_generation_status(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get counts of cards by generation status for a deck.

    Returns counts of ready, generating, and failed cards.
    Failed cards include details for retry purposes.
    """
    service = DeckService(db)
    deck = service.get_deck(deck_id, user_id)

    if not deck or deck.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Deck not found")

    # Query for cards and their job status + enrichment status
    # A card is:
    # - ready: image_url IS NOT NULL AND has enrichment (definition + example)
    # - generating: image_url IS NULL AND has pending/processing job
    # - failed: image_url IS NULL AND latest job is failed, OR
    #           image_url IS NOT NULL BUT missing enrichment
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            WITH card_jobs AS (
                SELECT
                    c.id as card_id,
                    c.word,
                    c.sense_id,
                    c.image_url,
                    j.status as job_status,
                    j.error as job_error,
                    ROW_NUMBER() OVER (PARTITION BY c.id ORDER BY j.created_at DESC) as rn
                FROM cards c
                LEFT JOIN jobs j ON j.card_id = c.id AND j.job_type IN ('image', 'all')
                WHERE c.deck_id = %s AND c.user_id = %s AND c.deleted_at IS NULL
            )
            SELECT
                cj.card_id,
                cj.word,
                cj.image_url,
                cj.job_status,
                cj.job_error,
                CASE WHEN sd.sense_id IS NOT NULL THEN 1 ELSE 0 END as has_definition,
                CASE WHEN se.sense_id IS NOT NULL THEN 1 ELSE 0 END as has_example
            FROM card_jobs cj
            LEFT JOIN sense_definitions sd ON sd.sense_id = cj.sense_id
            LEFT JOIN sense_examples se ON se.sense_id = cj.sense_id
            WHERE cj.rn = 1 OR cj.rn IS NULL
            """,
            (deck_id, user_id)
        )
        result = cur.fetchall()

    ready = 0
    generating = 0
    failed = 0
    failed_cards = []

    for row in result:
        has_image = row["image_url"] is not None
        has_enrichment = row["has_definition"] and row["has_example"]

        if has_image and has_enrichment:
            ready += 1
        elif not has_image and row["job_status"] in (JobStatus.PENDING.value, JobStatus.PROCESSING.value):
            generating += 1
        else:
            # Failed: no image with failed job, OR has image but missing enrichment
            failed += 1
            if has_image and not has_enrichment:
                error = "Missing definition or example"
            else:
                error = row["job_error"] or "Generation failed"
            failed_cards.append({
                "id": row["card_id"],
                "word": row["word"],
                "error": error,
            })

    return {
        "ready": ready,
        "generating": generating,
        "failed": failed,
        "failed_cards": failed_cards,
    }


@router.delete("/decks/{deck_id}")
async def delete_deck(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Soft delete a deck and all its cards.

    Cards are marked with the same deleted_at timestamp as the deck,
    allowing them to be restored together when the deck is restored.
    """
    service = DeckService(db)

    # First check if deck exists at all
    deck = service.get_deck(deck_id, user_id)
    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")

    if deck.deleted_at is not None:
        raise HTTPException(status_code=400, detail="Deck is already deleted")

    result = service.delete_deck(deck_id, user_id)
    return asdict(result)


@router.get("/deleted")
async def list_deleted_items(
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    List all deleted decks and cards.

    Cards belonging to deleted decks are grouped under those decks.
    Cards deleted individually (from active decks) are listed separately.
    """
    deck_service = DeckService(db)
    card_service = CardService(db)

    # Get deleted decks via service
    deleted_decks = deck_service.get_deleted_decks(user_id)

    decks = []
    for deck in deleted_decks:
        deck_dict = asdict(deck)
        # Use stored name if present, otherwise compute default
        if not deck_dict.get("name"):
            deck_dict["name"] = get_deck_name(deck.language)
        decks.append(deck_dict)

    # Get individually deleted cards (cards whose deck is NOT deleted)
    individual_cards = card_service.list_deleted_cards(user_id)

    cards = []
    for card in individual_cards:
        card_dict = asdict(card)
        card_dict["deck_name"] = get_deck_name(card.language)
        cards.append(card_dict)

    return {
        "decks": decks,
        "cards": cards,
        "deck_count": len(decks),
        "card_count": len(cards),
    }


@router.post("/deleted/decks/{deck_id}/restore")
async def restore_deck(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Restore a deleted deck and all cards deleted with it.

    Only restores cards that were deleted at the same time as the deck
    (same deleted_at timestamp). Cards deleted individually before the
    deck was deleted remain deleted.
    """
    service = DeckService(db)
    result = service.restore_deck(deck_id, user_id)

    if not result:
        raise HTTPException(status_code=404, detail="Deleted deck not found")

    return asdict(result)


@router.post("/deleted/cards/{card_id}/restore")
async def restore_card(
    card_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Restore a deleted card.

    Only allowed if the card's deck is NOT deleted.
    If the deck is deleted, user must restore the deck first.
    """
    service = CardService(db)
    result = service.restore_card(card_id, user_id)

    if not result:
        # Could be not found or deck is deleted
        # Check if card exists
        card = service.get_card(card_id, user_id, include_deleted=True)
        if not card:
            raise HTTPException(status_code=404, detail="Deleted card not found")
        else:
            raise HTTPException(
                status_code=400,
                detail="Cannot restore card: its deck is deleted. Restore the deck first."
            )

    return asdict(result)


@router.delete("/deleted/decks/{deck_id}/permanent")
async def permanently_delete_deck(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Permanently delete a deck and all its cards (no recovery)."""
    service = DeckService(db)
    success = service.permanently_delete_deck(deck_id, user_id)

    if not success:
        raise HTTPException(status_code=404, detail="Deleted deck not found")

    return {"permanently_deleted": True, "deck_id": deck_id}


@router.delete("/deleted/cards/{card_id}/permanent")
async def permanently_delete_card(
    card_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Permanently delete a card (no recovery)."""
    service = CardService(db)
    success = service.permanently_delete_card(card_id, user_id)

    if not success:
        raise HTTPException(status_code=404, detail="Deleted card not found")

    return {"permanently_deleted": True, "card_id": card_id}


@router.delete("/deleted/empty-trash")
async def empty_trash(
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Permanently delete all deleted items (empty trash)."""
    service = DeckService(db)
    result = service.empty_trash(user_id)
    return asdict(result)
