"""Enrichment service for sense definitions and examples.

Orchestrates enrichment with caching:
1. Check cache (sense_definitions/sense_examples tables) first
2. If not cached, generate both definition and example in a single LLM call
3. Persist results to cache tables
4. Return EnrichmentResult with all fields

This is the high-level API for enriching dictionary senses with
monolingual definitions and example sentences.
"""

from dataclasses import dataclass
from typing import Any

from psycopg2.extras import RealDictCursor

from .generator import GeneratorError, generate_enrichment


def get_model():
    """Get the default LLM model for enrichment.

    This function exists to allow patching in tests.
    Returns None to use the default model from generator module.
    """
    return None


@dataclass
class EnrichmentResult:
    """Result from enriching a sense with definition and example.

    All fields are required and non-None:
    - definition: Monolingual definition in target language
    - definition_source: Where the definition came from
    - example: Example sentence in target language
    - example_en: English translation of example (NEVER None)
    - example_source: Where the example came from
    - from_cache: Whether result was loaded from cache
    """

    definition: str
    definition_source: str
    example: str
    example_en: str  # REQUIRED - never None
    example_source: str
    from_cache: bool = False


def get_enrichment_for_sense(
    db,
    sense_id: int,
) -> EnrichmentResult | None:
    """Get cached enrichment for a sense if it exists.

    This is a read-only function that doesn't generate new enrichment.

    Args:
        db: PostgreSQL database connection (psycopg2)
        sense_id: ID of the dictionary_senses record

    Returns:
        EnrichmentResult if both definition and example are cached, None otherwise
    """
    cached_def = _get_cached_definition(db, sense_id)
    cached_example = _get_cached_example(db, sense_id)

    if cached_def is None or cached_example is None:
        return None

    return EnrichmentResult(
        definition=cached_def[0],
        definition_source=cached_def[1],
        example=cached_example[0],
        example_en=cached_example[1],
        example_source=cached_example[2],
        from_cache=True,
    )


def _get_cached_definition(
    db,
    sense_id: int,
) -> tuple[str, str] | None:
    """Query sense_definitions table for cached definition.

    Returns:
        Tuple of (definition, definition_source) if cached, None if not found.
    """
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT definition, definition_source
            FROM sense_definitions
            WHERE sense_id = %s
            """,
            (sense_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return (row["definition"], row["definition_source"])


def _get_cached_example(
    db,
    sense_id: int,
) -> tuple[str, str, str] | None:
    """Query sense_examples table for cached example.

    Returns:
        Tuple of (sentence, sentence_en, example_source) if cached,
        None if not found.
    """
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT sentence, sentence_en, example_source
            FROM sense_examples
            WHERE sense_id = %s
            """,
            (sense_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return (row["sentence"], row["sentence_en"], row["example_source"])


def _persist_definition(
    db,
    sense_id: int,
    definition: str,
    definition_source: str,
) -> None:
    """Persist definition to sense_definitions table.

    Uses INSERT OR REPLACE for idempotency.
    """
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO sense_definitions
            (sense_id, definition, definition_source)
            VALUES (%s, %s, %s)
            ON CONFLICT (sense_id) DO UPDATE SET
                definition = EXCLUDED.definition,
                definition_source = EXCLUDED.definition_source
            """,
            (sense_id, definition, definition_source),
        )
    db.commit()


def _persist_example(
    db,
    sense_id: int,
    sentence: str,
    sentence_en: str,
    example_source: str,
) -> None:
    """Persist example to sense_examples table.

    Uses INSERT OR REPLACE for idempotency.
    """
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO sense_examples
            (sense_id, sentence, sentence_en, example_source)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (sense_id) DO UPDATE SET
                sentence = EXCLUDED.sentence,
                sentence_en = EXCLUDED.sentence_en,
                example_source = EXCLUDED.example_source
            """,
            (sense_id, sentence, sentence_en, example_source),
        )
    db.commit()


def enrich_sense(
    db,
    sense_id: int,
    language: str,
    word: str,
    translations: list[str],
    sense_type: str,
    model: Any = None,
) -> EnrichmentResult:
    """Ensure sense has definition and example. Uses cache if available.

    This is the main entry point for enriching a sense. It:
    1. Checks cache first for both definition and example
    2. If BOTH cached, returns cached data with from_cache=True
    3. Otherwise, generates both with a single LLM call and persists to cache

    Args:
        db: PostgreSQL database connection (psycopg2)
        sense_id: ID of the dictionary_senses record
        language: Language code ('es', 'de', 'fr', 'it', 'pt')
        word: The word being enriched
        translations: List of English translations for the sense
        sense_type: Part of speech (noun, verb, etc.)
        model: Optional LLM model for testing (mocking)

    Returns:
        EnrichmentResult with all fields populated

    Raises:
        GeneratorError: If LLM generation fails
    """
    # Check cache for both definition and example
    cached_def = _get_cached_definition(db, sense_id)
    cached_example = _get_cached_example(db, sense_id)

    # If BOTH are cached, return cached data
    if cached_def is not None and cached_example is not None:
        return EnrichmentResult(
            definition=cached_def[0],
            definition_source=cached_def[1],
            example=cached_example[0],
            example_en=cached_example[1],
            example_source=cached_example[2],
            from_cache=True,
        )

    # Generate both definition and example together
    enriched = generate_enrichment(
        language=language,
        word=word,
        translations=translations,
        sense_type=sense_type,
        model=model,
    )

    # Persist to cache
    _persist_definition(db, sense_id, enriched.definition, "llm_generated")
    _persist_example(db, sense_id, enriched.sentence, enriched.sentence_en, "llm_generated")

    return EnrichmentResult(
        definition=enriched.definition,
        definition_source="llm_generated",
        example=enriched.sentence,
        example_en=enriched.sentence_en,
        example_source="llm_generated",
        from_cache=False,
    )
