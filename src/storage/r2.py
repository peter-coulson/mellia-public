"""
Cloudflare R2 Storage Client

Provides async interface to Cloudflare R2 (S3-compatible) object storage.
Used for storing generated images and audio files.
"""

import os
from dataclasses import dataclass

import aioboto3
from botocore.config import Config as BotoConfig


@dataclass
class R2Config:
    """Configuration for R2 storage."""

    account_id: str | None = None
    access_key_id: str | None = None
    secret_access_key: str | None = None
    bucket_name: str | None = None
    public_url: str | None = None

    @classmethod
    def from_env(cls) -> "R2Config":
        """Create config from environment variables."""
        return cls(
            account_id=os.environ.get("R2_ACCOUNT_ID"),
            access_key_id=os.environ.get("R2_ACCESS_KEY_ID"),
            secret_access_key=os.environ.get("R2_SECRET_ACCESS_KEY"),
            bucket_name=os.environ.get("R2_BUCKET_NAME"),
            public_url=os.environ.get("R2_PUBLIC_URL"),
        )

    @property
    def endpoint_url(self) -> str:
        """Get R2 endpoint URL from account ID."""
        if not self.account_id:
            raise ValueError("R2_ACCOUNT_ID environment variable not set")
        return f"https://{self.account_id}.r2.cloudflarestorage.com"


class R2Client:
    """
    Async client for Cloudflare R2 object storage.

    R2 is S3-compatible, so we use aioboto3 for async operations.

    Usage:
        client = R2Client()
        url = await client.upload_bytes(b"content", "path/to/file.txt", "text/plain")
        exists = await client.exists("path/to/file.txt")
        url = client.get_public_url("path/to/file.txt")
    """

    def __init__(self, config: R2Config | None = None):
        """
        Initialize R2 client.

        Args:
            config: R2 configuration. If None, loads from environment.
        """
        self.config = config or R2Config.from_env()
        self._session = aioboto3.Session()

    def _get_client_kwargs(self) -> dict:
        """Get kwargs for creating S3 client."""
        if not self.config.access_key_id:
            raise ValueError("R2_ACCESS_KEY_ID environment variable not set")
        if not self.config.secret_access_key:
            raise ValueError("R2_SECRET_ACCESS_KEY environment variable not set")

        return {
            "service_name": "s3",
            "endpoint_url": self.config.endpoint_url,
            "aws_access_key_id": self.config.access_key_id,
            "aws_secret_access_key": self.config.secret_access_key,
            "config": BotoConfig(
                signature_version="s3v4",
                retries={"max_attempts": 3, "mode": "adaptive"},
            ),
        }

    async def upload_bytes(
        self,
        data: bytes,
        key: str,
        content_type: str,
    ) -> str:
        """
        Upload bytes to R2 storage.

        Args:
            data: File content as bytes
            key: Storage key (path) for the file
            content_type: MIME type of the content

        Returns:
            Public URL of the uploaded file
        """
        if not self.config.bucket_name:
            raise ValueError("R2_BUCKET_NAME environment variable not set")

        async with self._session.client(**self._get_client_kwargs()) as client:
            await client.put_object(
                Bucket=self.config.bucket_name,
                Key=key,
                Body=data,
                ContentType=content_type,
            )

        return self.get_public_url(key)

    async def exists(self, key: str) -> bool:
        """
        Check if an object exists in R2.

        Args:
            key: Storage key to check

        Returns:
            True if object exists, False otherwise
        """
        if not self.config.bucket_name:
            raise ValueError("R2_BUCKET_NAME environment variable not set")

        async with self._session.client(**self._get_client_kwargs()) as client:
            try:
                await client.head_object(
                    Bucket=self.config.bucket_name,
                    Key=key,
                )
                return True
            except client.exceptions.ClientError:
                return False

    def get_public_url(self, key: str) -> str:
        """
        Get public URL for a storage key.

        Args:
            key: Storage key

        Returns:
            Public URL for the object

        Raises:
            ValueError: If R2_PUBLIC_URL is not configured
        """
        if not self.config.public_url:
            raise ValueError("R2_PUBLIC_URL environment variable not set")

        base = self.config.public_url.rstrip("/")
        return f"{base}/{key}"

    async def delete(self, key: str) -> None:
        """
        Delete an object from R2.

        Args:
            key: Storage key to delete
        """
        if not self.config.bucket_name:
            raise ValueError("R2_BUCKET_NAME environment variable not set")

        async with self._session.client(**self._get_client_kwargs()) as client:
            await client.delete_object(
                Bucket=self.config.bucket_name,
                Key=key,
            )

    async def download_bytes(self, key: str) -> bytes:
        """
        Download object content as bytes.

        Args:
            key: Storage key to download

        Returns:
            Object content as bytes
        """
        if not self.config.bucket_name:
            raise ValueError("R2_BUCKET_NAME environment variable not set")

        async with self._session.client(**self._get_client_kwargs()) as client:
            response = await client.get_object(
                Bucket=self.config.bucket_name,
                Key=key,
            )
            return await response["Body"].read()
