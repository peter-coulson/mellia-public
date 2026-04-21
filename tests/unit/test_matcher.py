"""
Tests for enrichment matcher logic.

The matcher is responsible for:
1. Selecting definitions from candidates when available
2. Triggering LLM generation when no candidates match
3. Generating examples with translations

These tests define the contract that the matcher implementation must satisfy.
"""

import json
from dataclasses import dataclass
from typing import Any

import pytest

# Expected Pydantic models that will be implemented
# from src.enrichment.models import DefinitionMatch, GeneratedDefinition, GeneratedExample
# from src.enrichment.matcher import match_definition, generate_example


# Mock classes for testing LLM behavior
@dataclass
class MockResponse:
    """Mock response from LLM API."""

    text: str


class MockGenerativeModel:
    """Mock for google.generativeai.GenerativeModel."""

    def __init__(self, responses: list[dict]):
        """Initialize with list of response dicts to return in sequence."""
        self.responses = responses
        self.call_count = 0
        self.call_history: list[str] = []

    def generate_content(self, prompt: str, **kwargs) -> MockResponse:
        """Return next configured response."""
        self.call_history.append(prompt)
        response = self.responses[self.call_count % len(self.responses)]
        self.call_count += 1
        return MockResponse(text=json.dumps(response))


class TestDefinitionMatch:
    """Tests for DefinitionMatch Pydantic model."""

    def test_definition_match_valid(self):
        """DefinitionMatch accepts valid data."""
        from src.enrichment.models import DefinitionMatch

        match = DefinitionMatch(
            selected_index=0,
            confidence=0.95,
            reasoning="Strong semantic overlap",
        )
        assert match.selected_index == 0
        assert match.confidence == 0.95
        assert match.reasoning == "Strong semantic overlap"

    def test_definition_match_none_selected(self):
        """DefinitionMatch allows selected_index=-1 for no match."""
        from src.enrichment.models import DefinitionMatch

        match = DefinitionMatch(
            selected_index=-1,
            confidence=0.0,
            reasoning="None of the candidates match the sense",
        )
        assert match.selected_index == -1
        assert match.confidence == 0.0

    def test_definition_match_validates_confidence_range(self):
        """DefinitionMatch validates confidence is 0.0-1.0."""
        from pydantic import ValidationError

        from src.enrichment.models import DefinitionMatch

        with pytest.raises(ValidationError):
            DefinitionMatch(
                selected_index=0,
                confidence=1.5,  # Invalid: > 1.0
                reasoning="test",
            )

        with pytest.raises(ValidationError):
            DefinitionMatch(
                selected_index=0,
                confidence=-0.1,  # Invalid: < 0.0
                reasoning="test",
            )


class TestGeneratedDefinition:
    """Tests for GeneratedDefinition Pydantic model."""

    def test_generated_definition_valid(self):
        """GeneratedDefinition accepts valid data."""
        from src.enrichment.models import GeneratedDefinition

        generated = GeneratedDefinition(
            definition="Edificio destinado a vivienda humana",
            reasoning="Created definition based on translations: house, home",
        )
        assert "Edificio" in generated.definition
        assert generated.reasoning is not None

    def test_generated_definition_requires_definition(self):
        """GeneratedDefinition requires non-empty definition."""
        from pydantic import ValidationError

        from src.enrichment.models import GeneratedDefinition

        with pytest.raises(ValidationError):
            GeneratedDefinition(
                definition="",  # Invalid: empty
                reasoning="test",
            )


