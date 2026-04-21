"""
Review service - business logic for review operations.

All SQL and data manipulation lives here. Routes handle HTTP concerns only.
"""

import os
from datetime import datetime, timezone

from psycopg2.extras import RealDictCursor

from src.card.models import Card, get_card_status
from src.config.languages import LANGUAGES, get_voice_id, get_default_region
from src.media.audio import get_word_audio_url, get_sentence_audio_url
from src.srs.scheduler import schedule_review

from .models import ReviewResult, DeckStats, SessionCard, ReviewSession


# R2 public URL for audio files
R2_PUBLIC_URL = os.environ.get("R2_PUBLIC_URL", "")


def get_deck_name(language: str) -> str:
    """Compute deck display name from language code."""
    return LANGUAGES.get(language, {}).get("default_deck_name", f"{language.upper()} Vocabulary")


class ReviewService:
    """Service for review operations."""

    def __init__(self, db):
        self.db = db

    def submit_review(self, card_id: int, user_id: str, rating: int) -> ReviewResult | None:
        """
        Submit a review for a card.

        Args:
            card_id: Card ID to review
            user_id: User ID (for access control)
            rating: Review rating (1=Again, 2=Hard, 3=Good)

        Returns:
            ReviewResult if successful, None if card not found

        Raises:
            ValueError: If card is not ready for review or rating is invalid
        """
        # Get current card state
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM cards WHERE id = %s AND user_id = %s AND deleted_at IS NULL",
                (card_id, user_id)
            )
            card = cur.fetchone()

        if not card:
            return None

        card = dict(card)

        # Card must have image to be reviewed
        if not card.get("image_url"):
            raise ValueError("Card is not ready for review (pending)")

        # Validate rating
        if rating not in [1, 2, 3]:
            raise ValueError("Rating must be 1, 2, or 3")

        # Calculate new schedule using SRS algorithm
        result = schedule_review(
            learning_step=card.get("learning_step"),
            current_ease=card.get("ease_factor", 2.5),
            current_interval=card.get("interval_days", 0),
            rating=rating,
        )

        # Update streak
        new_streak = card.get("streak", 0) + 1 if rating == 3 else 0

        # Update card
        with self.db.cursor() as cur:
            cur.execute(
                """
                UPDATE cards SET
                    learning_step = %s,
                    interval_days = %s,
                    ease_factor = %s,
                    next_review_at = %s,
                    streak = %s,
                    updated_at = %s
                WHERE id = %s
                """,
                (
                    result.learning_step,
                    result.interval_days,
                    result.ease_factor,
                    result.next_review_at.isoformat(),
                    new_streak,
                    datetime.now(timezone.utc).isoformat(),
                    card_id
                )
            )

            # Record review history
            cur.execute(
                """
                INSERT INTO reviews (card_id, user_id, rating, interval_days, ease_factor)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (card_id, user_id, rating, result.interval_days, result.ease_factor)
            )

        self.db.commit()

        return ReviewResult(
            card_id=card_id,
            new_interval_days=result.interval_days,
            new_ease_factor=result.ease_factor,
            next_review_at=result.next_review_at.isoformat(),
            streak=new_streak,
        )

    def get_due_cards(self, deck_id: int, user_id: str) -> list[Card]:
        """
        Get all cards due for review in a deck.

        Args:
            deck_id: Deck ID
            user_id: User ID (for access control)

        Returns:
            List of cards due for review, ordered by next_review_at
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT * FROM cards
                WHERE deck_id = %s AND user_id = %s
                  AND deleted_at IS NULL
                  AND image_url IS NOT NULL
                  AND next_review_at IS NOT NULL
                  AND next_review_at <= NOW()
                ORDER BY next_review_at ASC
                """,
                (deck_id, user_id)
            )
            rows = cur.fetchall()

        cards = []
        for row in rows:
            card = Card.from_row(dict(row))
            cards.append(card)

        return cards

    def get_next_card(self, deck_id: int, user_id: str) -> Card | None:
        """
        Get the next card due for review.

        Args:
            deck_id: Deck ID
            user_id: User ID (for access control)

        Returns:
            Next due card, or None if no cards due
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT * FROM cards
                WHERE deck_id = %s AND user_id = %s
                  AND deleted_at IS NULL
                  AND image_url IS NOT NULL
                  AND next_review_at IS NOT NULL
                  AND next_review_at <= NOW()
                ORDER BY next_review_at ASC
                LIMIT 1
                """,
                (deck_id, user_id)
            )
            row = cur.fetchone()

        if not row:
            return None

        return Card.from_row(dict(row))

    def get_review_session(
        self,
        deck_id: int,
        user_id: str,
        limit: int = 50,
    ) -> ReviewSession | None:
        """
        Get review session data with all due cards and enriched data.

        Returns cards in review order (learning cards first by next_review_at,
        then review cards by next_review_at).

        Each card includes enriched data:
        - IPA pronunciation (based on user's region preference)
        - Monolingual definition (from sense_definitions)
        - Example sentence English translation
        - Audio URLs for word and sentence

        Args:
            deck_id: Deck ID
            user_id: User ID (for access control)
            limit: Maximum number of cards to return

        Returns:
            ReviewSession with deck info and cards, or None if deck not found
        """
        # Get deck info
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, language FROM decks WHERE id = %s AND user_id = %s AND deleted_at IS NULL",
                (deck_id, user_id)
            )
            deck = cur.fetchone()

        if not deck:
            return None

        language = deck["language"]

        # Get user's language preferences for IPA region and voice
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT pronunciation_region, voice_gender, elevenlabs_voice_id
                FROM user_language_preferences
                WHERE user_id = %s AND language = %s
                """,
                (user_id, language)
            )
            prefs = cur.fetchone()

        # Determine IPA column based on region preference
        region = (prefs["pronunciation_region"] if prefs and prefs["pronunciation_region"] else None) or get_default_region(language)
        lang_config = LANGUAGES.get(language, {})
        ipa_column = lang_config.get("regions", {}).get(region, {}).get("ipa_column", "ipa_south_america")

        # Determine voice for audio URLs
        voice_gender = (prefs["voice_gender"] if prefs and prefs["voice_gender"] else None) or "male"
        voice_id = (prefs["elevenlabs_voice_id"] if prefs and prefs["elevenlabs_voice_id"] else None) or get_voice_id(language, region, voice_gender)

        r2_public_url = os.environ.get("R2_PUBLIC_URL", "")

        # Get all due cards with enriched data
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT
                    c.*,
                    dw.{ipa_column} as ipa,
                    sd.definition as monolingual_definition,
                    se.sentence as enriched_example,
                    se.sentence_en as example_english,
                    ds.translations as sense_translations,
                    ds.type as sense_type,
                    ds.gender as sense_gender
                FROM cards c
                -- Enrichment is REQUIRED for review (INNER JOIN)
                JOIN sense_definitions sd ON sd.sense_id = c.sense_id
                JOIN sense_examples se ON se.sense_id = c.sense_id
                -- Optional data sources (LEFT JOIN)
                LEFT JOIN dictionary_words dw ON dw.language = c.language AND dw.word = c.word
                LEFT JOIN dictionary_senses ds ON ds.id = c.sense_id
                WHERE c.deck_id = %s AND c.user_id = %s
                  AND c.deleted_at IS NULL
                  AND c.image_url IS NOT NULL
                  AND c.next_review_at IS NOT NULL
                  AND c.next_review_at <= NOW()
                ORDER BY
                  CASE WHEN c.learning_step IS NOT NULL THEN 0 ELSE 1 END,
                  c.next_review_at ASC
                LIMIT %s
                """,
                (deck_id, user_id, limit)
            )
            rows = cur.fetchall()

        cards = []
        for row in rows:
            row_dict = dict(row)
            card = SessionCard.from_row(row_dict)

            # Example comes from sense_examples (the source of truth)
            example = row_dict.get("enriched_example")

            # Compute audio URLs
            if voice_id and r2_public_url:
                card.audio_word_url = get_word_audio_url(r2_public_url, language, voice_id, card.word)
                if example:
                    card.audio_sentence_url = get_sentence_audio_url(r2_public_url, language, voice_id, example)

            # Set example field for the response
            if example:
                card.example = example

            cards.append(card)

        # Get total due count (may exceed limit) - must have enrichment
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT COUNT(*) as count FROM cards c
                JOIN sense_definitions sd ON sd.sense_id = c.sense_id
                JOIN sense_examples se ON se.sense_id = c.sense_id
                WHERE c.deck_id = %s AND c.user_id = %s
                  AND c.deleted_at IS NULL
                  AND c.image_url IS NOT NULL
                  AND c.next_review_at IS NOT NULL
                  AND c.next_review_at <= NOW()
                """,
                (deck_id, user_id)
            )
            total_due = cur.fetchone()["count"]

        return ReviewSession(
            deck_id=deck_id,
            deck_name=get_deck_name(language),
            language=language,
            cards=cards,
            count=len(cards),
            total_due=total_due,
        )

    def get_stats(self, deck_id: int, user_id: str) -> DeckStats | None:
        """
        Get review statistics for a deck.

        Args:
            deck_id: Deck ID
            user_id: User ID (for access control)

        Returns:
            DeckStats with card counts by status, or None if deck not found
        """
        # Verify deck belongs to user
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM decks WHERE id = %s AND user_id = %s",
                (deck_id, user_id)
            )
            deck = cur.fetchone()

        if not deck:
            return None

        # Count cards by status (only cards with enrichment are reviewable)
        # Cards missing enrichment are "failed" and excluded from these counts
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN c.image_url IS NULL THEN 1 ELSE 0 END) as pending,
                    SUM(CASE WHEN c.image_url IS NOT NULL AND c.learning_step IS NOT NULL THEN 1 ELSE 0 END) as learning,
                    SUM(CASE WHEN c.learning_step IS NULL AND c.interval_days < 21 THEN 1 ELSE 0 END) as active,
                    SUM(CASE WHEN c.learning_step IS NULL AND c.interval_days >= 21 THEN 1 ELSE 0 END) as mature
                FROM cards c
                JOIN sense_definitions sd ON sd.sense_id = c.sense_id
                JOIN sense_examples se ON se.sense_id = c.sense_id
                WHERE c.deck_id = %s AND c.user_id = %s AND c.deleted_at IS NULL
                """,
                (deck_id, user_id)
            )
            stats = cur.fetchone()

        # Count due cards (must have enrichment to be reviewable)
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT COUNT(*) as count FROM cards c
                JOIN sense_definitions sd ON sd.sense_id = c.sense_id
                JOIN sense_examples se ON se.sense_id = c.sense_id
                WHERE c.deck_id = %s AND c.user_id = %s
                  AND c.deleted_at IS NULL
                  AND c.image_url IS NOT NULL
                  AND c.next_review_at IS NOT NULL
                  AND c.next_review_at <= NOW()
                """,
                (deck_id, user_id)
            )
            due_count = cur.fetchone()["count"]

        return DeckStats(
            total_cards=stats["total"] or 0,
            pending=stats["pending"] or 0,
            learning=stats["learning"] or 0,
            active=stats["active"] or 0,
            mature=stats["mature"] or 0,
            due_count=due_count,
        )

    def deck_exists(self, deck_id: int, user_id: str) -> bool:
        """
        Check if a deck exists and belongs to the user.

        Args:
            deck_id: Deck ID
            user_id: User ID

        Returns:
            True if deck exists and belongs to user
        """
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM decks WHERE id = %s AND user_id = %s",
                (deck_id, user_id)
            )
            deck = cur.fetchone()
        return deck is not None
