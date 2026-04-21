"""
Translation Filters Configuration

Central configuration for query-time translation filtering.
These filters can be updated without database reload - changes take effect immediately.

Architecture:
- Load time (sense_grouping.py): Structural filtering (pos=character, cross-references)
- Query time (this file): Config-based filtering (homographs, grammar terms)

The query-time filtering serves as an additional layer that can be adjusted
without needing to reload the entire dictionary.
"""

from functools import lru_cache


# =============================================================================
# HOMOGRAPHS: Per-language words to filter
# =============================================================================
# These are words in the target language that also exist in English but with
# different meanings. Including them as translations confuses learners.

HOMOGRAPHS: dict[str, set[str]] = {
    # Spanish homographs: Spanish words that mistakenly appear as English translations.
    # These confuse learners because they look like Spanish, not English.
    "es": {
        "pero",  # Spanish: "but" - archaic English word, confusing for learners
        "si",    # Spanish: "if" - musical note in English
        "no",    # Spanish: "no" - same meaning, not useful as translation
        "me",    # Spanish: direct object "me" - same in English
        "se",    # Spanish: reflexive pronoun - musical note in English
        "la",    # Spanish: "the" (fem) - musical note in English
        "el",    # Spanish: "the" (masc) - abbreviation for elevated
        "yo",    # Spanish: "I" - informal greeting in English
        "un",    # Spanish: "a/an" - UN abbreviation in English
        "sin",   # Spanish: "without" - trigonometric function in English
        "sol",   # Spanish: "sun" - musical note in English
        "re",    # Spanish: prefix - musical note in English
        "do",    # Spanish: from "dar" - musical note / auxiliary verb in English
        "mi",    # Spanish: "my" - musical note in English
    },

    # German: Filter German function words that leak into translations.
    # Words like "tag", "kind", "art", "gift" are valid English - keep them.
    # But German articles, pronouns, verbs leak through and must be filtered.
    "de": set(),  # See GERMAN_FUNCTION_WORDS below for German-specific filtering
}


# =============================================================================
# GERMAN FUNCTION WORDS: German words that leak into "English" translations
# =============================================================================
# The German dictionary (from English Wiktionary) has German function words
# appearing as translations due to cross-references, gloss extraction, etc.
# These are clearly German, not English, and must be filtered.

GERMAN_FUNCTION_WORDS: set[str] = {
    # Articles and demonstratives
    "der", "die", "das", "den", "dem", "des",
    "ein", "eine", "einer", "einem", "einen", "eines",
    "dieser", "diese", "dieses", "diesen", "diesem",

    # Personal pronouns
    "ich", "du", "er", "sie", "es", "wir", "ihr",
    "mich", "dich", "sich", "uns", "euch",
    "mir", "dir", "ihm", "ihnen",
    "mein", "meine", "meiner", "meinem", "meinen", "meines",
    "dein", "deine", "deiner", "deinem", "deinen", "deines",
    "sein", "seine", "seiner", "seinem", "seinen", "seines",
    "unser", "unsere", "unserer", "unserem", "unseren", "unseres",

    # Common verbs (infinitives that leak as "translations")
    "haben", "sein", "werden", "können", "müssen", "sollen", "wollen",
    "machen", "gehen", "kommen", "sehen", "geben", "nehmen", "finden",
    "lassen", "stehen", "bleiben", "liegen", "halten", "bringen",
    "sprechen", "fahren", "laufen", "fallen", "tun", "wissen",
    "sagen", "denken", "glauben", "heißen", "kennen", "mögen",
    "spielen", "arbeiten", "leben", "lernen", "schreiben", "lesen",

    # Prepositions (note: "in" is also English, but context usually makes it clear)
    # Keeping "in" out since it's common English
    "an", "auf", "zu", "von", "mit", "bei", "für", "aus",
    "nach", "über", "unter", "vor", "zwischen", "durch", "gegen",

    # Conjunctions and particles
    "und", "oder", "aber", "denn", "weil", "dass", "wenn", "als",
    "so", "auch", "noch", "schon", "nur", "doch", "ja", "nein",
}


# =============================================================================
# GRAMMAR TERMS: Universal grammar/metadata terms to filter
# =============================================================================
# These describe word structure or grammatical properties, not meanings.
# They often appear in glosses like "feminine singular definite article".

