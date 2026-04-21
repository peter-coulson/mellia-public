"""
Anki export service.

Exports a deck as an APKG file with all media bundled.
"""

import hashlib
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import genanki
import httpx
from psycopg2.extras import RealDictCursor

from src.export.anki_template import create_model
from src.media.audio import get_audio_key, normalize_word, hash_sentence
from src.config.languages import get_default_region

logger = logging.getLogger(__name__)


@dataclass
class ExportResult:
    """Result of an export operation."""

    file_path: str
    filename: str
    card_count: int
    media_count: int


def _get_ipa_column(language: str, region: str | None) -> str:
    """Get the IPA column name for a language/region."""
    if language == "es":
        if region == "peninsular":
            return "ipa_peninsular"
        return "ipa_south_america"
    elif language == "de":
        return "ipa_standard"
    return "ipa_standard"


def _generate_deck_id(deck_name: str, user_id: str) -> int:
    """Generate a stable deck ID from deck name and user ID."""
    combined = f"{deck_name}-{user_id}"
    hash_bytes = hashlib.sha256(combined.encode()).digest()
    return int.from_bytes(hash_bytes[:8], "big") & 0x7FFFFFFFFFFFFFFF


async def export_deck_to_anki(
    db,
    deck_id: int,
    user_id: str,
    voice_id: str | None = None,
) -> ExportResult:
    """
    Export a deck to an Anki APKG file.

    Args:
        db: Database connection
        deck_id: Deck ID to export
        user_id: User ID (for ownership verification)
        voice_id: Voice ID for audio files (optional)

    Returns:
        ExportResult with file path and stats

    Raises:
        ValueError: If deck not found or not owned by user
    """
    r2_public_url = os.environ.get("R2_PUBLIC_URL", "")

    # Get deck info
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT * FROM decks WHERE id = %s AND user_id = %s AND deleted_at IS NULL",
            (deck_id, user_id),
        )
        deck_row = cur.fetchone()

    if not deck_row:
        raise ValueError("Deck not found")

    deck_name = deck_row["name"] or f"{deck_row['language'].upper()} Vocabulary"
    language = deck_row["language"]

    # Get user's region preference for IPA
    region = None
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT pronunciation_region FROM user_language_preferences
            WHERE user_id = %s AND language = %s
            """,
            (user_id, language),
        )
        pref = cur.fetchone()
        if pref:
            region = pref["pronunciation_region"]

    if not region:
        region = get_default_region(language)

    ipa_column = _get_ipa_column(language, region)

    # Query cards with all enrichment data
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            f"""
            SELECT
                c.id,
                c.word,
                c.image_url,
                ds.translations,
                ds.type,
                ds.gender,
                dw.{ipa_column} as ipa,
                sd.definition,
                se.sentence as example,
                se.sentence_en as example_english
            FROM cards c
            JOIN dictionary_senses ds ON ds.id = c.sense_id
            LEFT JOIN dictionary_words dw ON dw.language = c.language AND dw.word = c.word
            LEFT JOIN sense_definitions sd ON sd.sense_id = c.sense_id
            LEFT JOIN sense_examples se ON se.sense_id = c.sense_id
            WHERE c.deck_id = %s AND c.user_id = %s
              AND c.deleted_at IS NULL
              AND c.image_url IS NOT NULL
            ORDER BY c.id
            """,
            (deck_id, user_id),
        )
        cards = cur.fetchall()

    if not cards:
        raise ValueError("No exportable cards in deck")

    # Create Anki deck and model
    model = create_model()
    anki_deck_id = _generate_deck_id(deck_name, user_id)
    anki_deck = genanki.Deck(anki_deck_id, deck_name)

    # Track media files to bundle
    media_files: list[str] = []
    temp_dir = tempfile.mkdtemp()

    async with httpx.AsyncClient(timeout=30.0) as http:
        for card in cards:
            card_id = card["id"]
            word = card["word"]
            image_url = card["image_url"]
            translations = card["translations"] or "[]"
            pos_type = card["type"] or ""
            gender = card["gender"] or ""
            ipa = card["ipa"] or ""
            definition = card["definition"] or ""
            example = card["example"] or ""
            example_english = card["example_english"] or ""

            # Parse translations JSON array to comma-separated string
            try:
                import json

                trans_list = json.loads(translations)
                translations_str = ", ".join(trans_list) if trans_list else ""
            except (json.JSONDecodeError, TypeError):
                translations_str = translations if isinstance(translations, str) else ""

            # Download and save image
            image_field = ""
            if image_url:
                try:
                    resp = await http.get(image_url)
                    resp.raise_for_status()
                    # Extract filename from URL
                    image_filename = f"card_{card_id}.webp"
                    image_path = os.path.join(temp_dir, image_filename)
                    with open(image_path, "wb") as f:
                        f.write(resp.content)
                    media_files.append(image_path)
                    image_field = f'<img src="{image_filename}">'
                except Exception as e:
                    logger.warning(f"Failed to download image for card {card_id}: {e}")

            # Download word audio
            word_audio_field = ""
            if voice_id and r2_public_url:
                word_audio_key = get_audio_key(language, voice_id, word, is_sentence=False)
                word_audio_url = f"{r2_public_url.rstrip('/')}/{word_audio_key}"
                word_audio_filename = f"word_{normalize_word(word)}_{voice_id[:8]}.mp3"
                try:
                    resp = await http.get(word_audio_url)
                    resp.raise_for_status()
                    audio_path = os.path.join(temp_dir, word_audio_filename)
                    with open(audio_path, "wb") as f:
                        f.write(resp.content)
                    media_files.append(audio_path)
                    word_audio_field = f"[sound:{word_audio_filename}]"
                except Exception as e:
                    logger.debug(f"No word audio for {word}: {e}")

            # Download sentence audio
            sentence_audio_field = ""
            if voice_id and r2_public_url and example:
                sentence_audio_key = get_audio_key(language, voice_id, example, is_sentence=True)
                sentence_audio_url = f"{r2_public_url.rstrip('/')}/{sentence_audio_key}"
                sentence_hash = hash_sentence(example)
                sentence_audio_filename = f"sentence_{sentence_hash}_{voice_id[:8]}.mp3"
                try:
                    resp = await http.get(sentence_audio_url)
                    resp.raise_for_status()
                    audio_path = os.path.join(temp_dir, sentence_audio_filename)
                    with open(audio_path, "wb") as f:
                        f.write(resp.content)
                    media_files.append(audio_path)
                    sentence_audio_field = f"[sound:{sentence_audio_filename}]"
                except Exception as e:
                    logger.debug(f"No sentence audio for card {card_id}: {e}")

            # Create note with all fields
            # Fields: Word, Translations, Type, Gender, Definition, Example, ExampleEnglish, IPA, Image, WordAudio, SentenceAudio
            note = genanki.Note(
                model=model,
                fields=[
                    word,
                    translations_str,
                    pos_type,
                    gender,
                    definition,
                    example,
                    example_english,
                    ipa,
                    image_field,
                    word_audio_field,
                    sentence_audio_field,
                ],
            )
            anki_deck.add_note(note)

    # Create package with media
    package = genanki.Package(anki_deck)
    package.media_files = media_files

    # Write to temp file
    from datetime import datetime, timezone

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    filename = f"{deck_name} - {date_str}.apkg"
    output_path = os.path.join(temp_dir, filename)
    package.write_to_file(output_path)

    return ExportResult(
        file_path=output_path,
        filename=filename,
        card_count=len(cards),
        media_count=len(media_files),
    )
