"""
Grammatical Gender Extraction

Extracts grammatical gender from Wiktionary dictionary entries.
Gender is only relevant for nouns (and proper nouns).

Supported gender codes:
- m: masculine
- f: feminine
- n: neuter (German)
- mf: masculine or feminine (epicene nouns)
- m-p: masculine plural
- f-p: feminine plural

Source locations in Wiktionary entry:
1. head_templates[0].args["1"] or args["g"] (primary)
2. senses[x].tags containing "masculine"/"feminine"/"neuter" (fallback)
"""

# Valid gender codes from Wiktionary
VALID_GENDER_CODES = {"m", "f", "n", "mf", "m-p", "f-p"}

# POS values that can have grammatical gender
GENDERED_POS = {"noun", "name", "proper noun"}


def extract_gender(entry: dict) -> str | None:
    """
    Extract grammatical gender from a Wiktionary entry.

    Args:
        entry: Wiktextract dictionary entry dict

    Returns:
        Gender code (m, f, n, mf, m-p, f-p) or None if:
        - Entry is not a noun
        - No gender data available
        - Gender code is invalid/unrecognized
    """
    # Only process nouns and proper nouns
    pos = entry.get("pos", "")
    if pos not in GENDERED_POS:
        return None

    # Try head_templates first (primary source)
    gender = _extract_from_head_templates(entry)
    if gender:
        return gender

    # Fallback to sense tags
    gender = _extract_from_sense_tags(entry)
    if gender:
        return gender

    return None


def _extract_from_head_templates(entry: dict) -> str | None:
    """
    Extract gender from head_templates[0].args.

    Wiktionary stores gender in head template args, typically as:
    - args["1"]: primary gender marker
    - args["g"]: alternative location

    Args["1"] takes precedence if both exist.
    """
    head_templates = entry.get("head_templates", [])
    if not head_templates:
        return None

    first_template = head_templates[0]
    if not isinstance(first_template, dict):
        return None

    args = first_template.get("args", {})
    if not args:
        return None

    # Try args["1"] first, then args["g"]
    for key in ("1", "g"):
        value = args.get(key, "")
        if value in VALID_GENDER_CODES:
            return value

    return None


def _extract_from_sense_tags(entry: dict) -> str | None:
    """
    Extract gender from senses[x].tags as fallback.

    Looks for tags like "masculine", "feminine", "neuter" in sense tags.
    Uses the first sense that has a recognizable gender tag.
    """
    senses = entry.get("senses", [])
    if not senses:
        return None

    for sense in senses:
        if not isinstance(sense, dict):
            continue

        tags = sense.get("tags", [])
        if not tags:
            continue

        # Map tag names to gender codes
        for tag in tags:
            if tag == "masculine":
                return "m"
            elif tag == "feminine":
                return "f"
            elif tag == "neuter":
                return "n"

    return None
