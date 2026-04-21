"""Enrichment module for sense definitions and examples.

Exports:
- enrich_sense: Main entry point for enriching a sense
- get_enrichment_for_sense: Read-only cache lookup
- EnrichmentResult: Result dataclass
- generate_enrichment: Low-level LLM generation
- GeneratorError: Exception for generation failures
- EnrichedSense: Pydantic model for LLM response
"""

from .generator import GeneratorError, generate_enrichment
from .models import EnrichedSense
from .service import EnrichmentResult, enrich_sense, get_enrichment_for_sense

__all__ = [
    "enrich_sense",
    "get_enrichment_for_sense",
    "EnrichmentResult",
    "generate_enrichment",
    "GeneratorError",
    "EnrichedSense",
]