class TestGeneratedExample:
    """Tests for GeneratedExample Pydantic model."""

    def test_generated_example_valid(self):
        """GeneratedExample accepts valid data with both sentence and sentence_en."""
        from src.enrichment.models import GeneratedExample

        example = GeneratedExample(
            sentence="La casa tiene tres dormitorios.",
            sentence_en="The house has three bedrooms.",
            reasoning="Natural example using 'house' meaning",
        )
        assert example.sentence == "La casa tiene tres dormitorios."
        assert example.sentence_en == "The house has three bedrooms."

    def test_generated_example_requires_sentence_en(self):
        """GeneratedExample requires sentence_en (never None)."""
        from pydantic import ValidationError

        from src.enrichment.models import GeneratedExample

        with pytest.raises(ValidationError):
            GeneratedExample(
                sentence="La casa es grande",
                sentence_en=None,  # Invalid: required
                reasoning="test",
            )

    def test_generated_example_requires_both_sentences(self):
        """GeneratedExample requires both sentence and sentence_en."""
        from pydantic import ValidationError

        from src.enrichment.models import GeneratedExample

        with pytest.raises(ValidationError):
            GeneratedExample(
                sentence="",  # Invalid: empty
                sentence_en="The house is big",
                reasoning="test",
            )


class TestMatchDefinitionSingleCandidate:
    """Tests for match_definition with single candidate."""

    def test_single_candidate_returns_without_llm_call(self):
        """When only one candidate exists, return it without LLM call."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([])  # Should not be called

        result = match_definition(
            sense_translations=["house", "home"],
            sense_type="noun",
            candidates=[
                {"source": "rae", "definition": "Edificio para habitar."}
            ],
            model=mock_model,
        )

        assert mock_model.call_count == 0, "LLM should not be called for single candidate"
        assert result.definition == "Edificio para habitar."
        assert result.source == "rae"
        assert result.confidence == 1.0  # Auto-selected, so full confidence

    def test_single_candidate_preserves_source(self):
        """Single candidate result preserves the source information."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([])

        result = match_definition(
            sense_translations=["time", "period"],
            sense_type="noun",
            candidates=[
                {"source": "duden", "definition": "Zeitspanne, in der etwas geschieht"}
            ],
            model=mock_model,
        )

        assert result.source == "duden"


