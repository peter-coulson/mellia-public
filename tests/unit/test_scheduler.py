"""
Minimal SRS scheduler tests - core algorithm validation only.
"""

from datetime import datetime, timedelta

import pytest

from src.srs.scheduler import (
    DEFAULT_EASE_FACTOR,
    GRADUATING_INTERVAL,
    LEARNING_STEPS,
    MIN_EASE_FACTOR,
    Rating,
    schedule_review,
)


@pytest.fixture
def fixed_now() -> datetime:
    return datetime(2024, 6, 15, 10, 0, 0)


class TestLearningPhase:
    """Core learning phase tests."""

    def test_again_resets_to_step_0(self, fixed_now: datetime):
        """Again at any step resets to step 0."""
        result = schedule_review(
            learning_step=1,
            current_ease=DEFAULT_EASE_FACTOR,
            current_interval=0,
            rating=Rating.AGAIN,
            now=fixed_now,
        )
        assert result.learning_step == 0

    def test_good_advances_step(self, fixed_now: datetime):
        """Good advances to next learning step."""
        result = schedule_review(
            learning_step=0,
            current_ease=DEFAULT_EASE_FACTOR,
            current_interval=0,
            rating=Rating.GOOD,
            now=fixed_now,
        )
        assert result.learning_step == 1

    def test_good_at_final_step_graduates(self, fixed_now: datetime):
        """Good at final step graduates to review phase."""
        final_step = len(LEARNING_STEPS) - 1
        result = schedule_review(
            learning_step=final_step,
            current_ease=DEFAULT_EASE_FACTOR,
            current_interval=0,
            rating=Rating.GOOD,
            now=fixed_now,
        )
        assert result.learning_step is None
        assert result.interval_days == GRADUATING_INTERVAL


class TestReviewPhase:
    """Core review phase tests."""

    def test_good_multiplies_interval_by_ease(self, fixed_now: datetime):
        """Good multiplies interval by ease factor."""
        result = schedule_review(
            learning_step=None,
            current_ease=2.5,
            current_interval=4,
            rating=Rating.GOOD,
            now=fixed_now,
        )
        assert result.interval_days == 10  # 4 * 2.5

    def test_again_enters_relearning(self, fixed_now: datetime):
        """Again during review enters relearning at step 0."""
        result = schedule_review(
            learning_step=None,
            current_ease=2.5,
            current_interval=7,
            rating=Rating.AGAIN,
            now=fixed_now,
        )
        assert result.learning_step == 0
        assert result.ease_factor == 2.3  # -0.2 penalty

    def test_ease_respects_minimum(self, fixed_now: datetime):
        """Ease cannot go below MIN_EASE_FACTOR."""
        result = schedule_review(
            learning_step=None,
            current_ease=MIN_EASE_FACTOR,
            current_interval=7,
            rating=Rating.AGAIN,
            now=fixed_now,
        )
        assert result.ease_factor == MIN_EASE_FACTOR
