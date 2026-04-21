"""
Card module for card CRUD operations and status computation.

Exports:
- CardService: Main service for card CRUD operations
- CardPipeline: Orchestrates card creation with job queuing
- Card, CardList: Dataclasses for card data
- get_card_status, CardStatus: Card status computation
"""

from src.card.models import (
    Card,
    CardList,
    CardStatus,
    CardStatusCounts,
    DeleteResult,
    RestoreResult,
    PipelineResult,
    CardFilters,
    MATURE_THRESHOLD_DAYS,
    STATUS_FILTERS,
    get_card_status,
    get_card_status_from_row,
    get_status_filter_sql,
    get_status_counts_sql,
)
from src.card.service import CardService
from src.card.pipeline import CardPipeline

__all__ = [
    # Service classes
    "CardService",
    "CardPipeline",
    # Dataclasses
    "Card",
    "CardList",
    "CardFilters",
    "DeleteResult",
    "RestoreResult",
    "PipelineResult",
    # Status computation
    "CardStatus",
    "CardStatusCounts",
    "MATURE_THRESHOLD_DAYS",
    "STATUS_FILTERS",
    "get_card_status",
    "get_card_status_from_row",
    "get_status_filter_sql",
    "get_status_counts_sql",
]
