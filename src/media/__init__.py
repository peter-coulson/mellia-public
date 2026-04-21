"""
Media generation and audio utilities.

Provides:
- MediaGenerator: Orchestrates image and audio generation
- Audio utilities: URL generation for word/sentence audio
"""

from .audio import (
    normalize_word,
    hash_sentence,
    get_audio_key,
    get_audio_url,
    get_word_audio_url,
    get_sentence_audio_url,
)
from .generator import (
    MediaGenerator,
    MediaGeneratorConfig,
    create_media_generator,
)

__all__ = [
    # Audio utilities
    "normalize_word",
    "hash_sentence",
    "get_audio_key",
    "get_audio_url",
    "get_word_audio_url",
    "get_sentence_audio_url",
    # Generator
    "MediaGenerator",
    "MediaGeneratorConfig",
    "create_media_generator",
]
