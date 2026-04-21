"""
Audio Utilities

Functions for generating deterministic audio file paths and URLs.
Audio files are shared across all users - generated once, reused by everyone.

Key functions:
- normalize_word(): Unicode normalization for consistent filenames
- hash_sentence(): Deterministic sentence hashing
- get_audio_key() / get_audio_url(): URL construction
"""

import hashlib
import unicodedata


def normalize_word(word: str) -> str:
    """
    Normalize word for consistent file naming.

    - NFKC Unicode normalization (compatibility + canonical)
    - Lowercase
    - Strip whitespace

    Args:
        word: Input word

    Returns:
        Normalized word suitable for filenames

    Examples:
        >>> normalize_word("Hola")
        'hola'
        >>> normalize_word("  café  ")
        'café'
        >>> normalize_word("NIÑO")
        'niño'
    """
    return unicodedata.normalize('NFKC', word.lower().strip())


def hash_sentence(sentence: str) -> str:
    """
    Generate short hash for sentence audio key.

    Uses SHA-256 truncated to 12 characters for reasonable uniqueness
    while keeping URLs manageable.

    Args:
        sentence: Input sentence

    Returns:
        12-character hex hash

    Examples:
        >>> hash_sentence("Te llamo mañana")
        'a1b2c3d4e5f6'  # Example - actual hash will differ
    """
    normalized = unicodedata.normalize('NFKC', sentence.strip())
    return hashlib.sha256(normalized.encode()).hexdigest()[:12]


def get_audio_key(
    language: str,
    voice_id: str,
    text: str,
    is_sentence: bool,
) -> str:
    """
    Get R2 storage key for audio file.

    Key structure:
    - Words: audio/{language}/{voice_id}/words/{normalized_word}.mp3
    - Sentences: audio/{language}/{voice_id}/sentences/{sentence_hash}.mp3

    Args:
        language: Language code ('es', 'de')
        voice_id: ElevenLabs voice ID
        text: Word or sentence text
        is_sentence: True for sentences, False for words

    Returns:
        R2 key like 'audio/es/ThT5K.../words/hola.mp3'

    Examples:
        >>> get_audio_key("es", "ThT5K", "hola", is_sentence=False)
        'audio/es/ThT5K/words/hola.mp3'
        >>> get_audio_key("es", "ThT5K", "Te llamo mañana", is_sentence=True)
        'audio/es/ThT5K/sentences/a1b2c3d4e5f6.mp3'
    """
    if is_sentence:
        filename = hash_sentence(text)
        return f"audio/{language}/{voice_id}/sentences/{filename}.mp3"
    else:
        filename = normalize_word(text)
        return f"audio/{language}/{voice_id}/words/{filename}.mp3"


def get_audio_url(
    r2_public_url: str,
    language: str,
    voice_id: str,
    text: str,
    is_sentence: bool,
) -> str:
    """
    Get public URL for audio file (deterministic, no DB lookup needed).

    Args:
        r2_public_url: Base URL for R2 bucket (e.g., 'https://pub-xxx.r2.dev')
        language: Language code
        voice_id: ElevenLabs voice ID
        text: Word or sentence text
        is_sentence: True for sentences, False for words

    Returns:
        Full public URL for audio file

    Examples:
        >>> get_audio_url("https://pub-xxx.r2.dev", "es", "ThT5K", "hola", False)
        'https://pub-xxx.r2.dev/audio/es/ThT5K/words/hola.mp3'
    """
    key = get_audio_key(language, voice_id, text, is_sentence)
    # Ensure no double slashes
    base = r2_public_url.rstrip('/')
    return f"{base}/{key}"


def get_word_audio_url(
    r2_public_url: str,
    language: str,
    voice_id: str,
    word: str,
) -> str:
    """Convenience function for word audio URL."""
    return get_audio_url(r2_public_url, language, voice_id, word, is_sentence=False)


def get_sentence_audio_url(
    r2_public_url: str,
    language: str,
    voice_id: str,
    sentence: str,
) -> str:
    """Convenience function for sentence audio URL."""
    return get_audio_url(r2_public_url, language, voice_id, sentence, is_sentence=True)
