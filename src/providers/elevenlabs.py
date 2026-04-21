"""
ElevenLabs text-to-speech provider.

Thin wrapper around the ElevenLabs SDK for generating audio.
Supports different settings for words vs sentences.
"""

import os
from dataclasses import dataclass, field

from elevenlabs.client import ElevenLabs, AsyncElevenLabs

from .protocols import GeneratedAudio


# Model and format settings (from ARCHITECTURE.md)
DEFAULT_MODEL_ID = "eleven_multilingual_v2"  # Best for non-English languages
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"

# Voice settings for words: prioritize clarity and consistent pronunciation
WORD_VOICE_SETTINGS = {
    "stability": 0.6,
    "similarity_boost": 0.75,
    "style": 0.0,
    "use_speaker_boost": True,
}
WORD_SPEED = 0.9  # Slightly slower for clarity

# Voice settings for sentences: natural flow while maintaining clarity
SENTENCE_VOICE_SETTINGS = {
    "stability": 0.5,
    "similarity_boost": 0.75,
    "style": 0.0,
    "use_speaker_boost": True,
}
SENTENCE_SPEED = 1.0  # Natural pace

# Default voice ID for fallback (Spanish female - Elena)
# Main voice configuration is in src/config/languages.py
DEFAULT_VOICE_ID = "tXgbXPnsMpKXkuTgvE3h"


@dataclass
class ElevenLabsConfig:
    """Configuration for ElevenLabs provider."""

    api_key: str | None = None
    model_id: str = DEFAULT_MODEL_ID
    output_format: str = DEFAULT_OUTPUT_FORMAT
    word_settings: dict = field(default_factory=lambda: WORD_VOICE_SETTINGS.copy())
    word_speed: float = WORD_SPEED
    sentence_settings: dict = field(default_factory=lambda: SENTENCE_VOICE_SETTINGS.copy())
    sentence_speed: float = SENTENCE_SPEED

    @classmethod
    def from_env(cls) -> "ElevenLabsConfig":
        """Create config from environment variables."""
        return cls(api_key=os.environ.get("ELEVENLABS_API_KEY"))


class ElevenLabsProvider:
    """
    Text-to-speech using ElevenLabs API.

    Usage:
        provider = ElevenLabsProvider()
        audio = await provider.synthesize("hola", voice_id="ThT5KcBeYPX3keUQqHPh", language_code="es")
    """

    def __init__(self, config: ElevenLabsConfig | None = None):
        self.config = config or ElevenLabsConfig.from_env()
        self._client: AsyncElevenLabs | None = None

    def _get_client(self) -> AsyncElevenLabs:
        """Get or create ElevenLabs async client."""
        if self._client is None:
            api_key = self.config.api_key
            if not api_key:
                raise ValueError("ELEVENLABS_API_KEY environment variable not set")
            self._client = AsyncElevenLabs(api_key=api_key)
        return self._client

    async def synthesize(
        self,
        text: str,
        voice_id: str = DEFAULT_VOICE_ID,
        *,
        language_code: str | None = None,
        is_sentence: bool = False,
    ) -> GeneratedAudio:
        """
        Convert text to speech audio.

        Args:
            text: Text to convert to speech
            voice_id: ElevenLabs voice ID
            language_code: Language code (e.g., "es", "de") for pronunciation
            is_sentence: True for sentences (natural flow), False for words (clear articulation)

        Returns:
            GeneratedAudio with raw MP3 bytes
        """
        client = self._get_client()

        # Select settings based on text type
        if is_sentence:
            voice_settings = self.config.sentence_settings
            speed = self.config.sentence_speed
        else:
            voice_settings = self.config.word_settings
            speed = self.config.word_speed

        # Build request parameters
        kwargs = {
            "text": text,
            "voice_id": voice_id,
            "model_id": self.config.model_id,
            "output_format": self.config.output_format,
            "voice_settings": voice_settings,
        }

        # Add optional parameters if supported
        if language_code:
            kwargs["language_code"] = language_code

        # Generate audio - returns an async generator (not a coroutine)
        audio_generator = client.text_to_speech.convert(**kwargs)

        # Collect all chunks into bytes
        audio_chunks = []
        async for chunk in audio_generator:
            audio_chunks.append(chunk)
        audio_bytes = b"".join(audio_chunks)

        return GeneratedAudio(
            audio_bytes=audio_bytes,
            content_type="audio/mpeg",
        )

    async def validate_voice(self, voice_id: str) -> bool:
        """
        Check if a voice ID is valid by attempting a minimal TTS request.

        This approach works even without voices_read permission, as it tests
        whether the voice can actually be used for synthesis.

        Args:
            voice_id: Voice identifier to validate

        Returns:
            True if voice exists and can be used for synthesis
        """
        try:
            # Try generating minimal audio - this validates the voice ID works
            await self.synthesize("test", voice_id=voice_id, is_sentence=False)
            return True
        except Exception:
            return False

    async def list_voices(self) -> list[dict]:
        """
        List available voices.

        Note: Requires voices_read permission on the API key.

        Returns:
            List of voice metadata dicts

        Raises:
            PermissionError: If API key lacks voices_read permission
        """
        client = self._get_client()
        try:
            response = await client.voices.get_all()
            return [
                {
                    "voice_id": voice.voice_id,
                    "name": voice.name,
                    "category": getattr(voice, "category", None),
                    "description": getattr(voice, "description", None),
                }
                for voice in response.voices
            ]
        except Exception as e:
            if "missing_permissions" in str(e):
                raise PermissionError(
                    "API key lacks voices_read permission. "
                    "Use the ElevenLabs dashboard to enable this permission, "
                    "or use RECOMMENDED_VOICES for a curated list."
                ) from e
            raise
