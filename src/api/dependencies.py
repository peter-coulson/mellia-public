"""
Shared dependencies for FastAPI endpoints.

Provides:
- Authentication (get_current_user)
- Database connection (get_db)
- Rate limiting checks
- Subscription checks (require_subscription)
"""

from fastapi import Depends, Header, HTTPException

from src.auth.supabase import get_supabase_auth, AuthenticationError
from src.data.db import get_db_dependency, get_connection, return_connection
from src.data.rate_limiting import RateLimiter
from src.api.errors import RateLimitError
from src.subscription.service import SubscriptionService, has_access


DEV_USER_ID = "dev-user-123"


def get_db():
    """Get database connection."""
    yield from get_db_dependency()


async def get_current_user(authorization: str = Header(None)) -> str:
    """
    Get current user from Authorization header.

    In dev mode (DEV_MODE=true env var, or no Supabase config):
    - Returns DEV_USER_ID for all requests, no token required
    - The dev user is auto-created at startup

    In production mode (DEV_MODE unset/false with Supabase configured):
    - Requires valid Supabase JWT token
    - Extracts user ID from token's 'sub' claim
    - Auto-creates user in database on first request
    """
    auth = get_supabase_auth()

    # Dev mode: always return dev user, no auth required
    if auth.is_dev_mode:
        return DEV_USER_ID

    # Production mode: require valid JWT
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    token = authorization[7:]

    try:
        # Get user ID and email from JWT
        payload = auth.verify_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Token missing user ID (sub claim)")

        # Extract email from JWT if available
        email = payload.get("email")

        # Ensure user exists in database (auto-create on first request)
        db = get_connection()
        try:
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (id, email) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (user_id, email)
                )
            db.commit()
        finally:
            return_connection(db)  # Return to pool, not close!

        return user_id
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))


def check_rate_limit_card_creation(
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
) -> str:
    """
    Rate limit dependency for card creation.
    Limit: 20 cards per hour per user.
    """
    limiter = RateLimiter(db)
    result = limiter.check_rate_limit(user_id, "card_creation")

    if not result.allowed:
        raise RateLimitError(
            retry_after=result.retry_after,
            limit=result.limit,
            action="card_creation"
        )

    return user_id


def check_rate_limit_regenerate(
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
) -> str:
    """
    Rate limit dependency for media regeneration.
    Limit: 10 regenerations per hour per user.
    """
    limiter = RateLimiter(db)
    result = limiter.check_rate_limit(user_id, "card_regenerate")

    if not result.allowed:
        raise RateLimitError(
            retry_after=result.retry_after,
            limit=result.limit,
            action="card_regenerate"
        )

    return user_id


def require_subscription(
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
) -> str:
    """
    Require active subscription or grandfathered status.

    In dev mode: always grants access.
    In production: checks subscription status.

    Returns user_id if authorized.
    Raises 403 if subscription is required.
    """
    auth = get_supabase_auth()

    # Dev mode: skip subscription check
    if auth.is_dev_mode:
        return user_id

    # Check subscription status
    service = SubscriptionService(db)
    subscription = service.get_subscription(user_id)

    if not has_access(subscription):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "subscription_required",
                "message": "An active subscription is required to access this feature.",
            },
        )

    return user_id
