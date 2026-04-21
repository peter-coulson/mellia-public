"""Subscription data models."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


class SubscriptionStatus:
    """Valid subscription status values."""
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"


@dataclass
class UserSubscription:
    """User subscription state."""
    user_id: str
    stripe_customer_id: Optional[str] = None
    subscription_id: Optional[str] = None
    subscription_status: Optional[str] = None
    subscription_price_id: Optional[str] = None
    subscription_period_end: Optional[datetime] = None
    is_grandfathered: bool = False

    @property
    def has_access(self) -> bool:
        """Check if user has access to the app."""
        if self.is_grandfathered:
            return True
        return self.subscription_status == SubscriptionStatus.ACTIVE


@dataclass
class CheckoutSession:
    """Stripe checkout session data."""
    session_id: str
    checkout_url: str


@dataclass
class WebhookEvent:
    """Parsed Stripe webhook event data."""
    event_type: str
    customer_id: str
    subscription_id: Optional[str] = None
    subscription_status: Optional[str] = None
    price_id: Optional[str] = None
    period_end: Optional[datetime] = None
