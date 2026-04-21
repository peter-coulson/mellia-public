"""
Authentication module for Mellia API.

Provides Supabase JWT verification for production and dev mode fallback.
"""

from src.auth.supabase import SupabaseAuth, get_supabase_auth

__all__ = ["SupabaseAuth", "get_supabase_auth"]
