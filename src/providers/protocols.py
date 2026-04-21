"""
Provider protocols for external API integrations.

Defines interfaces for image generation and text-to-speech providers,
allowing dependency injection and easier testing.
"""

from typing import Protocol
from dataclasses import dataclass


@dataclass
class GeneratedImage:
    """Result from image generation."""

    image_url: str
    seed: int | None = None


@dataclass
class GeneratedAudio:
    """Result from audio generation."""

    audio_bytes: bytes
    content_type: str = "audio/mpeg"


class ImageProvider(Protocol):
    """Protocol for image generation providers."""

    async def generate(
        self,
        prompt: str,
        *,
        width: int = 1024,
        height: int = 1024,
        negative_prompt: str | None = None,
    ) -> GeneratedImage:
        """
        Generate an image from a text prompt.

        Args:
            prompt: Text description of the image to generate
            width: Image width in pixels
            height: Image height in pixels
            negative_prompt: Things to avoid in the image

        Returns:
            GeneratedImage with URL to the generated image
        """
        ...


class TTSProvider(Protocol):
    """Protocol for text-to-speech providers."""

    async def synthesize(
        self,
        text: str,
        voice_id: str,
        *,
        language_code: str | None = None,
        is_sentence: bool = False,
    ) -> GeneratedAudio:
        """
        Convert text to speech audio.

        Args:
            text: Text to convert to speech
            voice_id: Voice identifier from the provider
            language_code: Language code (e.g., "es", "de") for pronunciation
            is_sentence: True for sentences (natural flow), False for words (clear articulation)

        Returns:
            GeneratedAudio with raw audio bytes
        """
        ...

    async def validate_voice(self, voice_id: str) -> bool:
        """
        Check if a voice ID is valid.

        Args:
            voice_id: Voice identifier to validate

        Returns:
            True if voice exists and is accessible
        """
        ...
