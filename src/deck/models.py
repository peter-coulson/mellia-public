"""
Deck domain models.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Deck:
    """A vocabulary deck for a specific language."""
    id: int
    user_id: str
    language: str
    name: str | None
    created_at: datetime
    deleted_at: datetime | None = None


@dataclass
class DeckWithCardCount(Deck):
    """Deck with count of associated cards (for deleted items view)."""
    card_count: int = 0


@dataclass
class DeleteResult:
    """Result of soft-deleting a deck."""
    deleted: bool
    deleted_at: str


@dataclass
class RestoreResult:
    """Result of restoring a deleted deck."""
    restored: bool
    deck_id: int
    cards_restored: int


@dataclass
class EmptyTrashResult:
    """Result of emptying trash (permanently deleting all deleted items)."""
    emptied: bool
    decks_deleted: int
    cards_deleted: int
