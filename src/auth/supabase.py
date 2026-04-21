"""
Supabase JWT authentication for Mellia API.

Provides JWT token verification using Supabase's JWKS endpoint or legacy JWT secret.
Falls back to dev mode when neither is configured.
"""

import os
import json
from typing import Optional
from urllib.request import urlopen, Request
from jose import jwt, JWTError, ExpiredSignatureError


class AuthenticationError(Exception):
    """Raised when authentication fails."""
    pass


class SupabaseAuth:
    """
    Supabase JWT authentication handler.

    Supports both new JWKS-based verification (ES256) and legacy shared secret (HS256).
    Validates signature, expiration, and audience claims.

    Dev mode is enabled when:
    - DEV_MODE=true environment variable is set, OR
    - Neither supabase_url nor jwt_secret is configured

    In dev mode, accepts any token and returns a fixed dev user ID.
    """

    def __init__(
        self,
        supabase_url: Optional[str] = None,
        anon_key: Optional[str] = None,
        jwt_secret: Optional[str] = None,
        jwt_audience: str = "authenticated",
        dev_mode: Optional[bool] = None,
    ):
        """
        Initialize SupabaseAuth.

        Args:
            supabase_url: Supabase project URL (for JWKS verification).
            anon_key: Supabase anon key (required for JWKS endpoint).
            jwt_secret: Legacy JWT secret for HS256 verification.
            jwt_audience: Expected audience claim (default: "authenticated").
            dev_mode: Explicit dev mode flag. If None, auto-detect from config.
        """
        self.supabase_url = supabase_url
        self.anon_key = anon_key
        self.jwt_secret = jwt_secret
        self.jwt_audience = jwt_audience
        self._dev_mode = dev_mode
        self._jwks_cache: Optional[dict] = None

    @property
    def is_dev_mode(self) -> bool:
        """Check if running in dev mode.

        Dev mode is enabled when:
        - Explicitly set via dev_mode parameter, OR
        - Neither supabase_url nor jwt_secret is configured
        """
        if self._dev_mode is not None:
            return self._dev_mode
        return self.supabase_url is None and self.jwt_secret is None

    @property
    def jwks_url(self) -> Optional[str]:
        """Get JWKS endpoint URL."""
        if not self.supabase_url:
            return None
        return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"

    def _get_jwks(self) -> dict:
        """Fetch JWKS from Supabase (cached)."""
        if self._jwks_cache is not None:
            return self._jwks_cache

        if not self.jwks_url:
            raise AuthenticationError("JWKS URL not configured")

        if not self.anon_key:
            raise AuthenticationError("SUPABASE_ANON_KEY required for JWKS verification")

        try:
            req = Request(self.jwks_url, headers={"apikey": self.anon_key})
            with urlopen(req) as response:
                self._jwks_cache = json.loads(response.read())
                return self._jwks_cache
        except Exception as e:
            raise AuthenticationError(f"Failed to fetch JWKS: {e}")

    def verify_token(self, token: str) -> dict:
        """
        Verify a JWT token and return the decoded payload.

        Args:
            token: The JWT token string to verify.

        Returns:
            dict: The decoded JWT payload.

        Raises:
            AuthenticationError: If the token is invalid, expired, or
                                 has an incorrect audience.
        """
        if self.is_dev_mode:
            # In dev mode, return a minimal payload with token as user ID
            return {"sub": token, "aud": self.jwt_audience}

        try:
            # Prefer JWKS verification if URL is configured
            if self.jwks_url:
                jwks = self._get_jwks()
                payload = jwt.decode(
                    token,
                    jwks,
                    algorithms=["ES256", "RS256", "HS256"],
                    audience=self.jwt_audience,
                )
            # Fall back to legacy shared secret
            elif self.jwt_secret:
                payload = jwt.decode(
                    token,
                    self.jwt_secret,
                    algorithms=["HS256"],
                    audience=self.jwt_audience,
                )
            else:
                raise AuthenticationError("No verification method configured")

            return payload

        except ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except JWTError as e:
            error_msg = str(e).lower()
            if "audience" in error_msg:
                raise AuthenticationError("Invalid token audience")
            elif "signature" in error_msg:
                raise AuthenticationError("Invalid token signature")
            else:
                raise AuthenticationError(f"Invalid token: {e}")

    def get_user_id(self, token: str) -> str:
        """
        Extract user ID from a JWT token.

        Args:
            token: The JWT token string.

        Returns:
            str: The user ID from the 'sub' claim.

        Raises:
            AuthenticationError: If the token is invalid or missing 'sub' claim.
        """
        payload = self.verify_token(token)

        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Token missing user ID (sub claim)")

        return user_id


# Module-level instance for convenience
_auth_instance: Optional[SupabaseAuth] = None


def get_supabase_auth() -> SupabaseAuth:
    """
    Get the configured SupabaseAuth instance.

    Creates a singleton instance using environment variables:
    - DEV_MODE: Set to "true" to enable dev mode (skips JWT verification).
    - SUPABASE_URL: Project URL for JWKS verification (recommended).
    - SUPABASE_ANON_KEY: Anon key for JWKS endpoint (required with SUPABASE_URL).
    - SUPABASE_JWT_SECRET: Legacy shared secret (fallback for HS256).
    - SUPABASE_JWT_AUDIENCE: Optional, defaults to "authenticated".

    Returns:
        SupabaseAuth: The configured authentication handler.
    """
    global _auth_instance

    if _auth_instance is None:
        # Check for explicit dev mode
        dev_mode_str = os.environ.get("DEV_MODE", "").lower()
        dev_mode = True if dev_mode_str == "true" else None  # None = auto-detect

        supabase_url = os.environ.get("SUPABASE_URL")
        anon_key = os.environ.get("SUPABASE_ANON_KEY")
        jwt_secret = os.environ.get("SUPABASE_JWT_SECRET")
        jwt_audience = os.environ.get("SUPABASE_JWT_AUDIENCE", "authenticated")

        _auth_instance = SupabaseAuth(
            supabase_url=supabase_url,
            anon_key=anon_key,
            jwt_secret=jwt_secret,
            jwt_audience=jwt_audience,
            dev_mode=dev_mode,
        )

        if _auth_instance.is_dev_mode:
            import logging
            logging.warning(
                "Running in DEV MODE - JWT verification is disabled. "
                "All requests will use the dev user."
            )

    return _auth_instance


def reset_auth_instance() -> None:
    """
    Reset the auth instance. Useful for testing.
    """
    global _auth_instance
    _auth_instance = None
