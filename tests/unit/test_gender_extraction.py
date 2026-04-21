"""
Tests for grammatical gender extraction from Wiktionary entries.

Gender data is extracted from:
1. head_templates[0].args["1"] or args["g"] - primary source
2. senses[x].tags containing "masculine"/"feminine" - fallback

Supports:
- m (masculine), f (feminine), n (neuter for German)
- mf (masculine/feminine), m-p (masculine plural), f-p (feminine plural)
"""

import pytest

from src.dictionary.gender import extract_gender


class TestExtractGenderFromHeadTemplates:
    """Test extraction from head_templates args."""

    def test_extract_masculine_from_args_1(self):
        """Extract 'm' from head_templates[0].args["1"]."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "m"}}
            ],
        }
        assert extract_gender(entry) == "m"

    def test_extract_feminine_from_args_g(self):
        """Extract 'f' from head_templates[0].args["g"]."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"g": "f"}}
            ],
        }
        assert extract_gender(entry) == "f"

    def test_extract_masculine_feminine_mf(self):
        """Extract 'mf' (both genders) from args."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "mf"}}
            ],
        }
        assert extract_gender(entry) == "mf"

    def test_extract_masculine_plural_m_p(self):
        """Extract 'm-p' (masculine plural) from args."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "m-p"}}
            ],
        }
        assert extract_gender(entry) == "m-p"

    def test_extract_feminine_plural_f_p(self):
        """Extract 'f-p' (feminine plural) from args."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "f-p"}}
            ],
        }
        assert extract_gender(entry) == "f-p"

    def test_extract_neuter_german(self):
        """Extract 'n' (neuter) for German nouns."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "n"}}
            ],
        }
        assert extract_gender(entry) == "n"

    def test_args_1_takes_precedence_over_g(self):
        """If both args["1"] and args["g"] exist, prefer args["1"]."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "m", "g": "f"}}
            ],
        }
        assert extract_gender(entry) == "m"


class TestExtractGenderFromSenseTags:
    """Test fallback extraction from senses[x].tags."""

    def test_fallback_masculine_from_tags(self):
        """Extract masculine from sense tags when head_templates unavailable."""
        entry = {
            "pos": "noun",
            "senses": [
                {"tags": ["masculine", "singular"]}
            ],
        }
        assert extract_gender(entry) == "m"

    def test_fallback_feminine_from_tags(self):
        """Extract feminine from sense tags."""
        entry = {
            "pos": "noun",
            "senses": [
                {"tags": ["feminine"]}
            ],
        }
        assert extract_gender(entry) == "f"

    def test_fallback_neuter_from_tags(self):
        """Extract neuter from sense tags (German)."""
        entry = {
            "pos": "noun",
            "senses": [
                {"tags": ["neuter"]}
            ],
        }
        assert extract_gender(entry) == "n"

    def test_head_templates_takes_precedence(self):
        """head_templates should take precedence over sense tags."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "f"}}
            ],
            "senses": [
                {"tags": ["masculine"]}
            ],
        }
        assert extract_gender(entry) == "f"

    def test_first_sense_with_gender_wins(self):
        """Use gender from first sense that has one."""
        entry = {
            "pos": "noun",
            "senses": [
                {"tags": ["other"]},
                {"tags": ["masculine"]},
                {"tags": ["feminine"]},
            ],
        }
        assert extract_gender(entry) == "m"


class TestNonNounPOS:
    """Test that non-noun parts of speech return None."""

    def test_verb_returns_none(self):
        """Verbs have no inherent gender."""
        entry = {
            "pos": "verb",
            "head_templates": [
                {"args": {"1": "m"}}  # Even if present, ignore
            ],
        }
        assert extract_gender(entry) is None

    def test_adjective_returns_none(self):
        """Adjectives have no inherent gender (they agree with nouns)."""
        entry = {
            "pos": "adj",
            "head_templates": [
                {"args": {"1": "mf"}}
            ],
        }
        assert extract_gender(entry) is None

    def test_adverb_returns_none(self):
        """Adverbs have no gender."""
        entry = {
            "pos": "adv",
        }
        assert extract_gender(entry) is None

    def test_preposition_returns_none(self):
        """Prepositions have no gender."""
        entry = {
            "pos": "prep",
        }
        assert extract_gender(entry) is None


class TestEdgeCases:
    """Test edge cases and malformed data."""

    def test_empty_entry(self):
        """Empty entry returns None."""
        assert extract_gender({}) is None

    def test_noun_without_gender_data(self):
        """Noun without any gender data returns None."""
        entry = {
            "pos": "noun",
            "senses": [
                {"glosses": ["a thing"]}
            ],
        }
        assert extract_gender(entry) is None

    def test_empty_head_templates(self):
        """Empty head_templates list."""
        entry = {
            "pos": "noun",
            "head_templates": [],
        }
        assert extract_gender(entry) is None

    def test_head_template_no_args(self):
        """head_template without args dict."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"name": "es-noun"}
            ],
        }
        assert extract_gender(entry) is None

    def test_empty_senses(self):
        """Empty senses list."""
        entry = {
            "pos": "noun",
            "senses": [],
        }
        assert extract_gender(entry) is None

    def test_sense_without_tags(self):
        """Sense without tags field."""
        entry = {
            "pos": "noun",
            "senses": [
                {"glosses": ["meaning"]}
            ],
        }
        assert extract_gender(entry) is None

    def test_invalid_gender_code_ignored(self):
        """Unknown gender codes are ignored."""
        entry = {
            "pos": "noun",
            "head_templates": [
                {"args": {"1": "xyz"}}
            ],
        }
        assert extract_gender(entry) is None

    def test_proper_noun_with_gender(self):
        """Proper nouns can have gender."""
        entry = {
            "pos": "name",  # proper noun
            "head_templates": [
                {"args": {"1": "m"}}
            ],
        }
        # proper nouns should also get gender extracted
        assert extract_gender(entry) == "m"

    def test_noun_pos_variants(self):
        """Various noun POS values should work."""
        for pos in ["noun", "name", "proper noun"]:
            entry = {
                "pos": pos,
                "head_templates": [
                    {"args": {"1": "f"}}
                ],
            }
            assert extract_gender(entry) == "f", f"Failed for pos={pos}"
