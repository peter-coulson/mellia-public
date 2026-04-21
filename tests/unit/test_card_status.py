"""
Minimal card status tests - one test per status.
"""

from src.card.models import get_card_status


class TestCardStatus:
    """Card status computation tests."""

    def test_pending_when_no_image(self):
        """Card without image_url is pending."""
        assert get_card_status(image_url=None, learning_step=0, interval_days=0) == "pending"

    def test_learning_when_has_image_and_step(self):
        """Card with image and learning_step is learning."""
        assert get_card_status(image_url="https://x.com/img.jpg", learning_step=0, interval_days=0) == "learning"

    def test_active_when_graduated_low_interval(self):
        """Graduated card with interval < 21 is active."""
        assert get_card_status(image_url="https://x.com/img.jpg", learning_step=None, interval_days=10) == "active"

    def test_mature_when_graduated_high_interval(self):
        """Graduated card with interval >= 21 is mature."""
        assert get_card_status(image_url="https://x.com/img.jpg", learning_step=None, interval_days=30) == "mature"