GRAMMAR_TERMS: set[str] = {
    # Grammatical gender and number
    "feminine", "masculine", "neuter",
    "singular", "plural",

    # Parts of speech
    "noun", "verb", "adjective", "adverb", "pronoun", "preposition",
    "conjunction", "interjection", "article", "determiner", "particle",

    # Grammatical cases
    "nominative", "accusative", "dative", "genitive", "ablative",

    # Alphabet/letter descriptions
    "alphabet", "letter", "character",

    # Greek/Hebrew letter names and language labels
    # These appear as translations for short words that share spelling with
    # Greek/Hebrew letter names (e.g., "mi" → "greek", "mu" for Greek letter μ)
    # Filter these to show common meanings instead.
    "greek", "hebrew",
    "alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta",
    "iota", "kappa", "lambda", "mu", "nu", "xi", "omicron", "pi", "rho",
    "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega",
    "aleph", "beth", "gimel", "dalet", "he", "vav", "zayin", "heth",
    "teth", "yod", "kaph", "lamed", "mem", "nun", "samekh", "ayin",
    "pe", "tsade", "qoph", "resh", "shin", "tav",

    # Grammar terms
    "definite", "indefinite", "auxiliary", "modal",
    "infinitive", "gerund", "participle", "imperative",
    "reflexive", "transitive", "intransitive",

    # Verb moods and tenses (from audit)
    "indicative", "subjunctive", "subjunctive i",

    # Number types (from audit)
    "cardinal number", "ordinal number",

    # Usage/register markers (from audit)
    "regional", "dated", "often", "used",
    "intensifier", "unstressed", "personal",

    # Phrase/structure types (from audit)
    # Note: "tag" removed - valid English word (German: Tag = day)
    "tag question", "set phrase", "pronominal adverb",
}


# =============================================================================
# DOMAIN LABELS: Subject/field labels to filter
# =============================================================================
# These describe the domain/field of a sense, not actual English meanings.
# They often appear in dictionary glosses like "mathematics: the sum of...".

DOMAIN_LABELS: set[str] = {
    # Sciences
    "mathematics", "physics", "chemistry", "biology", "geology",
    "geography", "astronomy", "zoology", "anatomy", "medicine",
    "phonetics", "linguistics",

    # Arts and media
    # Note: "art" removed - valid English word (German: Art = type/kind)
    "music", "theater", "film", "television", "literature",
    "architecture", "heraldry", "broadcasting",

    # Professional fields
    "law", "politics", "government", "finance", "economics",
    "commerce", "computing", "internet", "web", "engineering",

    # Sports and activities
    "sports", "exercise", "bodybuilding", "chess", "card game",

    # Other domains
    "cooking", "nautical", "transport", "military", "religion",
    "rhetoric", "science fiction",

    # Phonetic metadata (should not appear as translations)
    "paroxytone", "penultimate", "syllable",
}


@lru_cache(maxsize=16)
def _get_filter_set(language: str) -> set[str]:
    """
    Get combined filter set for a language (cached for performance).

    Combines:
    - Language-specific homographs
    - Universal grammar terms
    - Universal domain labels
    - German function words (for German only)
    """
    homographs = HOMOGRAPHS.get(language, set())
    base_set = homographs | GRAMMAR_TERMS | DOMAIN_LABELS

    # Add German-specific function word filtering
    if language == "de":
        return base_set | GERMAN_FUNCTION_WORDS

    return base_set


def filter_translations(
    translations: list[str],
    language: str,
    source_word: str | None = None,
) -> list[str]:
    """
    Filter translations to remove problematic entries.

    Removes:
    1. Language-specific homographs (words that exist in both languages)
    2. Universal grammar/metadata terms
    3. Domain labels (subject/field indicators like "mathematics", "law")
    4. Self-translations (word translated as itself)

    Args:
        translations: List of translation strings to filter
        language: Language code (e.g., 'es', 'de')
        source_word: The source word being translated (to exclude self-translations)

    Returns:
        Filtered list of translations

    Example:
        >>> filter_translations(["but", "pero", "however"], "es", "pero")
        ["but", "however"]
        >>> filter_translations(["time", "feminine"], "es", "hora")
        ["time"]
        >>> filter_translations(["line", "mathematics"], "es", "línea")
        ["line"]
    """
    if not translations:
        return translations

    filter_set = _get_filter_set(language)
    source_lower = source_word.lower() if source_word else None

    result = []
    for trans in translations:
        trans_lower = trans.lower()

        # Skip homographs and grammar terms
        if trans_lower in filter_set:
            continue

        # Skip self-translations
        if source_lower and trans_lower == source_lower:
            continue

        result.append(trans)

    return result


def clear_cache() -> None:
    """
    Clear the filter set cache.

    Call this after modifying HOMOGRAPHS or GRAMMAR_TERMS to ensure
    changes take effect immediately.
    """
    _get_filter_set.cache_clear()
