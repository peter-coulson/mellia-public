"""
Application Configuration

Centralized configuration for frontend-exposed settings.
This module provides a single source of truth for:
- Image styles
- Default values
- Media URLs

Language-specific config (languages, regions, voices) remains in languages.py
"""

import os
from typing import Literal

# =============================================================================
# IMAGE STYLES
# =============================================================================

IMAGE_STYLES = {
    "ghibli": {
        "name": "Ghibli",
        "description": "Studio Ghibli animation style",
        "prompt_suffix": (
            "Studio Ghibli animation style, Hayao Miyazaki art style, "
            "anime illustration, soft colors, detailed background"
        ),
    },
    "simpsons": {
        "name": "Simpsons",
        "description": "The Simpsons cartoon style",
        "prompt_suffix": (
            "The Simpsons cartoon style, yellow skin characters, overbite, "
            "Matt Groening style, bold black outlines, flat bright colors, "
            "2D animated look, Springfield aesthetic"
        ),
    },
    "rick_morty": {
        "name": "Rick & Morty",
        "description": "Rick and Morty cartoon style",
        "prompt_suffix": (
            "Rick and Morty cartoon style, Adult Swim animation, "
            "bold black outlines, flat vibrant colors, exaggerated features, "
            "sci-fi aesthetic, interdimensional vibe"
        ),
    },
    "marvel_comic": {
        "name": "Marvel Comic",
        "description": "Classic Marvel comic book style",
        "prompt_suffix": (
            "Marvel comic book style, bold ink outlines, Ben-Day dots halftone pattern, "
            "dynamic composition, vibrant primary colors, superhero aesthetic, "
            "classic comic book illustration, Jack Kirby inspired"
        ),
    },
}

ImageStyleCode = Literal["ghibli", "simpsons", "rick_morty", "marvel_comic"]

DEFAULT_IMAGE_STYLE: ImageStyleCode = "ghibli"


def get_image_styles() -> list[dict]:
    """Return list of image styles for UI."""
    return [
        {"code": code, "name": info["name"], "description": info["description"]}
        for code, info in IMAGE_STYLES.items()
    ]


def get_image_style_prompt_suffix(style: str) -> str:
    """Get prompt suffix for an image style."""
    return IMAGE_STYLES.get(style, IMAGE_STYLES[DEFAULT_IMAGE_STYLE])["prompt_suffix"]


# =============================================================================
# COMBINED CONFIG FOR FRONTEND
# =============================================================================

def get_app_config() -> dict:
    """
    Get complete app configuration for frontend.

    Returns a dict with all config needed by the frontend:
    - languages: list of supported languages with regions
    - image_styles: list of available image styles
    - defaults: default values for various settings
    """
    from src.config.languages import LANGUAGES, VOICES

    languages = []
    for code, lang in LANGUAGES.items():
        regions = [
            {"code": r_code, "name": r_info["name"], "description": r_info["description"]}
            for r_code, r_info in lang.get("regions", {}).items()
        ]

        lang_voices = VOICES.get(code, {})
        default_gender = lang_voices.get("default_gender", "female")
        default_voice = lang_voices.get(default_gender, {})

        voices = []
        if lang_voices:
            voices = [
                {"id": lang_voices["female"]["id"], "name": lang_voices["female"]["name"], "gender": "female"},
                {"id": lang_voices["male"]["id"], "name": lang_voices["male"]["name"], "gender": "male"},
            ]

        languages.append({
            "code": code,
            "name": lang["name"],
            "native_name": lang["native_name"],
            "default_region": lang.get("default_region"),
            "default_voice_id": default_voice.get("id"),
            "regions": regions,
            "voices": voices,
        })

    return {
        "languages": languages,
        "image_styles": get_image_styles(),
        "defaults": {
            "image_style": DEFAULT_IMAGE_STYLE,
        },
        "media_base_url": os.environ.get("R2_PUBLIC_URL", ""),
    }
