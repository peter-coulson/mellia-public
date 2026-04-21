"""
Tests for query-time translation filtering.

These tests verify the translation_filters module correctly filters:
- Language-specific homographs
- Grammar/metadata terms
- Self-translations
"""

import pytest

from src.config.translation_filters import (
    filter_translations,
    HOMOGRAPHS,
    GRAMMAR_TERMS,
    clear_cache,
)


class TestSpanishHomographFiltering:
    """Test Spanish homograph filtering."""

    def test_filters_pero(self):
        """'pero' should be filtered for Spanish (archaic English word)."""
        translations = ["but", "pero", "however"]
        result = filter_translations(translations, "es", source_word="pero")
        assert "pero" not in result
        assert "but" in result
        assert "however" in result

    def test_filters_si_homograph(self):
        """'si' should be filtered (musical note in English)."""
        translations = ["if", "si", "whether"]
        result = filter_translations(translations, "es", source_word="si")
        assert "si" not in result
        assert "if" in result
        assert "whether" in result

    def test_filters_musical_notes(self):
        """Musical notes (do, re, mi, sol, la) should be filtered for Spanish."""
        translations = ["do", "re", "mi", "sol", "la", "note"]
        result = filter_translations(translations, "es")
        assert "do" not in result
        assert "re" not in result
        assert "mi" not in result
        assert "sol" not in result
        assert "la" not in result
        assert "note" in result

    def test_filters_common_spanish_words(self):
        """Common Spanish words that exist in English should be filtered."""
        for homograph in ["no", "me", "se", "el", "yo", "un", "sin"]:
            translations = [homograph, "other"]
            result = filter_translations(translations, "es")
            assert homograph not in result, f"{homograph} should be filtered"
            assert "other" in result


class TestGermanHomographFiltering:
    """Test German homograph filtering - intentionally minimal.

    German "homographs" like tag, kind, art, gift are valid English words
    and should NOT be filtered. They only look like German words.
    """

    def test_preserves_valid_english_words(self):
        """English words that look like German should NOT be filtered."""
        # These are valid English translations, not German words
        translations = ["tag", "kind", "art", "gift", "will", "fast"]
        result = filter_translations(translations, "de")
        # All should be preserved - they're English words
        assert result == translations

    def test_german_has_no_homograph_filtering(self):
        """German should have empty homograph set."""
        assert HOMOGRAPHS.get("de") == set()

    def test_still_filters_grammar_terms_for_german(self):
        """Grammar terms should still be filtered for German."""
        translations = ["house", "feminine", "plural"]
        result = filter_translations(translations, "de")
        assert "house" in result
        assert "feminine" not in result
        assert "plural" not in result


class TestGrammarTermFiltering:
    """Test grammar/metadata term filtering."""

    def test_filters_gender_terms(self):
        """Gender terms should be filtered."""
        translations = ["time", "feminine", "masculine", "neuter"]
        result = filter_translations(translations, "es")
        assert "time" in result
        assert "feminine" not in result
        assert "masculine" not in result
        assert "neuter" not in result

    def test_filters_number_terms(self):
        """Number terms should be filtered."""
        translations = ["house", "singular", "plural"]
        result = filter_translations(translations, "es")
        assert "house" in result
        assert "singular" not in result
        assert "plural" not in result

    def test_filters_pos_terms(self):
        """Parts of speech should be filtered."""
        translations = ["run", "noun", "verb", "adjective"]
        result = filter_translations(translations, "es")
        assert "run" in result
        assert "noun" not in result
        assert "verb" not in result
        assert "adjective" not in result

    def test_filters_alphabet_terms(self):
        """Alphabet-related terms should be filtered."""
        translations = ["and", "alphabet", "letter", "character"]
        result = filter_translations(translations, "es")
        assert "and" in result
        assert "alphabet" not in result
        assert "letter" not in result
        assert "character" not in result

    def test_grammar_terms_work_for_all_languages(self):
        """Grammar terms should be filtered for any language."""
        translations = ["meaning", "feminine", "plural"]
        # Spanish
        result_es = filter_translations(translations, "es")
        assert "feminine" not in result_es
        # German
        result_de = filter_translations(translations, "de")
        assert "feminine" not in result_de
        # Unknown language
        result_xx = filter_translations(translations, "xx")
        assert "feminine" not in result_xx


class TestSelfTranslationFiltering:
    """Test self-translation filtering."""

    def test_filters_exact_self_translation(self):
        """Word translated as itself should be filtered."""
        translations = ["mi", "my", "mine"]
        result = filter_translations(translations, "es", source_word="mi")
        assert "mi" not in result
        assert "my" in result
        assert "mine" in result

    def test_case_insensitive_self_translation(self):
        """Self-translation filtering should be case-insensitive."""
        translations = ["HELLO", "hi", "greetings"]
        result = filter_translations(translations, "es", source_word="hello")
        assert "HELLO" not in result
        assert "hi" in result
        assert "greetings" in result

    def test_no_self_filter_without_source_word(self):
        """Without source_word, self-translation check is skipped."""
        translations = ["hello", "hi"]
        result = filter_translations(translations, "es")  # No source_word
        # Can't filter self-translation without knowing the source word
        assert "hello" in result
        assert "hi" in result


