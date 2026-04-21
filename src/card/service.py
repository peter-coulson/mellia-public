"""
Card service - business logic for card operations.

All SQL and data manipulation lives here. Routes handle HTTP concerns only.
"""

import logging
import os
from datetime import datetime, timezone

from psycopg2.extras import RealDictCursor

from src.config.languages import get_default_voice_id, get_default_region
from src.media.audio import get_word_audio_url
from src.dictionary.service import DictionaryService

from .models import (
    Card,
    CardFilters,
    CardList,
    DeleteResult,
    RestoreResult,
    STATUS_FILTERS,
    SPECIAL_STATUS_FILTERS,
    get_card_status,
)


logger = logging.getLogger(__name__)

# R2 public URL for audio files
R2_PUBLIC_URL = os.environ.get("R2_PUBLIC_URL", "")


class CardService:
    """Service for card CRUD operations."""

    def __init__(self, db):
        self.db = db

    def get_card(self, card_id: int, user_id: str, include_deleted: bool = False) -> Card | None:
        """
        Get a card by ID for a specific user.

        Args:
            card_id: Card ID to look up
            user_id: User ID (for access control)
            include_deleted: If True, also returns deleted cards

        Returns:
            Card if found and owned by user, None otherwise
        """
        deleted_clause = "" if include_deleted else "AND c.deleted_at IS NULL"
        query = f"""
            SELECT c.*, ds.translations, ds.type
            FROM cards c
            JOIN dictionary_senses ds ON ds.id = c.sense_id
            WHERE c.id = %s AND c.user_id = %s {deleted_clause}
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (card_id, user_id))
            row = cur.fetchone()
        if not row:
            return None

        card = Card.from_row(dict(row))
        self._add_audio_url(card)
        self._add_ipa(card)
        return card

    def create_card(
        self,
        user_id: str,
        deck_id: int,
        language: str,
        word: str,
        sense_id: int,
        prompt: str,
        image_style: str = "ghibli",
    ) -> Card:
        """
        Create a new card.

        Does NOT verify deck ownership - caller should verify first.
        Does NOT trigger enrichment or create job - use CardPipeline for that.

        Note: translations and type come from dictionary_senses via sense_id.

        Args:
            user_id: User ID
            deck_id: Deck ID
            language: Language code
            word: The word
            sense_id: Dictionary sense ID (required - source of truth for translations, type)
            prompt: Image generation prompt
            image_style: Image style (default 'ghibli')

        Returns:
            The created card
        """
        with self.db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO cards (
                    user_id, deck_id, language, word, sense_id,
                    prompt, image_style,
                    learning_step, ease_factor, interval_days
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 2.5, 0)
                RETURNING id
                """,
                (user_id, deck_id, language, word, sense_id, prompt, image_style)
            )
            result = cur.fetchone()
        card_id = result[0] if result else None
        self.db.commit()

        return self.get_card(card_id, user_id)

    def update_card(
        self,
        card_id: int,
        user_id: str,
        prompt: str | None = None,
        image_style: str | None = None,
    ) -> Card | None:
        """
        Update a card.

        Args:
            card_id: Card ID to update
            user_id: User ID (for access control)
            prompt: New prompt (optional)
            image_style: New image style (optional)

        Returns:
            Updated card if found and owned by user, None otherwise
        """
        # Verify card exists
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM cards WHERE id = %s AND user_id = %s",
                (card_id, user_id)
            )
            existing = cur.fetchone()

        if not existing:
            return None

        update_fields = []
        params = []

        if prompt is not None:
            update_fields.append("prompt = %s")
            params.append(prompt)

        if image_style is not None:
            update_fields.append("image_style = %s")
            params.append(image_style)

        if update_fields:
            update_fields.append("updated_at = %s")
            params.append(datetime.now(timezone.utc).isoformat())
            params.append(card_id)

            with self.db.cursor() as cur:
                cur.execute(
                    f"UPDATE cards SET {', '.join(update_fields)} WHERE id = %s",
                    params
                )
            self.db.commit()

        return self.get_card(card_id, user_id)

    def delete_card(self, card_id: int, user_id: str) -> DeleteResult | None:
        """
        Soft delete a card.

        Args:
            card_id: Card ID to delete
            user_id: User ID (for access control)

        Returns:
            DeleteResult if successful, None if card not found or already deleted
        """
        # Verify card exists and is not already deleted
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, deleted_at FROM cards WHERE id = %s AND user_id = %s",
                (card_id, user_id)
            )
            card = cur.fetchone()

        if not card:
            return None

        if card["deleted_at"] is not None:
            # Already deleted
            return None

        deleted_at = datetime.now(timezone.utc).isoformat()
        with self.db.cursor() as cur:
            cur.execute(
                "UPDATE cards SET deleted_at = %s WHERE id = %s",
                (deleted_at, card_id)
            )
        self.db.commit()

        return DeleteResult(deleted=True, deleted_at=deleted_at)

    def restore_card(self, card_id: int, user_id: str) -> RestoreResult | None:
        """
        Restore a deleted card.

        Only allowed if the card's deck is NOT deleted.
        If the deck is deleted, user must restore the deck first.

        Args:
            card_id: Card ID to restore
            user_id: User ID (for access control)

        Returns:
            RestoreResult if successful
            None if card not found or deck is deleted
        """
        # Get deleted card with deck info
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT c.id, c.deleted_at, d.id as deck_id, d.deleted_at as deck_deleted_at
                FROM cards c
                JOIN decks d ON d.id = c.deck_id
                WHERE c.id = %s AND c.user_id = %s AND c.deleted_at IS NOT NULL
                """,
                (card_id, user_id)
            )
            card = cur.fetchone()

        if not card:
            return None

        if card["deck_deleted_at"] is not None:
            # Deck is deleted - cannot restore card
            return None

        # Restore the card
        with self.db.cursor() as cur:
            cur.execute(
                "UPDATE cards SET deleted_at = NULL WHERE id = %s",
                (card_id,)
            )
        self.db.commit()

        return RestoreResult(restored=True, card_id=card_id)

    def permanently_delete_card(self, card_id: int, user_id: str) -> bool:
        """
        Permanently delete a card (no recovery).

        Only works on already soft-deleted cards.

        Args:
            card_id: Card ID to permanently delete
            user_id: User ID (for access control)

        Returns:
            True if card was found and deleted, False otherwise
        """
        # Verify it's a deleted card
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM cards WHERE id = %s AND user_id = %s AND deleted_at IS NOT NULL",
                (card_id, user_id)
            )
            card = cur.fetchone()

        if not card:
            return False

        with self.db.cursor() as cur:
            cur.execute("DELETE FROM cards WHERE id = %s", (card_id,))
        self.db.commit()

        return True

    def list_cards(
        self,
        user_id: str,
        filters: CardFilters | None = None,
    ) -> CardList:
        """
        List cards for a user with optional filters.

        Args:
            user_id: User ID
            filters: Optional filters for deck, language, status, pagination

        Returns:
            CardList with paginated results
        """
        if filters is None:
            filters = CardFilters()

        # Handle "failed" status filter specially - requires join with jobs
        if filters.status == "failed":
            return self._list_failed_cards(user_id, filters)

        query = """
            SELECT c.*, ds.translations, ds.type
            FROM cards c
            JOIN dictionary_senses ds ON ds.id = c.sense_id
            WHERE c.user_id = %s AND c.deleted_at IS NULL
        """
        params: list = [user_id]

        if filters.deck_id is not None:
            query += " AND c.deck_id = %s"
            params.append(filters.deck_id)

        if filters.language is not None:
            query += " AND c.language = %s"
            params.append(filters.language)

        if filters.status and filters.status in STATUS_FILTERS:
            # Prefix with c. for cards table columns
            status_filter = STATUS_FILTERS[filters.status].replace("image_url", "c.image_url").replace("learning_step", "c.learning_step").replace("interval_days", "c.interval_days")
            query += f" AND {status_filter}"

        # Get total count before pagination
        count_query = query.replace("SELECT c.*, ds.translations, ds.type", "SELECT COUNT(*)")
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(count_query, params)
            total = cur.fetchone()["count"]

        query += " ORDER BY c.created_at DESC LIMIT %s OFFSET %s"
        params.extend([filters.limit, filters.offset])

        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

        cards = []
        for row in rows:
            card = Card.from_row(dict(row))
            self._add_audio_url(card)
            self._add_ipa(card)
            cards.append(card)

        return CardList(
            cards=cards,
            count=len(cards),
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    def _list_failed_cards(
        self,
        user_id: str,
        filters: CardFilters,
    ) -> CardList:
        """
        List cards that are in a failed state and need attention.

        A card is "failed" if ANY of these conditions are true:
        1. Image generation failed: image_url IS NULL AND latest image job failed
        2. Enrichment missing: image_url IS NOT NULL (has image) BUT missing
           definition or example sentence (required for review)

        Args:
            user_id: User ID
            filters: Filters for deck, language, pagination

        Returns:
            CardList with failed cards
        """
        query = """
            SELECT c.*, ds.translations, ds.type
            FROM cards c
            JOIN dictionary_senses ds ON ds.id = c.sense_id
            LEFT JOIN sense_definitions sd ON sd.sense_id = c.sense_id
            LEFT JOIN sense_examples se ON se.sense_id = c.sense_id
            WHERE c.user_id = %s AND c.deleted_at IS NULL
              AND (
                -- Case 1: Image generation failed
                (c.image_url IS NULL AND EXISTS (
                  SELECT 1 FROM jobs j
                  WHERE j.card_id = c.id
                    AND j.job_type IN ('image', 'all')
                    AND j.status = 'failed'
                    AND j.created_at = (
                      SELECT MAX(j2.created_at) FROM jobs j2
                      WHERE j2.card_id = c.id AND j2.job_type IN ('image', 'all')
                    )
                ))
                OR
                -- Case 2: Has image but missing enrichment (can't be reviewed)
                (c.image_url IS NOT NULL AND (sd.sense_id IS NULL OR se.sense_id IS NULL))
              )
        """
        params: list = [user_id]

        if filters.deck_id is not None:
            query += " AND c.deck_id = %s"
            params.append(filters.deck_id)

        if filters.language is not None:
            query += " AND c.language = %s"
            params.append(filters.language)

        # Get total count before pagination
        count_query = query.replace("SELECT c.*, ds.translations, ds.type", "SELECT COUNT(*)")
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(count_query, params)
            total = cur.fetchone()["count"]

        query += " ORDER BY c.created_at DESC LIMIT %s OFFSET %s"
        params.extend([filters.limit, filters.offset])

        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

        cards = []
        for row in rows:
            card = Card.from_row(dict(row))
            self._add_audio_url(card)
            self._add_ipa(card)
            cards.append(card)

        return CardList(
            cards=cards,
            count=len(cards),
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    def list_deck_cards(
        self,
        deck_id: int,
        user_id: str,
        status: str | None = None,
    ) -> list[Card]:
        """
        List cards in a deck, optionally filtered by status.

        Does NOT verify deck ownership - caller should verify first.

        Args:
            deck_id: Deck ID
            user_id: User ID
            status: Optional status filter

        Returns:
            List of cards in the deck
        """
        query = """
            SELECT c.*, ds.translations, ds.type
            FROM cards c
            JOIN dictionary_senses ds ON ds.id = c.sense_id
            WHERE c.deck_id = %s AND c.user_id = %s AND c.deleted_at IS NULL
        """
        params = [deck_id, user_id]

        if status and status in STATUS_FILTERS:
            status_filter = STATUS_FILTERS[status].replace("image_url", "c.image_url").replace("learning_step", "c.learning_step").replace("interval_days", "c.interval_days")
            query += f" AND {status_filter}"

        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

        cards = []
        for row in rows:
            card = Card.from_row(dict(row))
            self._add_audio_url(card)
            self._add_ipa(card)
            cards.append(card)

        return cards

    def list_deleted_cards(self, user_id: str) -> list[Card]:
        """
        List individually deleted cards (from active decks).

        Cards whose decks are also deleted are NOT included here -
        they should be shown under the deleted deck.

        Args:
            user_id: User ID

        Returns:
            List of deleted cards from active decks
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT c.*, ds.translations, ds.type, d.language as deck_language
                FROM cards c
                JOIN dictionary_senses ds ON ds.id = c.sense_id
                JOIN decks d ON d.id = c.deck_id
                WHERE c.user_id = %s
                  AND c.deleted_at IS NOT NULL
                  AND d.deleted_at IS NULL
                ORDER BY c.deleted_at DESC
                """,
                (user_id,)
            )
            rows = cur.fetchall()

        cards = []
        for row in rows:
            card = Card.from_row(dict(row))
            self._add_audio_url(card)
            self._add_ipa(card)
            cards.append(card)

        return cards

    def _add_audio_url(self, card: Card) -> None:
        """Add computed audio_url to card."""
        if not R2_PUBLIC_URL:
            return

        if not card.language or not card.word:
            return

        # Get user's voice preference or default
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT elevenlabs_voice_id FROM user_language_preferences WHERE user_id = %s AND language = %s",
                (card.user_id, card.language)
            )
            pref = cur.fetchone()

        voice_id = (pref["elevenlabs_voice_id"] if pref else None) or get_default_voice_id(card.language)
        if voice_id:
            card.audio_url = get_word_audio_url(R2_PUBLIC_URL, card.language, voice_id, card.word)

    def _add_ipa(self, card: Card) -> None:
        """Add IPA pronunciation to card based on user's region preference."""
        if not card.language or not card.word:
            return

        # Get user's region preference
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT pronunciation_region FROM user_language_preferences WHERE user_id = %s AND language = %s",
                (card.user_id, card.language)
            )
            pref = cur.fetchone()

        region = (pref["pronunciation_region"] if pref else None) or get_default_region(card.language)
        if region:
            dict_service = DictionaryService(self.db)
            card.ipa = dict_service.get_ipa(card.language, card.word, region)
