"""
Review domain models.

Dataclasses for review operations and deck statistics.
"""

from dataclasses import dataclass
from datetime import datetime

from src.card.models import Card, CardStatus


@dataclass
class ReviewResult:
    """Result of submitting a review."""
    card_id: int
    new_interval_days: int
    new_ease_factor: float
    next_review_at: str  # ISO format string
    streak: int


@dataclass
class DeckStats:
    """Statistics for a deck."""
    total_cards: int
    pending: int
    learning: int
    active: int
    mature: int
    due_count: int


@dataclass
class SessionCard(Card):
    """
    Card with enriched data for review session.

    Extends Card with additional fields populated during session retrieval:
    - ipa: IPA pronunciation based on user's region preference
    - monolingual_definition: Definition from sense_definitions
    - example_english: English translation of example sentence
    - audio_word_url: URL for word pronunciation audio
    - audio_sentence_url: URL for sentence audio
    - sense_translations: Translations from dictionary sense (alias for translations)
    - sense_type: Part of speech from dictionary sense
    - sense_gender: Grammatical gender from dictionary sense (m/f/mf/n/m-p/f-p)
    """
    ipa: str | None = None
    monolingual_definition: str | None = None
    example: str | None = None  # Example sentence in target language
    example_english: str | None = None
    audio_word_url: str | None = None
    audio_sentence_url: str | None = None
    sense_translations: str | None = None
    sense_type: str | None = None
    sense_gender: str | None = None

    @classmethod
    def from_row(cls, row: dict) -> "SessionCard":
        """Create SessionCard from database row dict with enriched fields."""
        from src.card.models import get_card_status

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
            # Joined fields from dictionary_senses
            translations=row.get("sense_translations"),
            type=row.get("type"),
            # Enriched fields from joined tables
            ipa=row.get("ipa"),
            monolingual_definition=row.get("monolingual_definition"),
            example_english=row.get("example_english"),
            sense_translations=row.get("sense_translations"),
            sense_type=row.get("sense_type"),
            sense_gender=row.get("sense_gender"),
        )
        # Compute status
        card.status = get_card_status(
            card.image_url,
            card.learning_step,
            card.interval_days,
        )
        return card


@dataclass
class ReviewSession:
    """Review session data."""
    deck_id: int
    deck_name: str
    language: str
    cards: list[SessionCard]
    count: int
    total_due: int
