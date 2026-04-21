"""Stripe API client wrapper."""

import os
import logging
from datetime import datetime
from typing import Optional

import stripe

from .models import CheckoutSession, WebhookEvent, SubscriptionStatus


logger = logging.getLogger(__name__)


class StripeClient:
    """Wrapper for Stripe API operations."""

    def __init__(self):
        self.secret_key = os.environ.get("STRIPE_SECRET_KEY")
        self.webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
        self.price_monthly = os.environ.get("STRIPE_PRICE_MONTHLY")
        self.price_yearly = os.environ.get("STRIPE_PRICE_YEARLY")
        # FRONTEND_URL may be comma-separated for CORS; use first URL for redirects
        frontend_urls = os.environ.get("FRONTEND_URL", "http://localhost:5173")
        self.frontend_url = frontend_urls.split(",")[0].strip()

        if self.secret_key:
            stripe.api_key = self.secret_key

    @property
    def is_configured(self) -> bool:
        """Check if Stripe is configured."""
        return bool(self.secret_key)

    def create_checkout_session(
        self,
        user_id: str,
        email: str,
        price_id: str,
        stripe_customer_id: Optional[str] = None,
    ) -> CheckoutSession:
        """Create a Stripe checkout session.

        Args:
            user_id: Internal user ID (for metadata)
            email: User's email
            price_id: Stripe price ID (monthly or yearly)
            stripe_customer_id: Existing Stripe customer ID (if any)

        Returns:
            CheckoutSession with session_id and checkout_url
        """
        params = {
            "mode": "subscription",
            "line_items": [{"price": price_id, "quantity": 1}],
            "success_url": f"{self.frontend_url}/subscribe?success=true&session_id={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{self.frontend_url}/subscribe?canceled=true",
            "metadata": {"user_id": user_id},
            "subscription_data": {"metadata": {"user_id": user_id}},
        }

        if stripe_customer_id:
            params["customer"] = stripe_customer_id
        else:
            # For subscription mode, customer is auto-created from email
            # (customer_creation param only works in payment mode)
            params["customer_email"] = email

        try:
            session = stripe.checkout.Session.create(**params)
        except stripe.error.StripeError as e:
            logger.error(f"Stripe checkout session creation failed: {e}")
            raise

        return CheckoutSession(
            session_id=session.id,
            checkout_url=session.url,
        )

    def create_billing_portal_session(self, stripe_customer_id: str) -> str:
        """Create a Stripe billing portal session.

        Args:
            stripe_customer_id: Stripe customer ID

        Returns:
            URL to the billing portal
        """
        session = stripe.billing_portal.Session.create(
            customer=stripe_customer_id,
            return_url=f"{self.frontend_url}/settings",
        )
        return session.url

    def verify_webhook(self, payload: bytes, signature: str) -> Optional[WebhookEvent]:
        """Verify and parse a Stripe webhook.

        Args:
            payload: Raw request body
            signature: Stripe-Signature header

        Returns:
            Parsed WebhookEvent or None if verification fails
        """
        if not self.webhook_secret:
            logger.error("STRIPE_WEBHOOK_SECRET not configured")
            return None

        try:
            event = stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
        except ValueError as e:
            logger.error(f"Invalid webhook payload: {e}")
            return None
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {e}")
            return None

        return self._parse_event(event)

    def _parse_event(self, event: stripe.Event) -> Optional[WebhookEvent]:
        """Parse Stripe event into WebhookEvent."""
        event_type = event["type"]
        data = event["data"]["object"]

        if event_type == "checkout.session.completed":
            # Checkout completed - subscription started
            return WebhookEvent(
                event_type=event_type,
                customer_id=data["customer"],
                subscription_id=data.get("subscription"),
                subscription_status=SubscriptionStatus.ACTIVE,
                price_id=self._get_price_id_from_session(data),
                period_end=None,  # Will be updated by subscription.updated
            )

        elif event_type == "customer.subscription.updated":
            # Subscription updated (status change, renewal, etc.)
            return WebhookEvent(
                event_type=event_type,
                customer_id=data["customer"],
                subscription_id=data["id"],
                subscription_status=self._map_status(data["status"]),
                price_id=self._get_price_id_from_subscription(data),
                period_end=datetime.fromtimestamp(data["current_period_end"]),
            )

        elif event_type == "customer.subscription.deleted":
            # Subscription ended
            return WebhookEvent(
                event_type=event_type,
                customer_id=data["customer"],
                subscription_id=data["id"],
                subscription_status=SubscriptionStatus.CANCELED,
            )

        # Unhandled event type
        logger.debug(f"Ignoring unhandled webhook event: {event_type}")
        return None

    def _map_status(self, stripe_status: str) -> str:
        """Map Stripe subscription status to our status."""
        status_map = {
            "active": SubscriptionStatus.ACTIVE,
            "past_due": SubscriptionStatus.PAST_DUE,
            "canceled": SubscriptionStatus.CANCELED,
            "unpaid": SubscriptionStatus.PAST_DUE,
            "incomplete": SubscriptionStatus.PAST_DUE,
            "incomplete_expired": SubscriptionStatus.CANCELED,
            "trialing": SubscriptionStatus.ACTIVE,  # Treat trial as active
        }
        return status_map.get(stripe_status, SubscriptionStatus.CANCELED)

    def _get_price_id_from_session(self, session: dict) -> Optional[str]:
        """Extract price ID from checkout session."""
        line_items = session.get("line_items", {}).get("data", [])
        if line_items:
            return line_items[0].get("price", {}).get("id")
        return None

    def _get_price_id_from_subscription(self, subscription: dict) -> Optional[str]:
        """Extract price ID from subscription."""
        items = subscription.get("items", {}).get("data", [])
        if items:
            return items[0].get("price", {}).get("id")
        return None

    def get_prices(self) -> dict:
        """Get configured price IDs."""
        return {
            "monthly": self.price_monthly,
            "yearly": self.price_yearly,
        }
