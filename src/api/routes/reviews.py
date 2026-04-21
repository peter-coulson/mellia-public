"""
Review submission and statistics endpoints.
"""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.dependencies import get_current_user, get_db
from src.api.models import ReviewSubmit
from src.review.service import ReviewService


router = APIRouter(prefix="/api", tags=["reviews"])


@router.post("/cards/{card_id}/review")
async def submit_review(
    card_id: int,
    review: ReviewSubmit,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Submit a review for a card."""
    service = ReviewService(db)

    try:
        result = service.submit_review(card_id, user_id, review.rating)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not result:
        raise HTTPException(status_code=404, detail="Card not found")

    return asdict(result)


@router.get("/decks/{deck_id}/review/next")
async def get_next_review_card(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get the next card due for review."""
    service = ReviewService(db)

    # Verify deck belongs to user
    if not service.deck_exists(deck_id, user_id):
        raise HTTPException(status_code=404, detail="Deck not found")

    card = service.get_next_card(deck_id, user_id)

    if not card:
        return {"card": None, "message": "No cards due for review"}

    return {"card": asdict(card)}


@router.get("/decks/{deck_id}/review/stats")
async def get_review_stats(
    deck_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get review statistics for a deck."""
    service = ReviewService(db)

    stats = service.get_stats(deck_id, user_id)

    if not stats:
        raise HTTPException(status_code=404, detail="Deck not found")

    return asdict(stats)


@router.get("/decks/{deck_id}/review/session")
async def get_review_session(
    deck_id: int,
    limit: int = Query(default=50, le=100),
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """
    Get review session data: all due cards for the session.

    Returns cards in review order (learning cards first by next_review_at,
    then review cards by next_review_at).

    Each card includes enriched data:
    - IPA pronunciation (based on user's region preference)
    - Monolingual definition (from sense_definitions)
    - Example sentence English translation
    - Audio URLs for word and sentence
    """
    service = ReviewService(db)

    session = service.get_review_session(deck_id, user_id, limit)

    if not session:
        raise HTTPException(status_code=404, detail="Deck not found")

    # Convert to dict for JSON response
    return {
        "deck_id": session.deck_id,
        "deck_name": session.deck_name,
        "language": session.language,
        "cards": [asdict(card) for card in session.cards],
        "count": session.count,
        "total_due": session.total_due,
    }
