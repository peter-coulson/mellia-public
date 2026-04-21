"""
Rate Limiting

Two rate limiting strategies:
1. Exponential backoff - prevents abuse while allowing legitimate retries
2. Sliding window - enforces hard limits per time period (e.g., X requests per hour)

Features:
- Per-user, per-action rate limits
- Exponential backoff with configurable multiplier
- Sliding window for hourly/daily limits
- Automatic cleanup of old records
"""

from datetime import datetime, timedelta, timezone
from dataclasses import dataclass


# Exponential backoff configurations (original)
RATE_LIMITS = {
    "media_generation": {
        "base_cooldown": 5,       # seconds after first attempt
        "max_cooldown": 1800,     # 30 min max
        "multiplier": 2,          # doubles each attempt
        "reset_after": 3600,      # 1 hour of inactivity resets count
    },
    "regenerate": {
        "base_cooldown": 10,
        "max_cooldown": 3600,     # 1 hour max
        "multiplier": 2,
        "reset_after": 86400,     # 24 hours
    },
}

# Sliding window rate limits for expensive operations
SLIDING_WINDOW_LIMITS = {
    "card_creation": {
        "max_requests": 20,
        "window_seconds": 3600,  # 1 hour
    },
    "card_regenerate": {
        "max_requests": 10,
        "window_seconds": 3600,  # 1 hour
    },
}


@dataclass
class RateLimitState:
    """Current rate limit state for a user/action pair."""
    attempt_count: int
    last_attempt_at: datetime


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""
    allowed: bool
    retry_after: int  # seconds until allowed, 0 if allowed


def check_rate_limit(
    db,
    user_id: str,
    action: str,
    now: datetime | None = None,
) -> RateLimitResult:
    """
    Check if user can perform action.

    Args:
        db: PostgreSQL database connection (psycopg2)
        user_id: User identifier
        action: Action type (must be in RATE_LIMITS config)
        now: Current time (defaults to datetime.now(timezone.utc))

    Returns:
        RateLimitResult with allowed flag and retry_after seconds

    Examples:
        >>> result = check_rate_limit(db, "user123", "media_generation")
        >>> if result.allowed:
        ...     # Proceed with action
        ...     record_rate_limit_attempt(db, "user123", "media_generation")
        ... else:
        ...     print(f"Try again in {result.retry_after} seconds")
    """
    if now is None:
        now = datetime.now(timezone.utc)

    config = RATE_LIMITS.get(action)
    if not config:
        raise ValueError(f"Unknown rate limit action: {action}")

    # Get user's rate limit state
    with db.cursor() as cur:
        cur.execute(
            "SELECT attempt_count, last_attempt_at FROM rate_limits WHERE user_id = %s AND action = %s",
            (user_id, action)
        )
        row = cur.fetchone()

    if not row:
        # First attempt - always allowed
        return RateLimitResult(allowed=True, retry_after=0)

    attempt_count, last_attempt_value = row

    # Parse timestamp (handle both string and datetime)
    if isinstance(last_attempt_value, str):
        last_attempt = datetime.fromisoformat(last_attempt_value.replace('Z', '+00:00').replace('+00:00', ''))
    else:
        last_attempt = last_attempt_value

    # Reset if inactive long enough
    if (now - last_attempt).total_seconds() > config["reset_after"]:
        with db.cursor() as cur:
            cur.execute(
                "DELETE FROM rate_limits WHERE user_id = %s AND action = %s",
                (user_id, action)
            )
        db.commit()
        return RateLimitResult(allowed=True, retry_after=0)

    # Calculate required cooldown (exponential backoff)
    cooldown = min(
        config["base_cooldown"] * (config["multiplier"] ** (attempt_count - 1)),
        config["max_cooldown"]
    )

    elapsed = (now - last_attempt).total_seconds()
    if elapsed < cooldown:
        return RateLimitResult(allowed=False, retry_after=int(cooldown - elapsed))

    return RateLimitResult(allowed=True, retry_after=0)


def record_rate_limit_attempt(
    db,
    user_id: str,
    action: str,
    now: datetime | None = None,
) -> None:
    """
    Record an attempt for rate limiting.

    Call this AFTER successfully checking rate limit and performing the action.

    Args:
        db: PostgreSQL database connection (psycopg2)
        user_id: User identifier
        action: Action type
        now: Current time (defaults to datetime.now(timezone.utc))
    """
    if now is None:
        now = datetime.now(timezone.utc)

    with db.cursor() as cur:
        cur.execute("""
            INSERT INTO rate_limits (user_id, action, attempt_count, last_attempt_at)
            VALUES (%s, %s, 1, %s)
            ON CONFLICT(user_id, action) DO UPDATE SET
                attempt_count = rate_limits.attempt_count + 1,
                last_attempt_at = EXCLUDED.last_attempt_at
        """, (user_id, action, now.isoformat()))
    db.commit()


def get_cooldown_seconds(action: str, attempt_count: int) -> int:
    """
    Calculate cooldown seconds for a given attempt count.

    Useful for displaying to users or testing.

    Args:
        action: Action type
        attempt_count: Number of attempts made

    Returns:
        Cooldown in seconds
    """
    config = RATE_LIMITS.get(action)
    if not config:
        raise ValueError(f"Unknown rate limit action: {action}")

    if attempt_count < 1:
        return 0

    return min(
        config["base_cooldown"] * (config["multiplier"] ** (attempt_count - 1)),
        config["max_cooldown"]
    )


