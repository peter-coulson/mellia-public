"""
Card domain models and status computation.

Card status is always computed from card fields - no status column stored.
This ensures status is always consistent with actual card state.

Statuses:
- pending: image_url IS NULL (media generating or failed)
- learning: image_url IS NOT NULL AND learning_step IS NOT NULL
- active: learning_step IS NULL AND interval_days < 21
- mature: learning_step IS NULL AND interval_days >= 21
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


# =============================================================================
# Status Computation (moved from src/queue/status.py)
# =============================================================================

MATURE_THRESHOLD_DAYS = 21

CardStatus = Literal["pending", "learning", "active", "mature"]


# SQL WHERE clause fragments for filtering by computed status
STATUS_FILTERS = {
    "pending": "image_url IS NULL",
    "learning": "image_url IS NOT NULL AND learning_step IS NOT NULL",
    "active": "learning_step IS NULL AND interval_days < 21",
    "mature": "learning_step IS NULL AND interval_days >= 21",
}

# Special status filters that require additional joins or subqueries
# These are handled separately in the service layer
SPECIAL_STATUS_FILTERS = {"failed"}


def get_card_status(
    image_url: str | None,
    learning_step: int | None,
    interval_days: int,
) -> CardStatus:
    """
    Compute status from card fields. No status column needed.

    Args:
        image_url: URL of card image (None = pending)
        learning_step: Current learning step (None = graduated)
        interval_days: Current review interval in days

    Returns:
        Card status: 'pending', 'learning', 'active', or 'mature'

    Examples:
        >>> get_card_status(None, 0, 0)
        'pending'
        >>> get_card_status('https://...', 0, 0)
        'learning'
        >>> get_card_status('https://...', None, 5)
        'active'
        >>> get_card_status('https://...', None, 30)
        'mature'
    """
    if image_url is None:
        return "pending"
    if learning_step is not None:
        return "learning"
    if interval_days >= MATURE_THRESHOLD_DAYS:
        return "mature"
    return "active"


def get_card_status_from_row(row: dict) -> CardStatus:
    """
    Compute status from a database row dict.

    Convenience function for working with sqlite3.Row or dict results.
    """
    return get_card_status(
        image_url=row.get("image_url"),
        learning_step=row.get("learning_step"),
        interval_days=row.get("interval_days", 0),
    )


def get_status_filter_sql(status: CardStatus) -> str:
    """
    Get SQL WHERE clause fragment for filtering by status.

    Args:
        status: One of 'pending', 'learning', 'active', 'mature'

    Returns:
        SQL fragment like "image_url IS NULL"

    Raises:
        ValueError: If status is not recognized
    """
    if status not in STATUS_FILTERS:
        raise ValueError(f"Unknown status: {status}. Must be one of: {list(STATUS_FILTERS.keys())}")
    return STATUS_FILTERS[status]


@dataclass
class CardStatusCounts:
    """Counts of cards by status."""
    pending: int = 0
    learning: int = 0
    active: int = 0
    mature: int = 0

    @property
    def total(self) -> int:
        return self.pending + self.learning + self.active + self.mature


def get_status_counts_sql() -> str:
    """
    Get SQL query for counting cards by status.

    Returns a query that outputs:
        pending_count, learning_count, active_count, mature_count
    """
    return """
        SELECT
            SUM(CASE WHEN image_url IS NULL THEN 1 ELSE 0 END) as pending,
            SUM(CASE WHEN image_url IS NOT NULL AND learning_step IS NOT NULL THEN 1 ELSE 0 END) as learning,
            SUM(CASE WHEN learning_step IS NULL AND interval_days < 21 THEN 1 ELSE 0 END) as active,
            SUM(CASE WHEN learning_step IS NULL AND interval_days >= 21 THEN 1 ELSE 0 END) as mature
        FROM cards
        WHERE user_id = ? AND deck_id = ?
    """


# =============================================================================
# Card Dataclasses
# =============================================================================

@dataclass
class Card:
    """A vocabulary flashcard.

    Note: translations and type come from dictionary_senses via sense_id join.
    They are not stored on the card itself.
    """
    id: int
    user_id: str
    deck_id: int
    language: str
    word: str
    sense_id: int
    prompt: str | None
    image_style: str | None
    image_url: str | None
    learning_step: int | None
    ease_factor: float
    interval_days: int
    next_review_at: datetime | None
    streak: int
    created_at: datetime
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    # Computed fields (not stored in DB)
    status: CardStatus | None = None
    audio_url: str | None = None
    ipa: str | None = None

    # Joined fields (from dictionary_senses)
    translations: str | None = None  # JSON array from dictionary_senses
    type: str | None = None  # Part of speech from dictionary_senses

    @classmethod
    def from_row(cls, row: dict) -> "Card":
        """Create Card from database row dict."""
        card = cls(
            id=row["id"],
            user_id=row["user_id"],
            deck_id=row["deck_id"],
            language=row["language"],
            word=row["word"],
            sense_id=row["sense_id"],
            prompt=row.get("prompt"),
            image_style=row.get("image_style"),
            image_url=row.get("image_url"),
            learning_step=row.get("learning_step"),
            ease_factor=row.get("ease_factor", 2.5),
            interval_days=row.get("interval_days", 0),
            next_review_at=row.get("next_review_at"),
            streak=row.get("streak", 0),
            created_at=row["created_at"],
            updated_at=row.get("updated_at"),
            deleted_at=row.get("deleted_at"),
            # Joined fields (may be populated if query includes join)
            translations=row.get("translations"),
            type=row.get("type"),
        )
        # Compute status
        card.status = get_card_status(
            card.image_url,
            card.learning_step,
            card.interval_days,
        )
        return card


@dataclass
class CardFilters:
    """Filters for listing cards."""
    deck_id: int | None = None
    language: str | None = None
    status: CardStatus | None = None
    limit: int = 50
    offset: int = 0


@dataclass
class CardList:
    """Paginated list of cards."""
    cards: list[Card]
    count: int
    total: int
    limit: int
    offset: int

    @property
    def has_more(self) -> bool:
        return self.offset + self.limit < self.total


@dataclass
class DeleteResult:
    """Result of soft-deleting a card."""
    deleted: bool
    deleted_at: str


@dataclass
class RestoreResult:
    """Result of restoring a deleted card."""
    restored: bool
    card_id: int


@dataclass
class PipelineResult:
    """Result of card creation pipeline."""
    card_id: int
    job_id: int
    status: str = "pending"
