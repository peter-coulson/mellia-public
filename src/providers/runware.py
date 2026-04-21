"""
Runware image generation provider.

Thin wrapper around the Runware SDK for generating AI images.
Uses FLUX.2 model with configurable styles.
"""

import os
from dataclasses import dataclass

from runware import Runware, IImageInference

from .protocols import GeneratedImage
from src.config.app import get_image_style_prompt_suffix, DEFAULT_IMAGE_STYLE


# Fixed generation parameters
DEFAULT_MODEL = "runware:400@2"  # FLUX.2 [klein] 9B - $0.00078/image at 1024, ~$0.00019 at 512
DEFAULT_WIDTH = 512
DEFAULT_HEIGHT = 512
DEFAULT_STEPS = 4  # Optimal for distilled klein models
DEFAULT_GUIDANCE_SCALE = 3.5  # Lower values work better with FLUX
DEFAULT_NEGATIVE_PROMPT = (
    "realistic, photo, 3d render, dark, scary, multiple people, "
    "extra limbs, distorted face, blurry, low quality, watermark, "
    "text, adult content, violence"
)


@dataclass
class RunwareConfig:
    """Configuration for Runware provider."""

    api_key: str | None = None
    model: str = DEFAULT_MODEL
    width: int = DEFAULT_WIDTH
    height: int = DEFAULT_HEIGHT
    steps: int = DEFAULT_STEPS
    guidance_scale: float = DEFAULT_GUIDANCE_SCALE
    negative_prompt: str = DEFAULT_NEGATIVE_PROMPT

    @classmethod
    def from_env(cls) -> "RunwareConfig":
        """Create config from environment variables."""
        return cls(api_key=os.environ.get("RUNWARE_API_KEY"))


class RunwareProvider:
    """
    Image generation using Runware API.

    Usage:
        provider = RunwareProvider()
        image = await provider.generate("a cat sitting on a windowsill", style="ghibli")
    """

    def __init__(self, config: RunwareConfig | None = None):
        self.config = config or RunwareConfig.from_env()
        self._client: Runware | None = None

    async def _get_client(self) -> Runware:
        """Get or create connected Runware client."""
        if self._client is None:
            api_key = self.config.api_key
            if not api_key:
                raise ValueError("RUNWARE_API_KEY environment variable not set")
            self._client = Runware(api_key=api_key)
            await self._client.connect()
        return self._client

    async def generate(
        self,
        prompt: str,
        *,
        style: str = DEFAULT_IMAGE_STYLE,
        width: int | None = None,
        height: int | None = None,
        negative_prompt: str | None = None,
    ) -> GeneratedImage:
        """
        Generate an image from a text prompt.

        Args:
            prompt: Text description of the image to generate
            style: Image style code from config (e.g., ghibli, simpsons, rick_morty, marvel_comic)
            width: Image width in pixels (default: 1024)
            height: Image height in pixels (default: 1024)
            negative_prompt: Override default negative prompt

        Returns:
            GeneratedImage with URL to the generated image
        """
        client = await self._get_client()

        # Build full prompt with style suffix
        style_suffix = get_image_style_prompt_suffix(style)
        full_prompt = f"{prompt}, {style_suffix}"

        request = IImageInference(
            positivePrompt=full_prompt,
            model=self.config.model,
            width=width or self.config.width,
            height=height or self.config.height,
            steps=self.config.steps,
            CFGScale=self.config.guidance_scale,
            negativePrompt=negative_prompt or self.config.negative_prompt,
            numberResults=1,
        )

        images = await client.imageInference(requestImage=request)

        if not images:
            raise RuntimeError("Runware returned no images")

        image = images[0]
        return GeneratedImage(
            image_url=image.imageURL,
            seed=getattr(image, "seed", None),
        )

    async def close(self) -> None:
        """Close the client connection."""
        if self._client is not None:
            # Runware SDK doesn't have explicit close, but we clear reference
            self._client = None
