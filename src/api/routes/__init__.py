"""
API route modules.

Each module defines an APIRouter for a specific domain:
- cards: Card CRUD operations
- reviews: Review submission and stats
- decks: Deck management
- queue: Queue operations for learning
- dictionary: Dictionary search and lookup
- preferences: User preferences
- jobs: Background job status
"""

from src.api.routes import cards, reviews, decks, queue, dictionary, preferences, jobs

__all__ = ["cards", "reviews", "decks", "queue", "dictionary", "preferences", "jobs"]
