"""
External API providers for image generation and text-to-speech.

Providers are thin wrappers around external APIs, designed to be
injected as dependencies and easily replaced with fakes for testing.
"""

from .protocols import GeneratedImage, GeneratedAudio, ImageProvider, TTSProvider
from .runware import RunwareProvider, RunwareConfig
from .elevenlabs import (
    ElevenLabsProvider,
    ElevenLabsConfig,
    DEFAULT_VOICE_ID,
)

# Re-export IMAGE_STYLES from config for backwards compatibility
from src.config.app import IMAGE_STYLES

__all__ = [
    # Protocols
    "ImageProvider",
    "TTSProvider",
    "GeneratedImage",
    "GeneratedAudio",
    # Runware
    "RunwareProvider",
    "RunwareConfig",
    "IMAGE_STYLES",
    # ElevenLabs
    "ElevenLabsProvider",
    "ElevenLabsConfig",
    "DEFAULT_VOICE_ID",
]
