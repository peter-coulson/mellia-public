"""
Cloud storage providers.

Provides abstraction layer for file storage operations.
"""

from .r2 import R2Client, R2Config

__all__ = [
    "R2Client",
    "R2Config",
]