class TestMatchDefinitionMultipleCandidates:
    """Tests for match_definition with multiple candidates."""

    def test_multiple_candidates_triggers_llm_selection(self):
        """When multiple candidates exist, LLM selects best match."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            {
                "selected_index": 1,
                "confidence": 0.85,
                "reasoning": "Second definition better matches 'time' translation",
            }
        ])

        result = match_definition(
            sense_translations=["time", "period"],
            sense_type="noun",
            candidates=[
                {"source": "rae", "definition": "Estado atmosferico"},
                {"source": "rae", "definition": "Magnitud fisica para medir duracion"},
            ],
            model=mock_model,
        )

        assert mock_model.call_count == 1, "LLM should be called once for selection"
        assert result.definition == "Magnitud fisica para medir duracion"
        assert result.confidence == 0.85
        assert result.source == "rae"

    def test_llm_prompt_includes_translations(self):
        """LLM prompt includes sense translations for context."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            {"selected_index": 0, "confidence": 0.9, "reasoning": "Good match"}
        ])

        match_definition(
            sense_translations=["weather", "time"],
            sense_type="noun",
            candidates=[
                {"source": "rae", "definition": "Estado de la atmosfera"},
                {"source": "rae", "definition": "Magnitud para medir duracion"},
            ],
            model=mock_model,
        )

        prompt = mock_model.call_history[0]
        assert "weather" in prompt or "time" in prompt, "Prompt should include translations"

    def test_llm_prompt_includes_part_of_speech(self):
        """LLM prompt includes part of speech for disambiguation."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            {"selected_index": 0, "confidence": 0.9, "reasoning": "Good match"}
        ])

        match_definition(
            sense_translations=["run"],
            sense_type="verb",
            candidates=[
                {"source": "rae", "definition": "Moverse rapidamente"},
                {"source": "rae", "definition": "Una carrera o competencia"},
            ],
            model=mock_model,
        )

        prompt = mock_model.call_history[0]
        assert "verb" in prompt.lower(), "Prompt should include part of speech"


class TestMatchDefinitionNoneMatch:
    """Tests for match_definition when LLM says no candidate matches."""

    def test_llm_none_match_triggers_generation(self):
        """When LLM returns selected_index=-1, generate new definition."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            # First call: selection returns "none match"
            {"selected_index": -1, "confidence": 0.0, "reasoning": "None match the sense"},
            # Second call: generation
            {
                "definition": "Instrumento de cuerda pulsada",
                "reasoning": "Generated based on translations: guitar",
            },
        ])

        result = match_definition(
            sense_translations=["guitar"],
            sense_type="noun",
            candidates=[
                {"source": "rae", "definition": "Persona que toca"},  # Wrong meaning
                {"source": "rae", "definition": "Tipo de musica"},    # Also wrong
            ],
            model=mock_model,
        )

        assert mock_model.call_count == 2, "Should make selection + generation calls"
        assert result.definition == "Instrumento de cuerda pulsada"
        assert result.source == "llm_generated"

    def test_generated_definition_has_llm_source(self):
        """Generated definitions have source='llm_generated'."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            {"selected_index": -1, "confidence": 0.0, "reasoning": "None match"},
            {"definition": "Una nueva definicion", "reasoning": "Generated"},
        ])

        result = match_definition(
            sense_translations=["something"],
            sense_type="noun",
            candidates=[
                {"source": "rae", "definition": "Wrong meaning"},
                {"source": "rae", "definition": "Another wrong meaning"},
            ],
            model=mock_model,
        )

        assert result.source == "llm_generated"
        assert result.confidence is None  # Generated definitions have no confidence score


class TestMatchDefinitionZeroCandidates:
    """Tests for match_definition with no candidates."""

    def test_zero_candidates_triggers_generation(self):
        """When no candidates exist, directly generate definition."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            {
                "definition": "Animal domestico felino",
                "reasoning": "Generated for 'cat' translation",
            }
        ])

        result = match_definition(
            sense_translations=["cat"],
            sense_type="noun",
            candidates=[],
            model=mock_model,
        )

        assert mock_model.call_count == 1, "Should only call generation, not selection"
        assert result.definition == "Animal domestico felino"
        assert result.source == "llm_generated"

    def test_zero_candidates_generation_includes_language_context(self):
        """Generation prompt includes target language for proper output."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([
            {"definition": "Ein Haustier", "reasoning": "German definition"}
        ])

        match_definition(
            sense_translations=["cat"],
            sense_type="noun",
            candidates=[],
            model=mock_model,
            language="de",
        )

        prompt = mock_model.call_history[0]
        assert "german" in prompt.lower() or "de" in prompt.lower()


class TestGenerateExample:
    """Tests for generate_example function."""

    def test_generate_example_produces_both_sentences(self):
        """generate_example returns both sentence and sentence_en."""
        from src.enrichment.matcher import generate_example

        mock_model = MockGenerativeModel([
            {
                "sentence": "Mi casa tiene un jardin bonito.",
                "sentence_en": "My house has a beautiful garden.",
                "reasoning": "Natural example for 'house' meaning",
            }
        ])

        result = generate_example(
            word="casa",
            sense_translations=["house", "home"],
            sense_type="noun",
            model=mock_model,
            language="es",
        )

        assert result.sentence == "Mi casa tiene un jardin bonito."
        assert result.sentence_en == "My house has a beautiful garden."
        assert result.sentence_en is not None, "sentence_en must NEVER be None"

    def test_generate_example_for_german(self):
        """generate_example works for German."""
        from src.enrichment.matcher import generate_example

        mock_model = MockGenerativeModel([
            {
                "sentence": "Das Haus steht am Berg.",
                "sentence_en": "The house is on the mountain.",
                "reasoning": "German example for 'house'",
            }
        ])

        result = generate_example(
            word="Haus",
            sense_translations=["house"],
            sense_type="noun",
            model=mock_model,
            language="de",
        )

        assert "Haus" in result.sentence
        assert result.sentence_en is not None

    def test_generate_example_uses_word_in_sentence(self):
        """Generated example includes the target word."""
        from src.enrichment.matcher import generate_example

        mock_model = MockGenerativeModel([
            {
                "sentence": "Necesito mas tiempo para terminar.",
                "sentence_en": "I need more time to finish.",
                "reasoning": "Uses 'tiempo' naturally",
            }
        ])

        result = generate_example(
            word="tiempo",
            sense_translations=["time"],
            sense_type="noun",
            model=mock_model,
            language="es",
        )

        assert "tiempo" in result.sentence.lower()


class TestInvalidLLMResponses:
    """Tests for handling invalid LLM responses gracefully."""

    def test_missing_selected_index_raises_error(self):
        """Invalid LLM response (missing selected_index) is handled."""
        from src.enrichment.matcher import MatcherError, match_definition

        mock_model = MockGenerativeModel([
            {
                # Missing selected_index
                "confidence": 0.9,
                "reasoning": "Good match",
            }
        ])

        with pytest.raises(MatcherError) as exc_info:
            match_definition(
                sense_translations=["house"],
                sense_type="noun",
                candidates=[
                    {"source": "rae", "definition": "Edificio"},
                    {"source": "rae", "definition": "Otra definicion"},
                ],
                model=mock_model,
            )

        assert "selected_index" in str(exc_info.value).lower()

    def test_missing_definition_in_generation_raises_error(self):
        """Invalid generation response (missing definition) is handled."""
        from src.enrichment.matcher import MatcherError, match_definition

        mock_model = MockGenerativeModel([
            {
                # Missing definition field
                "reasoning": "Generated something",
            }
        ])

        with pytest.raises(MatcherError) as exc_info:
            match_definition(
                sense_translations=["house"],
                sense_type="noun",
                candidates=[],  # Force generation path
                model=mock_model,
            )

        assert "definition" in str(exc_info.value).lower()

    def test_invalid_json_raises_error(self):
        """Non-JSON LLM response is handled gracefully."""
        from src.enrichment.matcher import MatcherError, match_definition

        # Create mock that returns invalid JSON
        class InvalidJsonModel:
            call_count = 0

            def generate_content(self, prompt: str, **kwargs) -> MockResponse:
                self.call_count += 1
                return MockResponse(text="This is not JSON")

        with pytest.raises(MatcherError) as exc_info:
            match_definition(
                sense_translations=["house"],
                sense_type="noun",
                candidates=[
                    {"source": "rae", "definition": "Edificio"},
                    {"source": "rae", "definition": "Otra definicion"},
                ],
                model=InvalidJsonModel(),
            )

        assert "json" in str(exc_info.value).lower() or "parse" in str(exc_info.value).lower()

    def test_missing_sentence_en_in_example_raises_error(self):
        """Invalid example response (missing sentence_en) is handled."""
        from src.enrichment.matcher import MatcherError, generate_example

        mock_model = MockGenerativeModel([
            {
                "sentence": "La casa es grande.",
                # Missing sentence_en
                "reasoning": "Example without translation",
            }
        ])

        with pytest.raises(MatcherError) as exc_info:
            generate_example(
                word="casa",
                sense_translations=["house"],
                sense_type="noun",
                model=mock_model,
                language="es",
            )

        assert "sentence_en" in str(exc_info.value).lower()


class TestMatcherResultTypes:
    """Tests for MatcherResult return types."""

    def test_match_result_has_all_fields(self):
        """MatchResult contains all expected fields."""
        from src.enrichment.matcher import match_definition

        mock_model = MockGenerativeModel([])

        result = match_definition(
            sense_translations=["house"],
            sense_type="noun",
            candidates=[{"source": "rae", "definition": "Edificio para habitar"}],
            model=mock_model,
        )

        # Check required fields exist
        assert hasattr(result, "definition")
        assert hasattr(result, "source")
        assert hasattr(result, "confidence")

    def test_example_result_has_all_fields(self):
        """ExampleResult contains all expected fields."""
        from src.enrichment.matcher import generate_example

        mock_model = MockGenerativeModel([
            {
                "sentence": "La casa es grande.",
                "sentence_en": "The house is big.",
                "reasoning": "Simple example",
            }
        ])

        result = generate_example(
            word="casa",
            sense_translations=["house"],
            sense_type="noun",
            model=mock_model,
            language="es",
        )

        # Check required fields exist
        assert hasattr(result, "sentence")
        assert hasattr(result, "sentence_en")
        assert result.sentence_en is not None
