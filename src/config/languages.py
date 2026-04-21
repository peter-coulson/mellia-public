"""
Language Configuration

All language-specific configuration including:
- Language definitions (name, dictionary file, default settings)
- Regional IPA profiles for pronunciation selection
"""

import os
from typing import Literal

# Base URL for the public R2 bucket hosting pre-processed wiktextract JSONL files.
# Set R2_DICTIONARIES_URL in .env to point at your own bucket (e.g. https://pub-<hash>.r2.dev).
DICTIONARIES_BASE_URL = os.environ.get(
    "R2_DICTIONARIES_URL",
    "https://your-dictionaries-bucket.example.com",
).rstrip("/")

LANGUAGES = {
    "es": {
        "code": "es",
        "name": "Spanish",
        "native_name": "Español",
        "dictionary_file": "Spanish.jsonl",
        "dictionary_url": f"{DICTIONARIES_BASE_URL}/Spanish.jsonl",
        "frequency_file": "frequency/es.json",
        "default_deck_name": "Spanish Vocabulary",
        "default_region": "south_america",
        # Regions map directly to IPA columns in dictionary_words table
        "regions": {
            "peninsular": {
                "name": "Peninsular",
                "description": "Castilian Spanish (Spain)",
                "ipa_column": "ipa_peninsular",
            },
            "south_america": {
                "name": "South America",
                "description": "Latin American Spanish",
                "ipa_column": "ipa_south_america",
            },
        },
    },
    "de": {
        "code": "de",
        "name": "German",
        "native_name": "Deutsch",
        "dictionary_file": "Deutsch.jsonl",
        "dictionary_url": f"{DICTIONARIES_BASE_URL}/Deutsch.jsonl",
        "frequency_file": "frequency/de.json",
        "default_deck_name": "German Vocabulary",
        "default_region": "standard",
        "regions": {
            "standard": {
                "name": "Standard",
                "description": "Standard German (Hochdeutsch)",
                "ipa_column": "ipa_standard",
            },
        },
    },
    "fr": {
        "code": "fr",
        "name": "French",
        "native_name": "Français",
        "dictionary_file": "French.jsonl",
        "dictionary_url": f"{DICTIONARIES_BASE_URL}/French.jsonl",
        "frequency_file": "frequency/fr.json",
        "default_deck_name": "French Vocabulary",
        "default_region": "france",
        "regions": {
            "france": {
                "name": "France",
                "description": "Metropolitan French",
                "ipa_column": "ipa_france",
            },
            "quebec": {
                "name": "Québec",
                "description": "Canadian French",
                "ipa_column": "ipa_quebec",
            },
        },
    },
    "it": {
        "code": "it",
        "name": "Italian",
        "native_name": "Italiano",
        "dictionary_file": "Italian.jsonl",
        "dictionary_url": f"{DICTIONARIES_BASE_URL}/Italian.jsonl",
        "frequency_file": "frequency/it.json",
        "default_deck_name": "Italian Vocabulary",
        "default_region": "standard",
        "regions": {
            "standard": {
                "name": "Standard",
                "description": "Standard Italian",
                "ipa_column": "ipa_standard",
            },
        },
    },
    "pt": {
        "code": "pt",
        "name": "Portuguese",
        "native_name": "Português",
        "dictionary_file": "Portuguese.jsonl",
        "dictionary_url": f"{DICTIONARIES_BASE_URL}/Portuguese.jsonl",
        "frequency_file": "frequency/pt.json",
        "default_deck_name": "Portuguese Vocabulary",
        "default_region": "brazil",
        "regions": {
            "brazil": {
                "name": "Brazil",
                "description": "Brazilian Portuguese",
                "ipa_column": "ipa_brazil",
            },
            "portugal": {
                "name": "Portugal",
                "description": "European Portuguese",
                "ipa_column": "ipa_portugal",
            },
        },
    },
}

LanguageCode = Literal["es", "de", "fr", "it", "pt"]


# IPA selection profiles vary by language
# These are used for fallback when the pre-computed IPA column is not available
IPA_PROFILES = {
    "es": {
        "peninsular": {
            "prefer": [("no seseante", "yeísta"), ("no seseante",), ("yeísta",)],
            "penalize": ["seseante", "sheísta", "zheísta"],
        },
        "south_america": {
            "prefer": [("seseante", "yeísta"), ("seseante",), ("yeísta",)],
            "penalize": ["no seseante", "sheísta", "zheísta"],
        },
    },
    "de": {
        "standard": {
            "prefer": [("standard",), ("Germany",)],
            "penalize": [],
        },
    },
    "fr": {
        "france": {
            "prefer": [("France",), ("standard",)],
            "penalize": ["Quebec", "Canadian"],
        },
        "quebec": {
            "prefer": [("Quebec",), ("Canadian",)],
            "penalize": [],
        },
    },
    "it": {
        "standard": {
            "prefer": [("standard",), ("Italy",)],
            "penalize": [],
        },
    },
    "pt": {
        "brazil": {
            "prefer": [("Brazil",), ("Brazilian",)],
            "penalize": ["Portugal", "European"],
        },
        "portugal": {
            "prefer": [("Portugal",), ("European",)],
            "penalize": ["Brazil", "Brazilian"],
        },
    },
}


def get_language(code: str) -> dict:
    """Get language config, raise if not found."""
    if code not in LANGUAGES:
        raise ValueError(f"Unsupported language: {code}")
    return LANGUAGES[code]


