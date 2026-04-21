"""
Media Generation Service

Orchestrates image and audio generation for flashcards.
Coordinates between providers (Runware, ElevenLabs) and storage (R2).

Key features:
- Generates images from card prompts
- Generates audio for words and sentences (shared across cards)
- Checks for existing audio before generating (deduplication)
- Updates card with URLs on success, error fields on failure

Note: Concurrency is now managed at the queue level via RQ worker counts.
The audio queue is limited to 2 workers for ElevenLabs rate limits.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Protocol

import httpx
from psycopg2.extras import RealDictCursor

from src.providers import RunwareProvider, ElevenLabsProvider
from src.storage.r2 import R2Client
from src.media.audio import get_audio_key, normalize_word
from src.config.languages import get_default_voice_id


logger = logging.getLogger(__name__)


class StorageProtocol(Protocol):
    """Protocol for storage operations."""

    async def upload_bytes(self, data: bytes, key: str, content_type: str) -> str: ...
    async def exists(self, key: str) -> bool: ...
    def get_public_url(self, key: str) -> str: ...


class ImageProviderProtocol(Protocol):
    """Protocol for image generation."""

    async def generate(
        self,
        prompt: str,
        *,
        style: str = "ghibli",
    ) -> "GeneratedImageProtocol": ...


class GeneratedImageProtocol(Protocol):
    """Protocol for generated image result."""

    image_url: str


class TTSProviderProtocol(Protocol):
    """Protocol for text-to-speech."""

    async def synthesize(
        self,
        text: str,
        voice_id: str,
        *,
        language_code: str | None = None,
        is_sentence: bool = False,
    ) -> "GeneratedAudioProtocol": ...


class GeneratedAudioProtocol(Protocol):
    """Protocol for generated audio result."""

    audio_bytes: bytes
    content_type: str


@dataclass
class MediaGeneratorConfig:
    """Configuration for media generator."""

    default_image_style: str = "ghibli"


class MediaGenerator:
    """
    Orchestrates media generation for flashcards.

    Coordinates:
    - RunwareProvider for AI image generation
    - ElevenLabsProvider for text-to-speech
    - R2Client for cloud storage

    Usage:
        generator = MediaGenerator(
            image_provider=RunwareProvider(),
            tts_provider=ElevenLabsProvider(),
            storage=R2Client(),
            conn=db_connection,
        )
        await generator.process_card(card_id=123)
    """

    def __init__(
        self,
        image_provider: ImageProviderProtocol,
        tts_provider: TTSProviderProtocol,
        storage: StorageProtocol,
        conn,
        config: MediaGeneratorConfig | None = None,
    ):
        """
        Initialize media generator.

        Args:
            image_provider: Provider for image generation (e.g., RunwareProvider)
            tts_provider: Provider for TTS (e.g., ElevenLabsProvider)
            storage: Storage client (e.g., R2Client)
            conn: PostgreSQL database connection (psycopg2)
            config: Optional configuration
        """
        self.image_provider = image_provider
        self.tts_provider = tts_provider
        self.storage = storage
        self.conn = conn
        self.config = config or MediaGeneratorConfig()
        self._http_client: httpx.AsyncClient | None = None

    async def _get_http_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client for downloading images."""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client

    async def close(self) -> None:
        """Close HTTP client."""
        if self._http_client is not None:
            await self._http_client.aclose()
            self._http_client = None

    async def generate_image(
        self,
        card_id: int,
        prompt: str,
        style: str | None = None,
    ) -> str:
        """
        Generate and store an image for a card.

        Args:
            card_id: Card ID for storage key
            prompt: Image generation prompt
            style: Image style code from config (e.g., ghibli, simpsons, rick_morty, marvel_comic)

        Returns:
            Public URL of the stored image
        """
        style = style or self.config.default_image_style

        # Generate image
        result = await self.image_provider.generate(prompt, style=style)

        # Download image from temporary URL
        http_client = await self._get_http_client()
        response = await http_client.get(result.image_url)
        response.raise_for_status()
        image_bytes = response.content

        # Determine content type from response or default to PNG
        content_type = response.headers.get("content-type", "image/png")

        # Store in R2
        key = f"images/{card_id}.png"
        url = await self.storage.upload_bytes(image_bytes, key, content_type)

        logger.info(f"Generated image for card {card_id}: {url}")
        return url

    async def generate_audio(
        self,
        word: str,
        language: str,
        voice_id: str | None = None,
    ) -> str:
        """
        Generate and store audio for a word.

        Audio files are shared across cards - checks R2 for existing
        audio before generating new audio.

        Args:
            word: Word to synthesize
            language: Language code (e.g., 'es', 'de')
            voice_id: ElevenLabs voice ID (uses default for language if not provided)

        Returns:
            Public URL of the audio file
        """
        # Use default voice for language if not specified
        if voice_id is None:
            voice_id = get_default_voice_id(language)
            if voice_id is None:
                raise ValueError(f"No default voice for language: {language}")

        # Build storage key
        key = get_audio_key(language, voice_id, word, is_sentence=False)

        # Check if audio already exists
        if await self.storage.exists(key):
            url = self.storage.get_public_url(key)
            logger.info(f"Audio already exists for '{word}': {url}")
            return url

        # Generate new audio (concurrency managed at RQ worker level)
        result = await self.tts_provider.synthesize(
            text=word,
            voice_id=voice_id,
            language_code=language,
            is_sentence=False,
        )

        # Store in R2
        url = await self.storage.upload_bytes(
            result.audio_bytes,
            key,
            result.content_type,
        )

        logger.info(f"Generated audio for '{word}': {url}")
        return url

    async def generate_sentence_audio(
        self,
        sentence: str,
        language: str,
        voice_id: str,
    ) -> str:
        """
        Generate and store audio for a sentence.

        Sentence audio files are shared across cards - checks R2 for existing
        audio before generating new audio.

        Args:
            sentence: Sentence to synthesize
            language: Language code (e.g., 'es', 'de')
            voice_id: ElevenLabs voice ID

        Returns:
            Public URL of the audio file
        """
        # Build storage key
        key = get_audio_key(language, voice_id, sentence, is_sentence=True)

        # Check if audio already exists
        if await self.storage.exists(key):
            url = self.storage.get_public_url(key)
            logger.info(f"Sentence audio already exists: {url}")
            return url

        # Generate new audio (concurrency managed at RQ worker level)
        result = await self.tts_provider.synthesize(
            text=sentence,
            voice_id=voice_id,
            language_code=language,
            is_sentence=True,
        )

        # Store in R2
        url = await self.storage.upload_bytes(
            result.audio_bytes,
            key,
            result.content_type,
        )

        logger.info(f"Generated sentence audio: {url}")
        return url

    async def generate_audio_for_voice(
        self,
        word: str,
        sentence: str | None,
        language: str,
        voice_id: str,
    ) -> tuple[str, str | None]:
        """
        Generate word + sentence audio for a specific voice.

        Args:
            word: Word to synthesize
            sentence: Example sentence (optional)
            language: Language code
            voice_id: ElevenLabs voice ID

        Returns:
            Tuple of (voice_id, error_message or None)
        """
        try:
            # Generate word audio
            await self.generate_audio(word, language, voice_id)

            # Generate sentence audio if available
            if sentence:
                await self.generate_sentence_audio(sentence, language, voice_id)

            return (voice_id, None)
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Audio generation failed for voice {voice_id}: {error_msg}")
            return (voice_id, error_msg)

    async def generate_audio_for_voices(
        self,
        word: str,
        sentence: str | None,
        language: str,
        voice_ids: list[str],
    ) -> list[tuple[str, str | None]]:
        """
        Generate word + sentence audio for multiple voices in parallel.

        Args:
            word: Word to synthesize
            sentence: Example sentence (optional)
            language: Language code
            voice_ids: List of ElevenLabs voice IDs

        Returns:
            List of (voice_id, error_message or None) tuples
        """
        tasks = [
            self.generate_audio_for_voice(word, sentence, language, voice_id)
            for voice_id in voice_ids
        ]
        return await asyncio.gather(*tasks)

    def _get_card(self, card_id: int) -> dict | None:
        """Fetch card data from database.

        Example sentence comes from sense_examples (the source of truth).
        """
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT c.id, c.word, c.language, c.prompt, c.image_style,
                       c.image_url,
                       se.sentence as example,
                       ulp.elevenlabs_voice_id
                FROM cards c
                LEFT JOIN sense_examples se ON se.sense_id = c.sense_id
                LEFT JOIN user_language_preferences ulp
                    ON c.user_id = ulp.user_id AND c.language = ulp.language
                WHERE c.id = %s
                """,
                (card_id,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return dict(row)

    def _update_card_image(self, card_id: int, image_url: str) -> None:
        """Update card with image URL.

        Also sets next_review_at to now so the card becomes immediately
        due for its first review.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE cards
                SET image_url = %s,
                    next_review_at = COALESCE(next_review_at, NOW()),
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (image_url, card_id),
            )
        self.conn.commit()

    async def process_card(
        self,
        card_id: int,
        generate_image: bool = True,
        generate_audio: bool = True,
        voice_ids: list[str] | None = None,
    ) -> None:
        """
        Full media generation workflow for a card.

        Generates image and audio in parallel. On success, updates card with
        image_url. On failure, exceptions propagate to the caller (job worker)
        which records errors in the jobs table.

        Args:
            card_id: Card ID to process
            generate_image: Whether to generate image
            generate_audio: Whether to generate audio
            voice_ids: Specific voice IDs to generate audio for.
                       If None, uses user's preferred voice from preferences.

        Raises:
            ValueError: If card not found
            Exception: If media generation fails (propagates to job system)
        """
        card = self._get_card(card_id)
        if card is None:
            raise ValueError(f"Card not found: {card_id}")

        # Build list of parallel tasks
        tasks = []

        # Image generation task
        if generate_image and card["image_url"] is None:
            tasks.append(self._generate_image_task(card_id, card))

        # Audio generation task(s)
        if generate_audio:
            # Determine which voices to generate
            if voice_ids is None:
                # Use user's preferred voice
                user_voice = card.get("elevenlabs_voice_id") or get_default_voice_id(card["language"])
                voice_ids = [user_voice] if user_voice else []

            if voice_ids:
                tasks.append(self._generate_audio_task(card_id, card, voice_ids))

        # Execute all tasks in parallel
        # Errors propagate to caller (job worker) which records them in jobs table
        if tasks:
            await asyncio.gather(*tasks)

    async def _generate_image_task(self, card_id: int, card: dict) -> str:
        """Generate image for a card and update database."""
        image_url = await self.generate_image(
            card_id=card_id,
            prompt=card["prompt"],
            style=card["image_style"],
        )
        self._update_card_image(card_id, image_url)
        return image_url

    async def _generate_audio_task(
        self,
        card_id: int,
        card: dict,
        voice_ids: list[str],
    ) -> list[tuple[str, str | None]]:
        """Generate audio for specified voices."""
        results = await self.generate_audio_for_voices(
            word=card["word"],
            sentence=card.get("example"),
            language=card["language"],
            voice_ids=voice_ids,
        )

        # Check if any voice succeeded
        errors = [r[1] for r in results if r[1] is not None]
        if len(errors) == len(results):
            # All voices failed - propagate to job system
            raise Exception("; ".join(errors))

        return results


    async def regenerate_sentence_audio(
        self,
        card_id: int,
        new_sentence: str,
        language: str,
        voice_ids: list[str],
        old_sentence: str | None = None,
    ) -> dict:
        """
        Regenerate sentence audio for a card.

        This handles the full workflow:
        1. Delete old sentence audio if sentence changed (for all voices)
        2. Generate new sentence audio for all voices (skipping existing)

        Args:
            card_id: Card ID (for logging)
            new_sentence: The new/correct sentence to generate audio for
            language: Language code
            voice_ids: All voice IDs to generate for
            old_sentence: Previous sentence to delete audio for (if different)

        Returns:
            Dict with results: {generated: [...], skipped: [...], deleted: [...], errors: [...]}
        """
        results = {
            "generated": [],
            "skipped": [],
            "deleted": [],
            "errors": [],
        }

        # Step 1: Delete old sentence audio if sentence changed
        if old_sentence and old_sentence != new_sentence:
            for voice_id in voice_ids:
                old_key = get_audio_key(language, voice_id, old_sentence, is_sentence=True)
                try:
                    if await self.storage.exists(old_key):
                        await self.storage.delete(old_key)
                        results["deleted"].append({"voice_id": voice_id, "key": old_key})
                        logger.info(f"Deleted old sentence audio: {old_key}")
                except Exception as e:
                    logger.warning(f"Failed to delete old audio {old_key}: {e}")
                    # Don't fail the whole operation for delete errors

        # Step 2: Generate new sentence audio for each voice
        for voice_id in voice_ids:
            new_key = get_audio_key(language, voice_id, new_sentence, is_sentence=True)
            try:
                # Check if audio already exists
                if await self.storage.exists(new_key):
                    results["skipped"].append({"voice_id": voice_id, "key": new_key})
                    logger.info(f"Sentence audio already exists: {new_key}")
                    continue

                # Generate new audio (concurrency managed at RQ worker level)
                audio_result = await self.tts_provider.synthesize(
                    text=new_sentence,
                    voice_id=voice_id,
                    language_code=language,
                    is_sentence=True,
                )

                await self.storage.upload_bytes(
                    audio_result.audio_bytes,
                    new_key,
                    audio_result.content_type,
                )
                results["generated"].append({"voice_id": voice_id, "key": new_key})
                logger.info(f"Generated sentence audio: {new_key}")

            except Exception as e:
                error_msg = str(e)
                results["errors"].append({"voice_id": voice_id, "error": error_msg})
                logger.error(f"Failed to generate sentence audio for voice {voice_id}: {error_msg}")

        return results


async def create_media_generator(conn) -> MediaGenerator:
    """
    Factory function to create MediaGenerator with default providers.

    Args:
        conn: PostgreSQL database connection (psycopg2)

    Returns:
        Configured MediaGenerator instance
    """
    return MediaGenerator(
        image_provider=RunwareProvider(),
        tts_provider=ElevenLabsProvider(),
        storage=R2Client(),
        conn=conn,
    )
