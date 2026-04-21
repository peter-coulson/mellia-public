"""
Card creation pipeline - orchestrates multi-step card creation flows.

The pipeline makes the flow readable in one place:
1. Validation (deck exists, belongs to user)
2. Card creation
3. Queue image job (no dependencies, starts immediately)
4. Run enrichment synchronously (~500ms, populates example sentence)
5. Queue audio jobs (after enrichment, needs sentence)

Takes services as dependencies (dependency injection).
"""

import logging

from psycopg2.extras import RealDictCursor

from src.deck.service import DeckService
from src.dictionary.service import DictionaryService
from src.jobs.queue import JobQueue
from src.config.languages import get_all_voice_ids, get_default_voice_id
from src.config.translation_filters import filter_translations

from .models import PipelineResult
from .service import CardService


logger = logging.getLogger(__name__)


class CardCreationError(Exception):
    """Error during card creation pipeline."""
    pass


class DeckNotFoundError(CardCreationError):
    """Deck not found or doesn't belong to user."""
    pass


class CardPipeline:
    """
    Orchestrates: validation -> card creation -> enrichment -> job queue.

    Usage:
        pipeline = CardPipeline(db)
        result = pipeline.create_card_with_job(user_id, request)
    """

    def __init__(
        self,
        db,
        deck_service: DeckService | None = None,
        card_service: CardService | None = None,
        dictionary_service: DictionaryService | None = None,
        job_queue: JobQueue | None = None,
    ):
        """
        Initialize the pipeline with services.

        Services are optional - if not provided, they're created with the db connection.
        This allows for dependency injection in tests.
        """
        self.db = db
        self.deck_service = deck_service or DeckService(db)
        self.card_service = card_service or CardService(db)
        self.dictionary_service = dictionary_service or DictionaryService(db)
        self.job_queue = job_queue or JobQueue(db)

    def create_card_with_job(
        self,
        user_id: str,
        deck_id: int,
        word: str,
        sense_id: int,
        prompt: str,
        image_style: str = "ghibli",
        trigger_enrichment: bool = True,
    ) -> PipelineResult:
        """
        Create a card with job queuing and optional enrichment.

        This is the main entry point for creating a card through the full pipeline.
        Translations and type come from dictionary_senses via sense_id.

        Flow:
        1. Create card in DB
        2. Queue image job (starts immediately, no dependencies)
        3. Run enrichment synchronously (~500ms, populates example sentence)
        4. Queue audio jobs (after enrichment so sentence exists)

        Jobs queued:
        - 1 image job (queued first, runs in parallel with enrichment)
        - N audio jobs (one per voice, user's voice with high priority)

        Args:
            user_id: User ID
            deck_id: Deck ID
            word: The word
            sense_id: Dictionary sense ID (required - source of truth for translations, type)
            prompt: Image generation prompt
            image_style: Image style
            trigger_enrichment: Whether to trigger LLM enrichment

        Returns:
            PipelineResult with card_id and job_id (image job ID)

        Raises:
            DeckNotFoundError: If deck doesn't exist or doesn't belong to user
        """
        from src.jobs.rq_client import enqueue_image_job, enqueue_audio_job

        # Step 1: Validate deck exists and belongs to user
        deck = self.deck_service.get_deck(deck_id, user_id)
        if not deck:
            raise DeckNotFoundError(f"Deck {deck_id} not found for user {user_id}")

        if deck.deleted_at is not None:
            raise DeckNotFoundError(f"Deck {deck_id} is deleted")

        language = deck.language

        # Step 2: Create the card
        card = self.card_service.create_card(
            user_id=user_id,
            deck_id=deck_id,
            language=language,
            word=word,
            sense_id=sense_id,
            prompt=prompt,
            image_style=image_style,
        )

        # Step 3: Queue image job IMMEDIATELY (no dependency on enrichment)
        image_job_id = self.job_queue.create_job(card.id, "image")
        enqueue_image_job(image_job_id, card.id)
        logger.info(f"Queued image job {image_job_id} for card {card.id}")

        # Step 4: Run enrichment synchronously (fast with Gemini, ~500ms)
        # Must complete BEFORE audio jobs so the example sentence exists
        if trigger_enrichment:
            try:
                from src.enrichment.service import enrich_sense, get_model

                # Get sense data for enrichment
                sense_groups = self.dictionary_service.get_sense_groups(language, word)
                sense_data = None
                for sg in sense_groups:
                    if sg.sense_id == sense_id:
                        sense_data = sg
                        break

                if sense_data:
                    model = get_model()
                    filtered_translations = filter_translations(
                        sense_data.translations, language, source_word=word
                    )
                    enrich_sense(
                        db=self.db,
                        sense_id=sense_id,
                        language=language,
                        word=word,
                        translations=filtered_translations,
                        sense_type=sense_data.type or "",
                        model=model,
                    )
                    logger.info(f"Enrichment completed for sense {sense_id}")
            except Exception as e:
                logger.warning(f"Enrichment failed for sense {sense_id}: {e}")
                # Don't raise - card creation should succeed even without enrichment

        # Step 5: Queue audio jobs AFTER enrichment (needs sentence)
        user_voice_id = self._get_user_voice_id(user_id, language)
        all_voice_ids = get_all_voice_ids(language)

        # User's voice first (high priority - front of queue)
        if user_voice_id:
            audio_job_id = self.job_queue.create_job(
                card.id, "audio", params={"voice_id": user_voice_id}
            )
            enqueue_audio_job(audio_job_id, card.id, user_voice_id, priority="high")
            logger.info(f"Queued audio job {audio_job_id} for user voice {user_voice_id} (high priority)")

        # Other voices (low priority)
        for voice_id in all_voice_ids:
            if voice_id != user_voice_id:
                audio_job_id = self.job_queue.create_job(
                    card.id, "audio", params={"voice_id": voice_id}
                )
                enqueue_audio_job(audio_job_id, card.id, voice_id, priority="low")
                logger.debug(f"Queued audio job {audio_job_id} for voice {voice_id} (low priority)")

        return PipelineResult(
            card_id=card.id,
            job_id=image_job_id,  # Return image job ID for compatibility
            status="pending",
        )

    def _get_user_voice_id(self, user_id: str, language: str) -> str | None:
        """Get user's preferred voice ID for a language."""
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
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
