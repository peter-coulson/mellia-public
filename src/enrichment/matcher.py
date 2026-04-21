"""Core matching logic for definition selection and generation.

Uses Gemini Flash for LLM-based matching and generation.
Handles 0/1/N candidate patterns:
- 0 candidates: LLM generates definition
- 1 candidate: return it directly (no LLM call)
- N candidates: LLM selects best match, or generates if none match (selected_index=-1)
"""

import json
import os
from typing import Any, Protocol

from pydantic import ValidationError

from .models import (
    DefinitionMatch,
    ExampleResult,
    GeneratedDefinition,
    GeneratedExample,
    MatchResult,
)


class MatcherError(Exception):
    """Exception raised for matcher-specific errors."""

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
    }
    return language_names.get(language, language)


def _parse_json_response(response_text: str) -> dict:
    """Parse JSON from LLM response.

    Handles responses wrapped in markdown code blocks (```json ... ```).

    Raises:
        MatcherError: If JSON parsing fails.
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
        raise MatcherError(f"Failed to parse JSON response: {e}. Raw: {response_text[:200]}")


def _build_selection_prompt(
    sense_translations: list[str],
    sense_type: str,
    candidates: list[dict],
    language: str = "es",
) -> str:
    """Build prompt for LLM to select best definition from candidates."""
    language_name = _get_language_name(language)
    translations_str = ", ".join(sense_translations)

    candidates_str = "\n".join(
        f"{i}. {c['definition']}" for i, c in enumerate(candidates)
    )

    return f"""You are matching a {language_name} definition to an English meaning.

English translations: {translations_str}
Part of speech: {sense_type}

Candidate definitions:
{candidates_str}

Select the candidate that best matches the English meaning for this {sense_type}.
Return JSON: {{"selected_index": N, "confidence": 0.0-1.0, "reasoning": "explanation"}}
If NONE match well, return {{"selected_index": -1, "confidence": 0.0, "reasoning": "explanation"}}"""


def _build_generation_prompt(
    sense_translations: list[str],
    sense_type: str,
    language: str = "es",
) -> str:
    """Build prompt for LLM to generate a definition."""
    language_name = _get_language_name(language)
    translations_str = ", ".join(sense_translations)

    return f"""Generate a brief {language_name} definition for a word with the meaning: {translations_str}

This is a {sense_type}.

Return JSON: {{"definition": "...", "reasoning": "explanation"}}"""


def _build_example_prompt(
    word: str,
    sense_translations: list[str],
    sense_type: str,
    language: str = "es",
) -> str:
    """Build prompt for LLM to generate an example sentence."""
    language_name = _get_language_name(language)
    translations_str = ", ".join(sense_translations)

    return f"""Generate a simple example sentence in {language_name} using the word "{word}" with the meaning: {translations_str}

This is a {sense_type}.

Also provide the English translation.

