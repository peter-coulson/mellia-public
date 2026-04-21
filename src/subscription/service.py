"""Subscription database operations."""

from datetime import datetime
from typing import Optional
from psycopg2.extras import RealDictCursor

from .models import UserSubscription, SubscriptionStatus, WebhookEvent


class SubscriptionService:
    """Database operations for subscription management."""

    def __init__(self, db):
        self.db = db

    def get_subscription(self, user_id: str) -> UserSubscription:
        """Get user's subscription state."""
        with self.db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    id as user_id,
                    stripe_customer_id,
                    subscription_id,
                    subscription_status,
                    subscription_price_id,
                    subscription_period_end,
                    is_grandfathered
                FROM users
                WHERE id = %s
                """,
                (user_id,),
            )
            row = cur.fetchone()

        if not row:
            # User doesn't exist - return empty subscription
            return UserSubscription(user_id=user_id)

        return UserSubscription(
            user_id=row["user_id"],
            stripe_customer_id=row["stripe_customer_id"],
            subscription_id=row["subscription_id"],
            subscription_status=row["subscription_status"],
            subscription_price_id=row["subscription_price_id"],
            subscription_period_end=row["subscription_period_end"],
            is_grandfathered=row["is_grandfathered"] or False,
        )

    def get_user_by_stripe_customer(self, stripe_customer_id: str) -> Optional[str]:
        """Get user ID by Stripe customer ID."""
        with self.db.cursor() as cur:
            cur.execute(
                "SELECT id FROM users WHERE stripe_customer_id = %s",
                (stripe_customer_id,),
            )
            row = cur.fetchone()
        return row[0] if row else None

    def link_stripe_customer(self, user_id: str, stripe_customer_id: str) -> None:
        """Link Stripe customer to user."""
        with self.db.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET stripe_customer_id = %s
                WHERE id = %s
                """,
                (stripe_customer_id, user_id),
            )
        self.db.commit()

    def update_subscription(
        self,
        user_id: str,
        subscription_id: Optional[str],
        subscription_status: Optional[str],
        price_id: Optional[str] = None,
        period_end: Optional[datetime] = None,
    ) -> None:
        """Update user's subscription fields."""
        with self.db.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    subscription_id = %s,
                    subscription_status = %s,
                    subscription_price_id = %s,
                    subscription_period_end = %s
                WHERE id = %s
                """,
                (subscription_id, subscription_status, price_id, period_end, user_id),
            )
        self.db.commit()

    def handle_checkout_completed(self, event: WebhookEvent) -> None:
        """Handle checkout.session.completed webhook."""
        # Find user by Stripe customer ID
        user_id = self.get_user_by_stripe_customer(event.customer_id)
        if not user_id:
            # This shouldn't happen - customer was created during checkout
            return

        # Update subscription state
        self.update_subscription(
            user_id=user_id,
            subscription_id=event.subscription_id,
            subscription_status=SubscriptionStatus.ACTIVE,
            price_id=event.price_id,
            period_end=event.period_end,
        )

    def handle_subscription_updated(self, event: WebhookEvent) -> None:
        """Handle customer.subscription.updated webhook."""
        user_id = self.get_user_by_stripe_customer(event.customer_id)
        if not user_id:
            return

        self.update_subscription(
            user_id=user_id,
            subscription_id=event.subscription_id,
            subscription_status=event.subscription_status,
            price_id=event.price_id,
            period_end=event.period_end,
        )

    def handle_subscription_deleted(self, event: WebhookEvent) -> None:
        """Handle customer.subscription.deleted webhook."""
        user_id = self.get_user_by_stripe_customer(event.customer_id)
        if not user_id:
            return

        # Clear subscription, set status to canceled
        self.update_subscription(
            user_id=user_id,
            subscription_id=None,
            subscription_status=SubscriptionStatus.CANCELED,
            price_id=None,
            period_end=None,
        )


def has_access(subscription: UserSubscription) -> bool:
    """Check if user has access to the app.

    A user has access if:
    - They are grandfathered (is_grandfathered = True), OR
    - Their subscription status is 'active'

    No grace period: past_due and canceled both deny access immediately.
    """
    return subscription.has_access
