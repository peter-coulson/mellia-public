"""
Custom exceptions and error handlers for the API.
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from src.data.rate_limiting import SLIDING_WINDOW_LIMITS


class RateLimitError(Exception):
    """Raised when rate limit is exceeded."""
    def __init__(self, retry_after: int, limit: int, action: str):
        self.retry_after = retry_after
        self.limit = limit
        self.action = action
        super().__init__(f"Rate limit exceeded for {action}")


async def rate_limit_exception_handler(request, exc: RateLimitError):
    """Handle rate limit errors with proper 429 response."""
    config = SLIDING_WINDOW_LIMITS.get(exc.action, {})
    window_hours = config.get("window_seconds", 3600) // 3600

    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded. Maximum {exc.limit} requests per {window_hours} hour(s).",
            "retry_after": exc.retry_after,
            "limit": exc.limit,
        },
        headers={"Retry-After": str(exc.retry_after)},
    )


def register_exception_handlers(app: FastAPI):
    """Register all custom exception handlers with the app."""
    app.add_exception_handler(RateLimitError, rate_limit_exception_handler)
