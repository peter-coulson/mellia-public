"""
Deck service - business logic for deck operations.

All SQL and data manipulation lives here. Routes handle HTTP concerns only.
"""

from datetime import datetime, timezone

from psycopg2.extras import RealDictCursor

from src.config.languages import LANGUAGES

from .models import (
    Deck,
    DeckWithCardCount,
    DeleteResult,
    EmptyTrashResult,
    RestoreResult,
)


def get_deck_name(language: str) -> str:
    """Compute deck display name from language code."""
    return LANGUAGES.get(language, {}).get("default_deck_name", f"{language.upper()} Vocabulary")


class DeckService:
    """Service for deck CRUD operations."""

    def __init__(self, db):
        self.db = db

    def get_deck(self, deck_id: int, user_id: str) -> Deck | None:
        """Get a deck by ID for a specific user."""
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM decks WHERE id = %s AND user_id = %s",
                (deck_id, user_id)
            )
            row = cur.fetchone()
        if not row:
            return None
        return Deck(**dict(row))

    def list_decks(self, user_id: str) -> list[Deck]:
        """List user's active decks (excludes deleted)."""
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM decks WHERE user_id = %s AND deleted_at IS NULL",
                (user_id,)
            )
            rows = cur.fetchall()
        return [Deck(**dict(row)) for row in rows]

    def get_existing_deck_for_language(
        self, user_id: str, language: str
    ) -> tuple[Deck | None, bool]:
        """
        Check if user has a deck for this language.

        Returns:
            Tuple of (deck or None, is_deleted bool).
            If no deck exists, returns (None, False).
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM decks WHERE user_id = %s AND language = %s",
                (user_id, language)
            )
            row = cur.fetchone()
        if not row:
            return None, False
        deck = Deck(**dict(row))
        is_deleted = deck.deleted_at is not None
        return deck, is_deleted

    def create_deck(self, user_id: str, language: str, name: str | None) -> Deck:
        """
        Create a new deck.

        Does NOT check for existing decks - caller should check first.
        """
        with self.db.cursor() as cur:
            cur.execute(
                "INSERT INTO decks (user_id, language, name) VALUES (%s, %s, %s) RETURNING id",
                (user_id, language, name)
            )
            result = cur.fetchone()
        deck_id = result[0] if result else None
        self.db.commit()

        # Fetch the created deck
        return self.get_deck(deck_id, user_id)

    def delete_deck(self, deck_id: int, user_id: str) -> DeleteResult | None:
        """
        Soft delete a deck and all its cards.

        Returns:
            DeleteResult if successful, None if deck not found or already deleted.
        """
        # Verify deck exists and belongs to user
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, deleted_at FROM decks WHERE id = %s AND user_id = %s",
                (deck_id, user_id)
            )
            deck = cur.fetchone()

        if not deck:
            return None

        if deck["deleted_at"] is not None:
            # Already deleted - return None to indicate invalid operation
            return None

        # Use same timestamp for deck and all its cards (for cascade restore)
        deleted_at = datetime.now(timezone.utc).isoformat()

        # Soft delete the deck
        with self.db.cursor() as cur:
            cur.execute(
                "UPDATE decks SET deleted_at = %s WHERE id = %s",
                (deleted_at, deck_id)
            )

            # Soft delete all non-deleted cards in the deck (same timestamp for cascade restore)
            cur.execute(
                "UPDATE cards SET deleted_at = %s WHERE deck_id = %s AND deleted_at IS NULL",
                (deleted_at, deck_id)
            )

        self.db.commit()

        return DeleteResult(deleted=True, deleted_at=deleted_at)

    def restore_deck(self, deck_id: int, user_id: str) -> RestoreResult | None:
        """
        Restore a deleted deck and all cards deleted with it.

        Only restores cards that were deleted at the same time as the deck
        (same deleted_at timestamp).

        Returns:
            RestoreResult if successful, None if deleted deck not found.
        """
        # Get deleted deck
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, deleted_at FROM decks WHERE id = %s AND user_id = %s AND deleted_at IS NOT NULL",
                (deck_id, user_id)
            )
            deck = cur.fetchone()

        if not deck:
            return None

        deck_deleted_at = deck["deleted_at"]

        # Restore the deck
        with self.db.cursor() as cur:
            cur.execute(
                "UPDATE decks SET deleted_at = NULL WHERE id = %s",
                (deck_id,)
            )

            # Restore cards that were deleted with the deck (same timestamp)
            cur.execute(
                "UPDATE cards SET deleted_at = NULL WHERE deck_id = %s AND deleted_at = %s",
                (deck_id, deck_deleted_at)
            )
            cards_restored = cur.rowcount

        self.db.commit()

        return RestoreResult(
            restored=True,
            deck_id=deck_id,
            cards_restored=cards_restored,
        )

    def get_deleted_decks(self, user_id: str) -> list[DeckWithCardCount]:
        """
        List all deleted decks with their card counts.

        Card count includes only cards deleted at the same time as the deck.
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT d.*, COUNT(c.id) as card_count
                FROM decks d
                LEFT JOIN cards c ON c.deck_id = d.id AND c.deleted_at = d.deleted_at
                WHERE d.user_id = %s AND d.deleted_at IS NOT NULL
                GROUP BY d.id
                ORDER BY d.deleted_at DESC
                """,
                (user_id,)
            )
            rows = cur.fetchall()

        return [DeckWithCardCount(**dict(row)) for row in rows]

    def permanently_delete_deck(self, deck_id: int, user_id: str) -> bool:
        """
        Permanently delete a deck and all its cards (no recovery).

        Only works on already soft-deleted decks.

        Returns:
            True if deck was found and deleted, False if not found.
        """
        # Verify it's a deleted deck
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM decks WHERE id = %s AND user_id = %s AND deleted_at IS NOT NULL",
                (deck_id, user_id)
            )
            deck = cur.fetchone()

        if not deck:
            return False

        # Hard delete (CASCADE will delete cards)
        with self.db.cursor() as cur:
            cur.execute("DELETE FROM decks WHERE id = %s", (deck_id,))
        self.db.commit()

        return True

    def empty_trash(self, user_id: str) -> EmptyTrashResult:
        """
        Permanently delete all deleted decks and individually deleted cards.

        Returns:
            EmptyTrashResult with counts of deleted items.
        """
        with self.db.cursor() as cur:
            # Delete all deleted decks (CASCADE will delete their cards)
            cur.execute(
                "DELETE FROM decks WHERE user_id = %s AND deleted_at IS NOT NULL",
                (user_id,)
            )
            decks_deleted = cur.rowcount

            # Delete individually deleted cards (from active decks)
            cur.execute(
                "DELETE FROM cards WHERE user_id = %s AND deleted_at IS NOT NULL",
                (user_id,)
            )
            cards_deleted = cur.rowcount

        self.db.commit()

        return EmptyTrashResult(
            emptied=True,
            decks_deleted=decks_deleted,
            cards_deleted=cards_deleted,
        )