def get_available_languages() -> list[dict]:
    """Return list of available languages for UI."""
    return [
        {"code": k, "name": v["name"], "native_name": v["native_name"]}
        for k, v in LANGUAGES.items()
    ]


def get_ipa_profile(language: str, region: str) -> dict:
    """Get IPA selection profile for language/region combo."""
    lang_profiles = IPA_PROFILES.get(language, {})
    # Fall back to first region if requested region not found
    default_region = list(lang_profiles.keys())[0] if lang_profiles else None
    return lang_profiles.get(region, lang_profiles.get(default_region, {"prefer": [], "penalize": []}))


# =============================================================================
# VOICE CONFIGURATION
# =============================================================================

# ElevenLabs professional voices - one male, one female per language
# Voice selection is by gender only; the multilingual model handles regional accents
# These are ElevenLabs "professional" tier voices from the voice library
#
# Voice IDs (from ElevenLabs API):
#   Spanish:    Elena (f) tXgbXPnsMpKXkuTgvE3h, Martin Osborne (m) LlZr3QuzbW4WrPjgATHG
#   German:     Lea (f) 7eVMgwCnXydb3CikjV7a, Peter Stern (m) fmj9wTxZg3ta4xR75kgB
#   French:     Emilie (f) d3AXX0BlgJHYFCuH9X88, Guillaume (m) Qrl71rx6Yg8RvyPYRGCQ
#   Italian:    Sami (f) kAzI34nYjizE0zON6rXv, Nicola Lorusso (m) sKbNSlHXq99bttvf8rRF
#   Portuguese: Joana (f) nJ5NFqyKb8kn9JBPmo6i, Lourenço (m) Fij0Q07RV232HQv4oaiV
VOICES = {
    "es": {
        "female": {"id": "tXgbXPnsMpKXkuTgvE3h", "name": "Elena"},
        "male": {"id": "LlZr3QuzbW4WrPjgATHG", "name": "Martin Osborne"},
        "default_gender": "female",
    },
    "de": {
        "female": {"id": "7eVMgwCnXydb3CikjV7a", "name": "Lea"},
        "male": {"id": "fmj9wTxZg3ta4xR75kgB", "name": "Peter Stern"},
        "default_gender": "female",
    },
    "fr": {
        "female": {"id": "d3AXX0BlgJHYFCuH9X88", "name": "Emilie"},
        "male": {"id": "Qrl71rx6Yg8RvyPYRGCQ", "name": "Guillaume"},
        "default_gender": "female",
    },
    "it": {
        "female": {"id": "kAzI34nYjizE0zON6rXv", "name": "Sami"},
        "male": {"id": "sKbNSlHXq99bttvf8rRF", "name": "Nicola Lorusso"},
        "default_gender": "female",
    },
    "pt": {
        "female": {"id": "nJ5NFqyKb8kn9JBPmo6i", "name": "Joana"},
        "male": {"id": "Fij0Q07RV232HQv4oaiV", "name": "Lourenço"},
        "default_gender": "female",
    },
}


def get_voices(language: str) -> list[dict]:
    """Get available voices for a language (male and female)."""
    lang_config = VOICES.get(language, {})
    if not lang_config:
        return []
    return [
        {"id": lang_config["female"]["id"], "name": lang_config["female"]["name"], "gender": "female"},
        {"id": lang_config["male"]["id"], "name": lang_config["male"]["name"], "gender": "male"},
    ]


def get_voice_id(language: str, region: str | None = None, gender: str | None = None) -> str | None:
    """
    Get voice ID for a language by gender.

    Region parameter is kept for backwards compatibility but is ignored -
    the ElevenLabs multilingual model handles regional accents automatically.

    Args:
        language: Language code (es, de, fr, it, pt)
        region: Ignored (kept for API compatibility)
        gender: 'male' or 'female' (defaults to language default)

    Returns:
        Voice ID string or None if language not found
    """
    lang_config = VOICES.get(language, {})
    if not lang_config:
        return None

    # Use default gender if not specified
    target_gender = gender or lang_config.get("default_gender", "female")

    # Get voice by gender
    voice = lang_config.get(target_gender)
    if voice:
        return voice["id"]

    # Fallback to female if gender not found
    return lang_config.get("female", {}).get("id")


def get_default_voice_id(language: str) -> str | None:
    """Get default voice ID for a language."""
    return get_voice_id(language)


def get_default_region(language: str) -> str | None:
    """Get default region for a language."""
    lang_config = LANGUAGES.get(language, {})
    return lang_config.get("default_region")


def get_default_gender(language: str) -> str | None:
    """Get default voice gender for a language."""
    lang_config = VOICES.get(language, {})
    return lang_config.get("default_gender", "female")


def get_all_voice_ids(language: str) -> list[str]:
    """Get all voice IDs for a language."""
    lang_config = VOICES.get(language, {})
    if not lang_config:
        return []
    return [lang_config["female"]["id"], lang_config["male"]["id"]]


def compute_audio_url(language: str, voice_id: str, word: str) -> str:
    """Compute full audio URL for a word.

    Reads R2_PUBLIC_URL from the environment (the generated-media bucket).
    """
    base = os.environ.get("R2_PUBLIC_URL", "https://pub-example.r2.dev").rstrip("/")
    return f"{base}/audio/{language}/{voice_id}/words/{word}.mp3"