class TestPreservesValidTranslations:
    """Test that valid translations are preserved."""

    def test_preserves_valid_translations_for_si(self):
        """Valid translations for 'si' should be kept."""
        translations = ["if", "whether", "si", "yes"]
        result = filter_translations(translations, "es", source_word="si")
        assert "if" in result
        assert "whether" in result
        assert "yes" in result
        assert "si" not in result  # Filtered as homograph and self-translation

    def test_preserves_legitimate_english_words(self):
        """Legitimate English translations should not be filtered."""
        translations = ["house", "home", "dwelling", "residence"]
        result = filter_translations(translations, "es", source_word="casa")
        assert result == translations  # All should be preserved

    def test_preserves_translations_for_german(self):
        """Valid German translations should be preserved."""
        translations = ["house", "home", "building"]
        result = filter_translations(translations, "de", source_word="Haus")
        assert result == translations


class TestUnknownLanguage:
    """Test behavior with unknown language codes."""

    def test_unknown_language_only_filters_grammar_terms(self):
        """Unknown language should still filter grammar terms."""
        translations = ["meaning", "feminine", "plural"]
        result = filter_translations(translations, "fr")  # French not in HOMOGRAPHS
        assert "meaning" in result
        assert "feminine" not in result
        assert "plural" not in result

    def test_unknown_language_skips_homographs(self):
        """Unknown language should not filter any homographs."""
        # Spanish homograph 'pero' should NOT be filtered for French
        translations = ["pero", "other"]
        result = filter_translations(translations, "fr")
        assert "pero" in result  # Not filtered because French not in HOMOGRAPHS


class TestEdgeCases:
    """Test edge cases."""

    def test_empty_translations(self):
        """Empty list should return empty list."""
        result = filter_translations([], "es")
        assert result == []

    def test_none_handling(self):
        """None translations should be handled gracefully."""
        # The function expects a list, but should handle edge cases
        result = filter_translations([], "es", source_word=None)
        assert result == []

    def test_mixed_case_filtering(self):
        """Filtering should be case-insensitive."""
        translations = ["PERO", "But", "however"]
        result = filter_translations(translations, "es", source_word="pero")
        assert "PERO" not in result  # Case-insensitive homograph
        assert "But" in result
        assert "however" in result

    def test_all_translations_filtered(self):
        """If all translations are filtered, return empty list."""
        translations = ["pero", "si", "no"]
        result = filter_translations(translations, "es")
        assert result == []


class TestCacheClearing:
    """Test cache functionality."""

    def test_clear_cache_succeeds(self):
        """Cache clearing should not raise errors."""
        # Call filter to populate cache
        filter_translations(["test"], "es")
        # Clear cache
        clear_cache()
        # Should still work after clearing
        result = filter_translations(["test"], "es")
        assert result == ["test"]


class TestConfigConstants:
    """Test that config constants are properly defined."""

    def test_spanish_homographs_defined(self):
        """Spanish homographs should be defined."""
        assert "es" in HOMOGRAPHS
        assert len(HOMOGRAPHS["es"]) > 0
        assert "pero" in HOMOGRAPHS["es"]

    def test_german_homographs_empty(self):
        """German homographs should be empty (valid English words not filtered)."""
        assert "de" in HOMOGRAPHS
        assert len(HOMOGRAPHS["de"]) == 0

    def test_grammar_terms_defined(self):
        """Grammar terms should be defined."""
        assert len(GRAMMAR_TERMS) > 0
        assert "feminine" in GRAMMAR_TERMS
        assert "alphabet" in GRAMMAR_TERMS


class TestEmptyTranslationsAfterFiltering:
    """
    Test behavior when all translations are filtered out.

    These tests document the expected behavior that senses with
    empty translations after filtering should be skipped by callers.
    """

    def test_all_homographs_returns_empty(self):
        """Translations of only homographs should return empty list."""
        # A sense with only Spanish homographs as translations
        translations = ["pero", "si", "no", "me"]
        result = filter_translations(translations, "es")
        assert result == []

    def test_all_grammar_terms_returns_empty(self):
        """Translations of only grammar terms should return empty list."""
        translations = ["feminine", "singular", "noun"]
        result = filter_translations(translations, "es")
        assert result == []

    def test_self_translation_only_returns_empty(self):
        """If only translation is the word itself, return empty."""
        translations = ["casa"]
        result = filter_translations(translations, "es", source_word="casa")
        assert result == []

    def test_mixed_filtered_returns_empty(self):
        """Mixed filtered content (homograph + grammar + self) returns empty."""
        translations = ["pero", "feminine", "el"]
        result = filter_translations(translations, "es", source_word="el")
        assert result == []

    def test_german_only_grammar_terms_returns_empty(self):
        """German sense with only grammar terms returns empty."""
        translations = ["feminine", "plural", "noun"]
        result = filter_translations(translations, "de")
        assert result == []

    def test_partial_filter_preserves_valid(self):
        """When some translations are valid, they are preserved."""
        translations = ["but", "pero", "however", "feminine"]
        result = filter_translations(translations, "es")
        # pero (homograph) and feminine (grammar) filtered
        assert result == ["but", "however"]

    def test_callers_should_skip_empty_results(self):
        """
        Document expected caller behavior: skip senses with empty translations.

        When filter_translations returns [], the calling code should:
        - service.py: skip adding to result list (continue)
        - queue/service.py: try next candidate sense
        - routes/queue.py: skip adding to senses list (continue)

        This ensures no orphan senses with empty data reach the frontend.
        """
        # This is a documentation test - verifying the contract
        result = filter_translations(["pero", "si"], "es")
        assert result == []
        # Callers check: if not translations: continue
