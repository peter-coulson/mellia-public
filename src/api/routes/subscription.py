"""
Subscription API endpoints.

Provides:
- GET /api/subscription/status - Check subscription status
- POST /api/subscription/checkout - Create Stripe checkout session
- POST /api/subscription/portal - Create billing portal session
"""

import logging
from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import stripe

from src.api.dependencies import get_current_user, get_db
from src.subscription.service import SubscriptionService, has_access
from src.subscription.stripe_client import StripeClient


logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/subscription", tags=["subscription"])


class CheckoutRequest(BaseModel):
    """Request body for creating a checkout session."""
    price_id: str  # Stripe price ID (monthly or yearly)


class SubscriptionStatusResponse(BaseModel):
    """Response for subscription status check."""
    has_access: bool
    is_grandfathered: bool
    subscription_status: str | None
    subscription_price_id: str | None
    subscription_period_end: str | None


class CheckoutResponse(BaseModel):
    """Response for checkout session creation."""
    checkout_url: str


class PortalResponse(BaseModel):
    """Response for billing portal session."""
    portal_url: str


class PricesResponse(BaseModel):
    """Response for available prices."""
    monthly: str | None
    yearly: str | None


@router.get("/status")
async def get_subscription_status(
    user_id: str = Depends(get_current_user),
    db=Depends(get_db),
) -> SubscriptionStatusResponse:
    """
    Get current subscription status.

    Used by frontend to:
    - Check if user has access
    - Poll after Stripe checkout completes
    - Show subscription info in settings
    """
    service = SubscriptionService(db)
    subscription = service.get_subscription(user_id)

    return SubscriptionStatusResponse(
        has_access=has_access(subscription),
        is_grandfathered=subscription.is_grandfathered,
        subscription_status=subscription.subscription_status,
        subscription_price_id=subscription.subscription_price_id,
        subscription_period_end=(
            subscription.subscription_period_end.isoformat()
            if subscription.subscription_period_end
            else None
        ),
    )


@router.get("/prices")
async def get_prices() -> PricesResponse:
    """
    Get available subscription prices.

    Returns configured Stripe price IDs for monthly and yearly plans.
    """
    client = StripeClient()
    prices = client.get_prices()
    return PricesResponse(
        monthly=prices["monthly"],
        yearly=prices["yearly"],
    )


@router.post("/checkout")
async def create_checkout(
    request: CheckoutRequest,
    user_id: str = Depends(get_current_user),
    db=Depends(get_db),
) -> CheckoutResponse:
    """
    Create a Stripe checkout session.

    The user must be authenticated. After completing checkout:
    1. Stripe sends webhook to /api/webhooks/stripe
    2. Webhook updates user's subscription in database
    3. Frontend polls /api/subscription/status until has_access=true
    """
    client = StripeClient()
    if not client.is_configured:
        raise HTTPException(status_code=503, detail="Stripe is not configured")

    # Get user's email and existing Stripe customer ID
    service = SubscriptionService(db)
    subscription = service.get_subscription(user_id)

    # Get email from database
    with db.cursor() as cur:
        cur.execute("SELECT email FROM users WHERE id = %s", (user_id,))
        row = cur.fetchone()

    if not row or not row[0]:
        raise HTTPException(status_code=400, detail="User email not found")

    email = row[0]

    # Validate price_id
    prices = client.get_prices()
    if request.price_id not in [prices["monthly"], prices["yearly"]]:
        raise HTTPException(status_code=400, detail="Invalid price ID")

    # Create checkout session
    try:
        session = client.create_checkout_session(
            user_id=user_id,
            email=email,
            price_id=request.price_id,
            stripe_customer_id=subscription.stripe_customer_id,
        )
    except stripe.error.StripeError as e:
        logger.error(f"Stripe checkout failed for user {user_id}: {e}")
        raise HTTPException(status_code=502, detail=f"Stripe error: {str(e)}")

    return CheckoutResponse(checkout_url=session.checkout_url)


@router.post("/portal")
async def create_portal_session(
    user_id: str = Depends(get_current_user),
    db=Depends(get_db),
) -> PortalResponse:
    """
    Create a Stripe billing portal session.

    Allows users to manage their subscription:
    - Update payment method
    - Cancel subscription
    - View invoices
    """
    client = StripeClient()
    if not client.is_configured:
        raise HTTPException(status_code=503, detail="Stripe is not configured")

    # Get user's Stripe customer ID
    service = SubscriptionService(db)
    subscription = service.get_subscription(user_id)

    if not subscription.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No subscription found")

    portal_url = client.create_billing_portal_session(subscription.stripe_customer_id)

    return PortalResponse(portal_url=portal_url)
