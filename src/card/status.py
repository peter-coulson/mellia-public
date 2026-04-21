"""
Element-level status tracking for cards.

Computes granular status for each card element (image, audio, definition, example)
using query-based checks against existing data. No schema changes required.

Two modes:
- Fast mode: For card lists, no R2 checks, infers audio from job completion
- Detailed mode: For card detail page, includes R2 checks for actual audio files
"""

import asyncio
import os
from dataclasses import dataclass, asdict
from typing import Literal

from psycopg2.extras import RealDictCursor

from src.jobs.queue import JobStatus
from src.media.audio import get_audio_key
from src.config.languages import get_default_voice_id


R2_PUBLIC_URL = os.environ.get("R2_PUBLIC_URL", "")


ElementState = Literal["ready", "pending", "failed", "not_needed"]


@dataclass
class ElementStatus:
    """Status of a single card element."""
    status: ElementState
    url: str | None = None
    text: str | None = None
    translation: str | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        """Convert to dict, excluding None values."""
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class CardElementsStatus:
    """Status for all card elements."""
    image: ElementStatus
    audio_word: ElementStatus
    audio_sentence: ElementStatus
    definition: ElementStatus
    example: ElementStatus

    @property
    def ready_for_review(self) -> bool:
        """Card has image - ready for basic review."""
        return self.image.status == "ready"

    @property
    def fully_ready(self) -> bool:
        """All elements ready (image, audio, definition, example)."""
        return (
            self.image.status == "ready"
            and self.audio_word.status == "ready"
            and self.definition.status == "ready"
            and self.example.status == "ready"
        )

    def to_dict(self) -> dict:
        """Convert to dict for JSON serialization."""
        return {
            "image": self.image.to_dict(),
            "audio_word": self.audio_word.to_dict(),
            "audio_sentence": self.audio_sentence.to_dict(),
            "definition": self.definition.to_dict(),
            "example": self.example.to_dict(),
            "ready_for_review": self.ready_for_review,
            "fully_ready": self.fully_ready,
        }


# -----------------------------------------------------------------------------
# DB helpers
# -----------------------------------------------------------------------------

def _get_latest_job_error(db, card_id: int, job_type: str | None = None) -> str | None:
    """Return the error message from the most recent failed job, or None."""
    query = """
        SELECT error FROM jobs
        WHERE card_id = %s AND status = %s
    """
    params: list = [card_id, JobStatus.FAILED.value]

    if job_type == "image":
        query += " AND job_type IN ('image', 'all')"
    elif job_type == "audio":
        query += " AND job_type IN ('audio', 'all')"

    query += " ORDER BY created_at DESC LIMIT 1"

    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query, params)
        row = cur.fetchone()
    return row["error"] if row else None


def _has_pending_or_processing_job(db, card_id: int, job_type: str | None = None) -> bool:
    """True if the card has an in-flight job of the given type."""
    query = """
        SELECT 1 FROM jobs
        WHERE card_id = %s AND status IN (%s, %s)
    """
    params: list = [card_id, JobStatus.PENDING.value, JobStatus.PROCESSING.value]

    if job_type == "image":
        query += " AND job_type IN ('image', 'all')"
    elif job_type == "audio":
        query += " AND job_type IN ('audio', 'all')"

    query += " LIMIT 1"

    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query, params)
        return cur.fetchone() is not None


def _get_enrichment_data(db, sense_id: int) -> dict:
    """Fetch the stored definition + example sentence (if any) for a sense."""
    result = {
        "definition": None,
        "definition_source": None,
        "sentence": None,
        "sentence_en": None,
        "example_source": None,
    }

    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT definition, definition_source FROM sense_definitions WHERE sense_id = %s",
            (sense_id,),
        )
        def_row = cur.fetchone()
    if def_row:
        result["definition"] = def_row["definition"]
        result["definition_source"] = def_row["definition_source"]

    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT sentence, sentence_en, example_source FROM sense_examples WHERE sense_id = %s",
            (sense_id,),
        )
        ex_row = cur.fetchone()
    if ex_row:
        result["sentence"] = ex_row["sentence"]
        result["sentence_en"] = ex_row["sentence_en"]
        result["example_source"] = ex_row["example_source"]

    return result


def _get_voice_id(db, user_id: str, language: str) -> str | None:
    """Return the user's configured voice for a language, falling back to the default."""
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT elevenlabs_voice_id FROM user_language_preferences "
            "WHERE user_id = %s AND language = %s",
            (user_id, language),
        )
        pref = cur.fetchone()

    return (pref["elevenlabs_voice_id"] if pref else None) or get_default_voice_id(language)


# -----------------------------------------------------------------------------
# Status computations (shared between fast + detailed modes)
# -----------------------------------------------------------------------------

def _image_status(db, card_id: int, image_url: str | None) -> ElementStatus:
    if image_url:
        return ElementStatus(status="ready", url=image_url)
    if _has_pending_or_processing_job(db, card_id, "image"):
        return ElementStatus(status="pending")
    error = _get_latest_job_error(db, card_id, "image")
    return ElementStatus(status="failed", error=error or "Image generation failed")


def _definition_status(definition: str | None) -> ElementStatus:
    if definition:
        return ElementStatus(status="ready", text=definition)
    return ElementStatus(status="pending")