Return JSON: {{"sentence": "...", "sentence_en": "...", "reasoning": "explanation"}}"""


def _get_default_model() -> Any:
    """Get the default Gemini model.

    Raises:
        MatcherError: If API key is not set or model creation fails.
    """
    try:
        import google.generativeai as genai
    except ImportError:
        raise MatcherError("google-generativeai package is not installed")

    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise MatcherError("GOOGLE_API_KEY environment variable is not set")

    genai.configure(api_key=api_key)

    # Use stable Gemini 2.5 Flash for production reliability
    # Force JSON output to prevent slow prose responses
    return genai.GenerativeModel(
        "gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"},
    )


def match_definition(
    sense_translations: list[str],
    sense_type: str,
    candidates: list[dict],
    model: GenerativeModelProtocol | None = None,
    language: str = "es",
) -> MatchResult:
    """Match best definition or generate one.

    Core pattern (0/1/N candidates):
    - 0 candidates: LLM generates definition
    - 1 candidate: return it directly (no LLM call)
    - N candidates: LLM selects best match, or generates if none match

    Args:
        sense_translations: English translations of the sense
        sense_type: Part of speech (noun, verb, etc.)
        candidates: List of dicts with 'source' and 'definition' keys
        model: Optional LLM model for mocking in tests
        language: Target language code ('es' or 'de')

    Returns:
        MatchResult with definition, source, and confidence

    Raises:
        MatcherError: If LLM call fails or response is invalid
    """
    if model is None:
        model = _get_default_model()

    # Case 1: No candidates - generate directly
    if len(candidates) == 0:
        return _generate_definition(sense_translations, sense_type, model, language)

    # Case 2: Single candidate - return directly without LLM call
    if len(candidates) == 1:
        return MatchResult(
            definition=candidates[0]["definition"],
            source=candidates[0]["source"],
            confidence=1.0,  # Auto-selected, full confidence
        )

    # Case 3: Multiple candidates - use LLM to select
    prompt = _build_selection_prompt(sense_translations, sense_type, candidates, language)

    try:
        response = model.generate_content(prompt)
        response_data = _parse_json_response(response.text)

        # Validate response matches DefinitionMatch model
        try:
            match = DefinitionMatch(**response_data)
        except ValidationError as e:
            raise MatcherError(f"Invalid LLM response - missing selected_index or invalid format: {e}")

        # If LLM says no match, generate a new definition
        if match.selected_index == -1:
            return _generate_definition(sense_translations, sense_type, model, language)

        # Validate selected index is within bounds
        if match.selected_index < 0 or match.selected_index >= len(candidates):
            raise MatcherError(
                f"Invalid selected_index {match.selected_index} for {len(candidates)} candidates"
            )

        selected = candidates[match.selected_index]
        return MatchResult(
            definition=selected["definition"],
            source=selected["source"],
            confidence=match.confidence,
        )

    except MatcherError:
        raise
    except Exception as e:
        raise MatcherError(f"LLM call failed: {e}")


def _generate_definition(
    sense_translations: list[str],
    sense_type: str,
    model: GenerativeModelProtocol,
    language: str = "es",
) -> MatchResult:
    """Generate a definition using the LLM.

    Args:
        sense_translations: English translations of the sense
        sense_type: Part of speech
        model: LLM model to use
        language: Target language code

    Returns:
        MatchResult with generated definition and 'llm_generated' source

    Raises:
        MatcherError: If generation fails or response is invalid
    """
    prompt = _build_generation_prompt(sense_translations, sense_type, language)

    try:
        response = model.generate_content(prompt)
        response_data = _parse_json_response(response.text)

        # Validate response matches GeneratedDefinition model
        try:
            generated = GeneratedDefinition(**response_data)
        except ValidationError as e:
            raise MatcherError(f"Invalid LLM response - missing definition: {e}")

        return MatchResult(
            definition=generated.definition,
            source="llm_generated",
            confidence=None,  # Generated definitions have no confidence score
        )

    except MatcherError:
        raise
    except Exception as e:
        raise MatcherError(f"Definition generation failed: {e}")


def generate_example(
    word: str,
    sense_translations: list[str],
    sense_type: str,
    model: GenerativeModelProtocol | None = None,
    language: str = "es",
) -> ExampleResult:
    """Generate example sentence with English translation.

    Both sentence and sentence_en are REQUIRED - never None.

    Args:
        word: The word to use in the example
        sense_translations: English translations of the sense
        sense_type: Part of speech
        model: Optional LLM model for mocking in tests
        language: Target language code ('es' or 'de')

    Returns:
        ExampleResult with sentence and sentence_en

    Raises:
        MatcherError: If generation fails or response is invalid
    """
    if model is None:
        model = _get_default_model()

    prompt = _build_example_prompt(word, sense_translations, sense_type, language)

    try:
        response = model.generate_content(prompt)
        response_data = _parse_json_response(response.text)

        # Validate response matches GeneratedExample model
        try:
            generated = GeneratedExample(**response_data)
        except ValidationError as e:
            error_str = str(e).lower()
            if "sentence_en" in error_str:
                raise MatcherError(f"Invalid LLM response - missing sentence_en: {e}")
            raise MatcherError(f"Invalid LLM response: {e}")

        return ExampleResult(
            sentence=generated.sentence,
            sentence_en=generated.sentence_en,
        )

    except MatcherError:
        raise
    except Exception as e:
        raise MatcherError(f"Example generation failed: {e}")
