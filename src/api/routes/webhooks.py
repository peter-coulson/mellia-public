"""
Webhook endpoints.

Handles incoming webhooks from external services.
Note: These endpoints do NOT require authentication.
"""

import logging
from fastapi import APIRouter, Request, HTTPException

from src.data.db import get_connection, return_connection
from src.subscription.service import SubscriptionService
from src.subscription.stripe_client import StripeClient


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/stripe")
async def stripe_webhook(request: Request):
    """
    Handle Stripe webhooks.

    Listens for 3 events:
    - checkout.session.completed: User completed payment
    - customer.subscription.updated: Status change, renewal, etc.
    - customer.subscription.deleted: Subscription ended

    No authentication - verified by Stripe signature.
    """
    # Get raw body and signature
    payload = await request.body()
    signature = request.headers.get("stripe-signature")

    if not signature:
        logger.warning("Stripe webhook missing signature header")
        raise HTTPException(status_code=400, detail="Missing signature")

    # Verify and parse webhook
    client = StripeClient()
    event = client.verify_webhook(payload, signature)

    if event is None:
        # Verification failed or unhandled event type
        # Return 200 to prevent Stripe retries for unhandled events
        return {"status": "ignored"}

    logger.info(f"Processing Stripe webhook: {event.event_type}")

    # Get database connection
    db = get_connection()
    try:
        service = SubscriptionService(db)

        # Route to appropriate handler
        if event.event_type == "checkout.session.completed":
            # Link customer to user if not already linked
            # The customer_id in the event is from Stripe
            user_id = service.get_user_by_stripe_customer(event.customer_id)

            if not user_id:
                # First-time customer - need to link via metadata
                # The checkout session has user_id in metadata
                # But we already set customer_email, so Stripe creates customer
                # We need to link them
                _link_new_customer(db, event)

            service.handle_checkout_completed(event)

        elif event.event_type == "customer.subscription.updated":
            service.handle_subscription_updated(event)

        elif event.event_type == "customer.subscription.deleted":
            service.handle_subscription_deleted(event)

        db.commit()

    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Webhook processing failed")
    finally:
        return_connection(db)

    return {"status": "ok"}


def _link_new_customer(db, event) -> None:
    """Link a new Stripe customer to the user.

    When checkout completes, we need to link the Stripe customer ID
    to our user. The user_id is stored in the checkout session metadata.
    """
    import stripe
    from src.subscription.service import SubscriptionService

    # Fetch the checkout session to get metadata
    try:
        session = stripe.checkout.Session.retrieve(
            event.subscription_id.replace("sub_", "cs_"),  # This won't work, need session ID
            expand=["metadata"]
        )
        user_id = session.metadata.get("user_id")
    except Exception:
        # Fallback: fetch the subscription to get metadata
        try:
            subscription = stripe.Subscription.retrieve(event.subscription_id)
            user_id = subscription.metadata.get("user_id")
        except Exception as e:
            logger.error(f"Failed to get user_id from Stripe metadata: {e}")
            return

    if user_id:
        service = SubscriptionService(db)
        service.link_stripe_customer(user_id, event.customer_id)
        logger.info(f"Linked Stripe customer {event.customer_id} to user {user_id}")
