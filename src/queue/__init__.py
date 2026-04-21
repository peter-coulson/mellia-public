"""
Queue module for card creation queue management.

Exports:
- QueueService: Main service for managing the card creation queue
- QueueItem: Dataclass representing a queue item
- status: Card status computation (re-exported from src.card.models for backward compatibility)
"""

from src.queue.service import QueueService, QueueItem

# Re-export card status from new location for backward compatibility
from src.card.models import get_card_status, CardStatus, CardStatusCounts

__all__ = [
    "QueueService",
    "QueueItem",
    "get_card_status",
    "CardStatus",
    "CardStatusCounts",
]