def _example_status(sentence: str | None, sentence_en: str | None) -> ElementStatus:
    if sentence and sentence_en:
        return ElementStatus(status="ready", text=sentence, translation=sentence_en)
    if sentence:
        # Sentence exists but translation is still pending
        return ElementStatus(status="pending", text=sentence)
    return ElementStatus(status="pending")


def _inferred_audio_status(
    db,
    card_id: int,
    image_url: str | None,
    has_sentence: bool,
) -> tuple[ElementStatus, ElementStatus]:
    """Audio status derived from job state only (no R2 HEAD requests)."""
    if _has_pending_or_processing_job(db, card_id, "audio"):
        return ElementStatus(status="pending"), ElementStatus(status="pending")

    audio_error = _get_latest_job_error(db, card_id, "audio")
    if audio_error is not None:
        return (
            ElementStatus(status="failed", error=audio_error),
            ElementStatus(status="failed", error=audio_error),
        )

    if image_url:
        # Image job completed and no audio failure — assume audio landed too.
        sentence_status = (
            ElementStatus(status="ready") if has_sentence else ElementStatus(status="not_needed")
        )
        return ElementStatus(status="ready"), sentence_status

    return ElementStatus(status="pending"), ElementStatus(status="pending")


async def _verified_audio_status(
    db,
    storage,
    card_id: int,
    image_url: str | None,
    language: str,
    word: str,
    voice_id: str | None,
    enrichment: dict,
) -> tuple[ElementStatus, ElementStatus]:
    """Audio status verified via R2 HEAD requests. Falls back to inferred on error."""
    if not (voice_id and R2_PUBLIC_URL):
        return ElementStatus(status="pending"), ElementStatus(status="not_needed")

    has_sentence = bool(enrichment["sentence"])
    word_key = get_audio_key(language, voice_id, word, is_sentence=False)
    sentence_key = (
        get_audio_key(language, voice_id, enrichment["sentence"], is_sentence=True)
        if has_sentence
        else None
    )

    try:
        if sentence_key:
            word_exists, sentence_exists = await asyncio.gather(
                storage.exists(word_key),
                storage.exists(sentence_key),
            )
        else:
            word_exists = await storage.exists(word_key)
            sentence_exists = False
    except Exception:
        return _inferred_audio_status(db, card_id, image_url, has_sentence)

    base_url = R2_PUBLIC_URL.rstrip("/")
    word_url = f"{base_url}/{word_key}"

    word_status = _audio_element_status(
        db, card_id, exists=word_exists, url=word_url, default_error="Audio generation failed"
    )

    if sentence_key:
        sentence_url = f"{base_url}/{sentence_key}"
        sentence_status = _audio_element_status(
            db,
            card_id,
            exists=sentence_exists,
            url=sentence_url,
            default_error="Sentence audio generation failed",
        )
    else:
        sentence_status = ElementStatus(status="not_needed")

    return word_status, sentence_status


def _audio_element_status(
    db,
    card_id: int,
    *,
    exists: bool,
    url: str,
    default_error: str,
) -> ElementStatus:
    if exists:
        return ElementStatus(status="ready", url=url)
    if _has_pending_or_processing_job(db, card_id, "audio"):
        return ElementStatus(status="pending")
    error = _get_latest_job_error(db, card_id, "audio")
    return ElementStatus(status="failed", error=error or default_error)


# -----------------------------------------------------------------------------
# Public API
# -----------------------------------------------------------------------------

def compute_card_elements_status_fast(card: dict, db) -> CardElementsStatus:
    """Compute element status without R2 checks (fast path for card lists).

    Audio status is inferred from job completion; actual R2 file existence
    is not verified. Suitable for list views where latency matters more than
    precision.
    """
    card_id = card["id"]
    sense_id = card["sense_id"]
    image_url = card.get("image_url")

    enrichment = _get_enrichment_data(db, sense_id)

    audio_word_status, audio_sentence_status = _inferred_audio_status(
        db,
        card_id,
        image_url,
        has_sentence=bool(enrichment["sentence"]),
    )

    return CardElementsStatus(
        image=_image_status(db, card_id, image_url),
        audio_word=audio_word_status,
        audio_sentence=audio_sentence_status,
        definition=_definition_status(enrichment["definition"]),
        example=_example_status(enrichment["sentence"], enrichment["sentence_en"]),
    )


async def compute_card_elements_status(
    card: dict,
    db,
    storage,
) -> CardElementsStatus:
    """Compute element status with R2 verification (detailed mode for card detail page)."""
    card_id = card["id"]
    sense_id = card["sense_id"]
    image_url = card.get("image_url")
    language = card["language"]
    word = card["word"]
    user_id = card["user_id"]

    enrichment = _get_enrichment_data(db, sense_id)
    voice_id = _get_voice_id(db, user_id, language)

    audio_word_status, audio_sentence_status = await _verified_audio_status(
        db,
        storage,
        card_id,
        image_url,
        language,
        word,
        voice_id,
        enrichment,
    )

    return CardElementsStatus(
        image=_image_status(db, card_id, image_url),
        audio_word=audio_word_status,
        audio_sentence=audio_sentence_status,
        definition=_definition_status(enrichment["definition"]),
        example=_example_status(enrichment["sentence"], enrichment["sentence_en"]),
    )
