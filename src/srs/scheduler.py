"""
Spaced Repetition Scheduler

Anki-style SM-2 algorithm with learning steps:
- learning_step: Current step (0, 1, ...); None = graduated to review phase
- ease_factor: Per-card difficulty (1.3 - 3.0, default 2.5)
- interval_days: Current interval between reviews (review phase only)
- rating: User's self-assessment (1=Again, 2=Hard, 3=Good)

Two phases:
1. Learning: Intraday steps (1m → 10m) before graduating
2. Review: Day-based intervals using ease factor
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import IntEnum


class Rating(IntEnum):
    """User rating for a review."""
    AGAIN = 1   # Forgot - reset to step 0 (learning) or lapse (review)
    HARD = 2    # Remembered but struggled
    GOOD = 3    # Normal recall


# Algorithm constants
MIN_EASE_FACTOR = 1.3
MAX_EASE_FACTOR = 3.0
DEFAULT_EASE_FACTOR = 2.5

# Learning steps (minutes) - card must pass each step to graduate
LEARNING_STEPS = [1, 10]  # 1 minute, then 10 minutes

# First interval after graduating from learning
GRADUATING_INTERVAL = 1  # days

# Relearning steps (minutes) - when a review card lapses
RELEARNING_STEPS = [10]  # Single 10-minute step


@dataclass
class ReviewResult:
    """Result of scheduling a review."""
    learning_step: int | None  # None = graduated to review phase
    interval_days: int
    ease_factor: float
    next_review_at: datetime


def schedule_review(
    learning_step: int | None,
    current_ease: float,
    current_interval: int,
    rating: int,
    now: datetime | None = None
) -> ReviewResult:
    """
    Calculate the next review schedule.

    Args:
        learning_step: Current learning step (0, 1, ...) or None if graduated
        current_ease: Current ease factor (1.3 - 3.0)
        current_interval: Current interval in days (review phase only)
        rating: User rating (1=Again, 2=Hard, 3=Good)
        now: Current time (defaults to datetime.now(timezone.utc))

    Returns:
        ReviewResult with new learning_step, interval, ease, and next review time
    """
    if now is None:
        now = datetime.now(timezone.utc)

    # === LEARNING PHASE ===
    if learning_step is not None:
        if rating == Rating.AGAIN:
            # Reset to step 0
            return ReviewResult(
                learning_step=0,
                interval_days=0,
                ease_factor=current_ease,
                next_review_at=now + timedelta(minutes=LEARNING_STEPS[0])
            )
        elif rating == Rating.HARD:
            # Repeat current step
            step_minutes = LEARNING_STEPS[learning_step]
            return ReviewResult(
                learning_step=learning_step,
                interval_days=0,
                ease_factor=current_ease,
                next_review_at=now + timedelta(minutes=step_minutes)
            )
        elif rating == Rating.GOOD:
            # Advance to next step or graduate
            next_step = learning_step + 1
            if next_step >= len(LEARNING_STEPS):
                # Graduate to review phase
                return ReviewResult(
                    learning_step=None,
                    interval_days=GRADUATING_INTERVAL,
                    ease_factor=current_ease,
                    next_review_at=now + timedelta(days=GRADUATING_INTERVAL)
                )
            else:
                return ReviewResult(
                    learning_step=next_step,
                    interval_days=0,
                    ease_factor=current_ease,
                    next_review_at=now + timedelta(minutes=LEARNING_STEPS[next_step])
                )

    # === REVIEW PHASE ===
    if rating == Rating.AGAIN:
        # Lapse - enter relearning
        return ReviewResult(
            learning_step=0,  # Enter relearning at step 0
            interval_days=0,
            ease_factor=max(MIN_EASE_FACTOR, current_ease - 0.2),
            next_review_at=now + timedelta(minutes=RELEARNING_STEPS[0])
        )
    elif rating == Rating.HARD:
        # Small interval increase, slight ease penalty
        new_interval = max(1, int(current_interval * 1.2))
        return ReviewResult(
            learning_step=None,
            interval_days=new_interval,
            ease_factor=max(MIN_EASE_FACTOR, current_ease - 0.15),
            next_review_at=now + timedelta(days=new_interval)
        )
    elif rating == Rating.GOOD:
        # Normal progression
        new_interval = max(1, int(current_interval * current_ease))
        return ReviewResult(
            learning_step=None,
            interval_days=new_interval,
            ease_factor=current_ease,
            next_review_at=now + timedelta(days=new_interval)
        )

    # Fallback (shouldn't reach here with valid rating)
    return ReviewResult(
        learning_step=learning_step,
        interval_days=current_interval,
        ease_factor=current_ease,
        next_review_at=now + timedelta(days=1)
    )


def format_interval(minutes: int | None = None, days: int | None = None) -> str:
    """
    Format interval into a human-readable string.

    Args:
        minutes: Interval in minutes (for learning phase)
        days: Interval in days (for review phase)

    Returns:
        Formatted string like "1m", "10m", "1d", "3d", "2w", "1mo"
    """
    if minutes is not None:
        if minutes < 60:
            return f"{minutes}m"
        else:
            hours = minutes // 60
            return f"{hours}h"

    if days is None or days == 0:
        return "<1d"
    elif days == 1:
        return "1d"
    elif days < 7:
        return f"{days}d"
    elif days < 30:
        weeks = days // 7
        return f"{weeks}w" if weeks > 0 else f"{days}d"
    elif days < 365:
        months = days // 30
        return f"{months}mo"
    else:
        years = days // 365
        return f"{years}y"


def get_due_cards_query_fragment() -> str:
    """
    Returns SQL WHERE clause fragment for finding due cards.
    Cards are due if they have an image and next_review_at <= now.
    Includes both learning cards (cycling in session) and review cards.
    """
    return """
        image_url IS NOT NULL AND next_review_at IS NOT NULL AND next_review_at <= NOW()
    """