def cleanup_stale_rate_limits(db, days: int = 7) -> int:
    """
    Remove rate limit records older than specified days.

    Run daily via cron or on application startup.

    Args:
        db: PostgreSQL database connection (psycopg2)
        days: Delete records older than this many days

    Returns:
        Number of records deleted
    """
    with db.cursor() as cur:
        cur.execute("""
            DELETE FROM rate_limits
            WHERE last_attempt_at < NOW() - INTERVAL '%s days'
        """, (days,))
        rowcount = cur.rowcount
    db.commit()
    return rowcount


# =============================================================================
# SLIDING WINDOW RATE LIMITER
# =============================================================================

@dataclass
class SlidingWindowResult:
    """Result of a sliding window rate limit check."""
    allowed: bool
    remaining: int      # requests remaining in window
    retry_after: int    # seconds until oldest request expires (0 if allowed)
    limit: int          # total limit for reference


class RateLimiter:
    """
    Sliding window rate limiter for expensive operations.

    Uses the rate_limits table to track request timestamps per user/action.
    Implements a sliding window algorithm where requests are counted within
    a rolling time window.

    Example:
        limiter = RateLimiter(db)
        result = limiter.check_rate_limit("user123", "card_creation")
        if result.allowed:
            limiter.record_attempt("user123", "card_creation")
            # proceed with operation
        else:
            # return 429 with retry_after header
    """

    def __init__(self, db):
        self.db = db

    def check_rate_limit(
        self,
        user_id: str,
        action: str,
        now: datetime | None = None,
    ) -> SlidingWindowResult:
        """
        Check if user can perform action within sliding window limits.

        Args:
            user_id: User identifier
            action: Action type (must be in SLIDING_WINDOW_LIMITS)
            now: Current time (defaults to datetime.now(timezone.utc))

        Returns:
            SlidingWindowResult with allowed flag, remaining count, and retry_after
        """
        if now is None:
            now = datetime.now(timezone.utc)

        config = SLIDING_WINDOW_LIMITS.get(action)
        if not config:
            raise ValueError(f"Unknown sliding window action: {action}")

        max_requests = config["max_requests"]
        window_seconds = config["window_seconds"]
        window_start = now - timedelta(seconds=window_seconds)

        # Get current state from database
        with self.db.cursor() as cur:
            cur.execute(
                "SELECT attempt_count, last_attempt_at FROM rate_limits WHERE user_id = %s AND action = %s",
                (user_id, action)
            )
            row = cur.fetchone()

        if not row:
            # No previous requests - allowed
            return SlidingWindowResult(
                allowed=True,
                remaining=max_requests - 1,
                retry_after=0,
                limit=max_requests,
            )

        attempt_count, last_attempt_value = row

        # Parse timestamp
        if isinstance(last_attempt_value, str):
            last_attempt = datetime.fromisoformat(
                last_attempt_value.replace('Z', '+00:00').replace('+00:00', '')
            )
        else:
            last_attempt = last_attempt_value

        # If last attempt is outside window, reset count
        if last_attempt < window_start:
            # All previous requests have expired
            return SlidingWindowResult(
                allowed=True,
                remaining=max_requests - 1,
                retry_after=0,
                limit=max_requests,
            )

        # Check if under limit
        if attempt_count < max_requests:
            return SlidingWindowResult(
                allowed=True,
                remaining=max_requests - attempt_count - 1,
                retry_after=0,
                limit=max_requests,
            )

        # Over limit - calculate when oldest request expires
        # Since we store cumulative count, estimate based on window
        retry_after = int((last_attempt - window_start).total_seconds()) + 1

        return SlidingWindowResult(
            allowed=False,
            remaining=0,
            retry_after=retry_after,
            limit=max_requests,
        )

    def record_attempt(
        self,
        user_id: str,
        action: str,
        now: datetime | None = None,
    ) -> None:
        """
        Record an attempt for sliding window rate limiting.

        Call this AFTER successfully checking rate limit and performing the action.

        Args:
            user_id: User identifier
            action: Action type
            now: Current time (defaults to datetime.now(timezone.utc))
        """
        if now is None:
            now = datetime.now(timezone.utc)

        config = SLIDING_WINDOW_LIMITS.get(action)
        if not config:
            raise ValueError(f"Unknown sliding window action: {action}")

        window_seconds = config["window_seconds"]
        window_start = now - timedelta(seconds=window_seconds)

        # Get current state
        with self.db.cursor() as cur:
            cur.execute(
                "SELECT attempt_count, last_attempt_at FROM rate_limits WHERE user_id = %s AND action = %s",
                (user_id, action)
            )
            row = cur.fetchone()

        if not row:
            # First attempt
            with self.db.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO rate_limits (user_id, action, attempt_count, last_attempt_at)
                    VALUES (%s, %s, 1, %s)
                    """,
                    (user_id, action, now.isoformat())
                )
        else:
            attempt_count, last_attempt_value = row

            # Parse timestamp
            if isinstance(last_attempt_value, str):
                last_attempt = datetime.fromisoformat(
                    last_attempt_value.replace('Z', '+00:00').replace('+00:00', '')
                )
            else:
                last_attempt = last_attempt_value

            if last_attempt < window_start:
                # Window expired, reset count
                with self.db.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE rate_limits
                        SET attempt_count = 1, last_attempt_at = %s
                        WHERE user_id = %s AND action = %s
                        """,
                        (now.isoformat(), user_id, action)
                    )
            else:
                # Increment count within window
                with self.db.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE rate_limits
                        SET attempt_count = attempt_count + 1, last_attempt_at = %s
                        WHERE user_id = %s AND action = %s
                        """,
                        (now.isoformat(), user_id, action)
                    )

        self.db.commit()

    def get_status(
        self,
        user_id: str,
        action: str,
        now: datetime | None = None,
    ) -> SlidingWindowResult:
        """
        Get current rate limit status without recording an attempt.

        Useful for displaying remaining quota to users.
        """
        return self.check_rate_limit(user_id, action, now)
