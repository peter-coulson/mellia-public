"""
RQ Task Definitions - Atomic job functions executed by RQ workers.

Each task:
1. Claims job in DB (marks 'processing')
2. Performs ONE atomic operation
3. Marks 'completed' or 'failed' in DB

Task types:
- process_image_job: Generate image for a card
- process_audio_job: Generate word+sentence audio for ONE voice

These functions are called by RQ workers, not directly by application code.
"""

# Load .env before any other imports (for RQ worker which doesn't go through main.py)
from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging

from src.data.db import get_connection
from src.jobs.queue import JobQueue


logger = logging.getLogger(__name__)


def process_image_job(*, job_id: int, card_id: int) -> dict:
    """
    RQ task: Generate image for a card.

    Args:
        job_id: Database job ID
        card_id: Card ID to generate image for

    Returns:
        Dict with result status
    """
    logger.info(f"[job:{job_id}] Starting image job for card {card_id}")
    return asyncio.run(_process_image_async(job_id, card_id))


def process_audio_job(*, job_id: int, card_id: int, voice_id: str) -> dict:
    """
    RQ task: Generate word + sentence audio for ONE voice.

    Args:
        job_id: Database job ID
        card_id: Card ID to generate audio for
        voice_id: ElevenLabs voice ID

    Returns:
        Dict with result status
    """
    logger.info(f"[job:{job_id}] Starting audio job for card {card_id}, voice {voice_id}")
    return asyncio.run(_process_audio_async(job_id, card_id, voice_id))


async def _process_image_async(job_id: int, card_id: int) -> dict:
    """Async implementation of image job processing."""
    conn = get_connection()
    job_queue = JobQueue(conn)
    generator = None

    try:
        # Claim the job atomically
        if not job_queue.claim_job(job_id):
            logger.warning(f"[job:{job_id}] Could not claim job (already processing or completed)")
            return {"status": "skipped", "reason": "already_claimed"}

        logger.debug(f"[job:{job_id}] Job claimed, generating image")

        # Create media generator
        from src.media.generator import create_media_generator
        generator = await create_media_generator(conn)

        # Get card data
        card = generator._get_card(card_id)
        if card is None:
            raise ValueError(f"Card not found: {card_id}")

        # Generate image only (skip if already exists)
        if card["image_url"] is None:
            image_url = await generator.generate_image(
                card_id=card_id,
                prompt=card["prompt"],
                style=card["image_style"],
            )
            generator._update_card_image(card_id, image_url)
            logger.info(f"[job:{job_id}] Generated image: {image_url}")
        else:
            logger.info(f"[job:{job_id}] Image already exists, skipping")

        job_queue.complete_job(job_id)
        logger.info(f"[job:{job_id}] Completed successfully")
        return {"status": "completed", "job_id": job_id, "card_id": card_id}

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[job:{job_id}] Failed: {error_msg}", exc_info=True)
        job_queue.fail_job(job_id, error_msg)
        return {"status": "failed", "job_id": job_id, "error": error_msg}

    finally:
        if generator is not None:
            await generator.close()
        conn.close()


async def _process_audio_async(job_id: int, card_id: int, voice_id: str) -> dict:
    """Async implementation of audio job processing."""
    conn = get_connection()
    job_queue = JobQueue(conn)
    generator = None

    try:
        # Claim the job atomically
        if not job_queue.claim_job(job_id):
            logger.warning(f"[job:{job_id}] Could not claim job (already processing or completed)")
            return {"status": "skipped", "reason": "already_claimed"}

        logger.debug(f"[job:{job_id}] Job claimed, generating audio for voice {voice_id}")

        # Create media generator
        from src.media.generator import create_media_generator
        generator = await create_media_generator(conn)

        # Get card data
        card = generator._get_card(card_id)
        if card is None:
            raise ValueError(f"Card not found: {card_id}")

        # Generate word + sentence audio for this voice
        voice_result, error = await generator.generate_audio_for_voice(
            word=card["word"],
            sentence=card.get("example"),
            language=card["language"],
            voice_id=voice_id,
        )

        if error:
            raise Exception(f"Audio generation failed: {error}")

        job_queue.complete_job(job_id)
        logger.info(f"[job:{job_id}] Completed successfully for voice {voice_id}")
        return {"status": "completed", "job_id": job_id, "card_id": card_id, "voice_id": voice_id}

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[job:{job_id}] Failed: {error_msg}", exc_info=True)
        job_queue.fail_job(job_id, error_msg)
        return {"status": "failed", "job_id": job_id, "error": error_msg}

    finally:
        if generator is not None:
            await generator.close()
        conn.close()
