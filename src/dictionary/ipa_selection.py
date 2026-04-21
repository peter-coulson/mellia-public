"""
IPA Selection

Selects the best pronunciation (IPA) based on user's language and regional preference.

Spanish has significant regional variation:
- Colombian/Mexican: seseante, yeísta
- Rioplatense: seseante, sheísta/zheísta
- Peninsular: distinción (no seseante), yeísta

The select_ipa function scores pronunciations based on:
1. Positive matches with preferred tags
2. Negative matches with penalized tags
3. Falls back to any available IPA if all options are penalized
"""

from src.config.languages import get_ipa_profile


def select_ipa(sounds: list[dict], language: str, region: str) -> str | None:
    """
    Select best IPA pronunciation for given language/region.

    Profiles are defined in IPA_PROFILES dict in languages.py.
    Falls back to any available IPA if all options are penalized.

    Args:
        sounds: List of sound dicts from wiktextract entry, each with 'ipa' and 'tags'
        language: Language code ('es', 'de')
        region: Regional variant ('colombian', 'mexican', 'peninsular', etc.)

    Returns:
        Best matching IPA string, or None if no sounds available

    Examples:
        >>> sounds = [
        ...     {"ipa": "/ʝaˈmaɾ/", "tags": ["seseante", "yeísta"]},
        ...     {"ipa": "/ʎaˈmaɾ/", "tags": ["no seseante", "yeísta"]},
        ... ]
        >>> select_ipa(sounds, "es", "colombian")
        '/ʝaˈmaɾ/'
        >>> select_ipa(sounds, "es", "peninsular")
        '/ʎaˈmaɾ/'
    """
    if not sounds:
        return None

    profile = get_ipa_profile(language, region)

    def score(sound: dict) -> int:
        """Score a sound based on preference profile."""
        # Combine tags and raw_tags
        tags = set(sound.get('tags', []) + sound.get('raw_tags', []))

        # Check penalties first
        for penalty_tag in profile.get('penalize', []):
            if penalty_tag in tags:
                return -1

        # Score by preference order (earlier = higher score)
        for i, pref_tags in enumerate(profile.get('prefer', [])):
            if all(t in tags for t in pref_tags):
                return 10 - i  # Higher score for earlier preferences

        return 4  # Neutral/untagged pronunciation

    # Score all sounds that have IPA
    scored = [(score(s), s.get('ipa')) for s in sounds if s.get('ipa')]

    if not scored:
        return None

    # Prefer positive scores, but fall back to penalized if nothing else
    positive = [(sc, ipa) for sc, ipa in scored if sc > 0]
    if positive:
        return max(positive, key=lambda x: x[0])[1]

    # Fallback: return first available IPA (better than nothing)
    return scored[0][1]


def get_all_ipa(sounds: list[dict]) -> list[str]:
    """
    Get all IPA pronunciations from sounds list.

    Useful for displaying all variants to user.
    """
    return [s.get('ipa') for s in sounds if s.get('ipa')]


def get_ipa_with_tags(sounds: list[dict]) -> list[dict]:
    """
    Get all IPA pronunciations with their tags.

    Returns list of {"ipa": str, "tags": list[str]} dicts.
    """
    return [
        {"ipa": s.get('ipa'), "tags": s.get('tags', []) + s.get('raw_tags', [])}
        for s in sounds if s.get('ipa')
    ]
