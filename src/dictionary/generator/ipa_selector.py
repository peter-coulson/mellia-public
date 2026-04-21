"""
IPA Selector Module

Pure functions for selecting the best IPA pronunciation based on regional preferences.
These functions analyze sound dictionaries from Wiktionary data and select the most
appropriate pronunciation variant for different language regions.

Spanish has significant regional variation:
- Peninsular (Spain): Uses distincion (theta sound for c/z)
- Latin America: Uses seseo (s sound for c/z), often yeismo (merged ll/y)

German has regional variation:
- Standard German (Hochdeutsch): Northern/formal pronunciation
- Regional variants: Austrian, Swiss, Bavarian, Alemannic

Each function takes a list of sound dictionaries and returns the best IPA string
based on regional preferences, or None if no IPA is available.
"""

from __future__ import annotations


# Spanish Peninsular/Castilian preferences
PENINSULAR_PREFER = {'Spain', 'Andalusia'}
PENINSULAR_AVOID = {'Latin-America', 'Central-America', 'Rioplatense', 'Argentina', 'Chile', 'Puerto-Rico'}

# Latin American Spanish preferences
SA_PREFER_HIGH = {'Latin-America', 'Central-America'}  # Colombian/Mexican priority
SA_PREFER_LOW = {'Rioplatense', 'Argentina', 'Chile', 'Puerto-Rico'}  # Specific regional
SA_AVOID = {'Spain', 'Andalusia'}

# German preferences
GERMAN_PREFER = {'Standard-German', 'Germany', 'Standard'}
GERMAN_AVOID = {'Austria', 'Switzerland', 'Bavaria', 'Alemannic'}


def select_peninsular(sounds: list[dict]) -> str | None:
    """
    Select IPA pronunciation for Spanish Peninsular/Castilian.

    Selection priority:
    1. Explicitly tagged Spain/Andalusia
    2. Non-Latin American with theta (distincion)
    3. Any non-Latin American IPA
    4. Fall back to first available

    Args:
        sounds: List of sound dicts, each with optional 'ipa' and 'tags' keys.
                Example: [{"ipa": "/ˈkaθa/", "tags": ["Spain"]}, ...]

    Returns:
        Best matching IPA string, or None if no IPA available.

    Examples:
        >>> sounds = [
        ...     {"ipa": "/ˈkaθa/", "tags": ["Spain"]},
        ...     {"ipa": "/ˈkasa/", "tags": ["Latin-America"]},
        ... ]
        >>> select_peninsular(sounds)
        '/ˈkaθa/'

        >>> sounds = [{"ipa": "/ˈkaθa/"}, {"ipa": "/ˈkasa/"}]
        >>> select_peninsular(sounds)  # Prefers theta without tags
        '/ˈkaθa/'
    """
    # 1. Prefer explicitly tagged Spain/Andalusia
    for s in sounds:
        tags = set(s.get('tags', []))
        if tags & PENINSULAR_PREFER and s.get('ipa'):
            return s['ipa']

    # 2. Avoid Latin American tags, prefer theta (distincion)
    for s in sounds:
        tags = set(s.get('tags', []))
        if not (tags & PENINSULAR_AVOID) and s.get('ipa'):
            # Phoneme check: prefer theta (distincion)
            if 'θ' in s['ipa']:
                return s['ipa']

    # 3. Any non-Latin American IPA
    for s in sounds:
        tags = set(s.get('tags', []))
        if not (tags & PENINSULAR_AVOID) and s.get('ipa'):
            return s['ipa']

    # 4. Fall back to first available
    return next((s['ipa'] for s in sounds if s.get('ipa')), None)


def select_south_america(sounds: list[dict]) -> str | None:
    """
    Select IPA pronunciation for Latin American Spanish.

    Selection priority:
    1. Explicitly tagged Latin-America/Central-America (Colombian/Mexican style)
    2. Specific regional variants (Rioplatense, Argentina, Chile, Puerto-Rico)
    3. Phoneme-based: yeismo without theta
    4. Any non-Peninsular IPA without theta
    5. Fall back to first available

    Args:
        sounds: List of sound dicts, each with optional 'ipa' and 'tags' keys.
                Example: [{"ipa": "/ˈkasa/", "tags": ["Latin-America"]}, ...]

    Returns:
        Best matching IPA string, or None if no IPA available.

    Examples:
        >>> sounds = [
        ...     {"ipa": "/ˈkaθa/", "tags": ["Spain"]},
        ...     {"ipa": "/ˈkasa/", "tags": ["Latin-America"]},
        ... ]
        >>> select_south_america(sounds)
        '/ˈkasa/'

        >>> sounds = [{"ipa": "/ʝaˈmaɾ/"}, {"ipa": "/ˈkaθa/"}]
        >>> select_south_america(sounds)  # Prefers yeismo without theta
        '/ʝaˈmaɾ/'
    """
    # 1. Prefer Latin-America/Central-America tags (Colombian/Mexican style)
    for s in sounds:
        tags = set(s.get('tags', []))
        if tags & SA_PREFER_HIGH and s.get('ipa'):
            return s['ipa']

    # 2. Accept specific regional variants (Rioplatense etc.) as fallback
    for s in sounds:
        tags = set(s.get('tags', []))
        if tags & SA_PREFER_LOW and s.get('ipa'):
            return s['ipa']

    # 3. Phoneme-based: prefer yeismo without theta
    for s in sounds:
        tags = set(s.get('tags', []))
        ipa = s.get('ipa', '')
        if not (tags & SA_AVOID) and ipa:
            if 'ʝ' in ipa and 'θ' not in ipa:
                return ipa

    # 4. Any non-Peninsular IPA (no theta)
    for s in sounds:
        tags = set(s.get('tags', []))
        ipa = s.get('ipa', '')
        if not (tags & SA_AVOID) and ipa and 'θ' not in ipa:
            return ipa

    # 5. Fall back to first available
    return next((s['ipa'] for s in sounds if s.get('ipa')), None)


def select_standard_german(sounds: list[dict]) -> str | None:
    """
    Select IPA pronunciation for Standard German (Hochdeutsch).

    Selection priority:
    1. Explicitly tagged Standard-German/Germany/Standard
    2. Any non-regional variant (avoids Austria, Switzerland, Bavaria, Alemannic)
    3. Fall back to first available

    Args:
        sounds: List of sound dicts, each with optional 'ipa' and 'tags' keys.
                Example: [{"ipa": "/ˈmaχən/", "tags": ["Standard-German"]}, ...]

    Returns:
        Best matching IPA string, or None if no IPA available.

    Examples:
        >>> sounds = [
        ...     {"ipa": "/ˈmaχən/", "tags": ["Standard-German"]},
        ...     {"ipa": "/ˈmaxn̩/", "tags": ["Bavaria"]},
        ... ]
        >>> select_standard_german(sounds)
        '/ˈmaχən/'

        >>> sounds = [{"ipa": "/ˈmaχən/"}, {"ipa": "/ˈmaxn̩/", "tags": ["Austria"]}]
        >>> select_standard_german(sounds)  # Avoids Austria tag
        '/ˈmaχən/'
    """
    # 1. Prefer explicitly tagged as Standard
    for s in sounds:
        tags = set(s.get('tags', []))
        if tags & GERMAN_PREFER and s.get('ipa'):
            return s['ipa']

    # 2. Avoid regional variants
    for s in sounds:
        tags = set(s.get('tags', []))
        if not (tags & GERMAN_AVOID) and s.get('ipa'):
            return s.get('ipa')

    # 3. Fall back to first IPA
    for s in sounds:
        if s.get('ipa'):
            return s.get('ipa')
    return None
