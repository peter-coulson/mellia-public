"""Core generation logic for sense enrichment.

Uses Gemini Flash for LLM-based generation of definitions and examples.
Single LLM call generates both definition and example together.
"""

import json
import os
from typing import Any, Protocol

from pydantic import ValidationError

from .models import EnrichedSense


class GeneratorError(Exception):
    """Exception raised for generator-specific errors."""

    pass


class GenerativeModelProtocol(Protocol):
    """Protocol for LLM model interface."""

    def generate_content(self, prompt: str, **kwargs: Any) -> Any:
        """Generate content from a prompt."""
        ...


def _get_language_name(language: str) -> str:
    """Get full language name from code."""
    language_names = {
        "es": "Spanish",
        "de": "German",
        "fr": "French",
        "it": "Italian",
        "pt": "Portuguese",
    }
    return language_names.get(language, language)


def _parse_json_response(response_text: str) -> dict:
    """Parse JSON from LLM response.

    Handles responses wrapped in markdown code blocks (```json ... ```).

    Raises:
        GeneratorError: If JSON parsing fails.
    """
    text = response_text.strip()

    # Strip markdown code blocks if present
    if text.startswith("```"):
        # Find the end of the first line (which may be ```json or just ```)
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1:]
        # Strip closing ```
        if text.endswith("```"):
            text = text[:-3].strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise GeneratorError(f"Failed to parse JSON response: {e}. Raw: {response_text[:200]}")


def _get_default_model() -> Any:
    """Get the default Gemini model.

    Raises:
        GeneratorError: If API key is not set or model creation fails.
    """
    try:
        import google.generativeai as genai
    except ImportError:
        raise GeneratorError("google-generativeai package is not installed")

    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise GeneratorError("GOOGLE_API_KEY environment variable is not set")

    genai.configure(api_key=api_key)

    # Use stable Gemini 2.5 Flash for production reliability
    # Force JSON output to prevent slow prose responses
    return genai.GenerativeModel(
        "gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"},
    )


def _build_enrichment_prompt(
    language: str,
    word: str,
    translations: list[str],
    sense_type: str,
) -> str:
    """Build prompt for LLM to generate definition and example in a single call."""
    language_name = _get_language_name(language)
    translations_str = ", ".join(translations)

    return f"""Generate a monolingual {language_name} dictionary definition AND an example sentence for the word "{word}".

English meaning: {translations_str}
Part of speech: {sense_type}

Requirements for the definition:
- Write the definition ENTIRELY in {language_name} (no English words)
- Keep it brief: 1-2 sentences maximum
- Use simple, clear language suitable for language learners
- Do NOT use the word "{word}" in the definition

Requirements for the example sentence:
- Write a simple sentence in {language_name} using the word "{word}"
- The sentence should clearly demonstrate the meaning: {translations_str}
- Also provide the English translation of the sentence

Return JSON with this exact format:
{{"definition": "...", "sentence": "...", "sentence_en": "..."}}"""


def generate_enrichment(
    language: str,
    word: str,
    translations: list[str],
    sense_type: str,
    model: Any = None,
) -> EnrichedSense:
    """Generate definition and example in a single LLM call.

    Args:
        language: Language code ('es', 'de', 'fr', 'it', 'pt')
        word: The word to generate enrichment for
        translations: List of English translations for the sense
        sense_type: Part of speech (noun, verb, etc.)
        model: Optional LLM model for testing (mocking)

    Returns:
        EnrichedSense with definition, sentence, and sentence_en

    Raises:
        GeneratorError: If LLM call fails or response is invalid
    """
    if model is None:
        model = _get_default_model()

    prompt = _build_enrichment_prompt(language, word, translations, sense_type)

    try:
        response = model.generate_content(prompt)
        response_data = _parse_json_response(response.text)

        # Validate response matches EnrichedSense model
        try:
            enriched = EnrichedSense(**response_data)
        except ValidationError as e:
            error_str = str(e).lower()
            if "sentence_en" in error_str:
                raise GeneratorError(f"Invalid LLM response - missing sentence_en: {e}")
            raise GeneratorError(f"Invalid LLM response: {e}")

        return enriched

    except GeneratorError:
        raise
    except Exception as e:
        raise GeneratorError(f"Enrichment generation failed: {e}")
