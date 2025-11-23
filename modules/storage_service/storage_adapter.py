"""Storage adapters for different storage backends (local, S3)."""

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

import aioboto3
from loguru import logger


class StorageAdapter(ABC):
    """Abstract base class for storage adapters."""

    @abstractmethod
    async def upload(self, key: str, file: BinaryIO, content_type: str) -> str:
        """
        Upload file to storage.

        Args:
            key: Storage key (path)
            file: File object
            content_type: MIME type

        Returns:
            Storage key
        """
        pass

    @abstractmethod
    async def get_url(self, key: str, is_public: bool = False, expiration: int = 3600) -> str:
        """
        Get file URL.

        Args:
            key: Storage key
            is_public: Whether to return public URL
            expiration: Presigned URL expiration time (seconds)

        Returns:
            File URL
        """
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """
        Delete file from storage.

        Args:
            key: Storage key

        Returns:
            True if deletion was successful
        """
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """
        Check if file exists.

        Args:
            key: Storage key

        Returns:
            True if file exists
        """
        pass


class LocalStorageAdapter(StorageAdapter):
    """Local filesystem storage adapter."""

    def __init__(self, base_path: str = "./storage"):
        """
        Initialize local storage adapter.

        Args:
            base_path: Base directory for file storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized LocalStorageAdapter with base_path: {self.base_path}")

    async def upload(self, key: str, file: BinaryIO, content_type: str) -> str:
        """Upload file to local filesystem."""
        file_path = self.base_path / key
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Write file
        with open(file_path, "wb") as f:
            f.write(file.read())

        logger.info(f"Uploaded file to local storage: {file_path}")
        return key

    async def get_url(self, key: str, is_public: bool = False, expiration: int = 3600) -> str:
        """Get file URL (for local storage, return relative path)."""
        # In local mode, return a relative path that can be served by FastAPI
        return f"/storage/files/{key}"

    async def delete(self, key: str) -> bool:
        """Delete file from local filesystem."""
        file_path = self.base_path / key
        try:
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted file from local storage: {file_path}")
                return True
            else:
                logger.warning(f"File not found for deletion: {file_path}")
                return False
        except Exception as e:
            logger.error(f"Error deleting file {file_path}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """Check if file exists in local filesystem."""
        file_path = self.base_path / key
        return file_path.exists()


class S3StorageAdapter(StorageAdapter):
    """S3-compatible storage adapter (Yandex Object Storage)."""

    def __init__(
        self,
        endpoint_url: str,
        access_key_id: str,
        secret_access_key: str,
        bucket_name: str,
        region: str = "ru-central1",
        public_url: str | None = None,
    ):
        """
        Initialize S3 storage adapter.

        Args:
            endpoint_url: S3 endpoint URL
            access_key_id: Access key ID
            secret_access_key: Secret access key
            bucket_name: Bucket name
            region: Region name
            public_url: CDN URL for public files
        """
        self.endpoint_url = endpoint_url
        self.access_key_id = access_key_id
        self.secret_access_key = secret_access_key
        self.bucket_name = bucket_name
        self.region = region
        self.public_url = public_url

        logger.info(f"Initialized S3StorageAdapter with bucket: {bucket_name}")

    async def upload(self, key: str, file: BinaryIO, content_type: str) -> str:
        """Upload file to S3."""
        session = aioboto3.Session()

        async with session.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
            region_name=self.region,
        ) as s3_client:
            try:
                await s3_client.put_object(
                    Bucket=self.bucket_name,
                    Key=key,
                    Body=file.read(),
                    ContentType=content_type,
                )
                logger.info(f"Uploaded file to S3: {key}")
                return key
            except Exception as e:
                logger.error(f"Error uploading file to S3: {e}")
                raise

    async def get_url(self, key: str, is_public: bool = False, expiration: int = 3600) -> str:
        """Get file URL (public or presigned)."""
        # If public and CDN URL is configured
        if is_public and self.public_url:
            return f"{self.public_url}/{key}"

        # Generate presigned URL
        session = aioboto3.Session()

        async with session.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
            region_name=self.region,
        ) as s3_client:
            try:
                url = await s3_client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.bucket_name, "Key": key},
                    ExpiresIn=expiration,
                )
                return url
            except Exception as e:
                logger.error(f"Error generating presigned URL: {e}")
                raise

    async def delete(self, key: str) -> bool:
        """Delete file from S3."""
        session = aioboto3.Session()

        async with session.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
            region_name=self.region,
        ) as s3_client:
            try:
                await s3_client.delete_object(Bucket=self.bucket_name, Key=key)
                logger.info(f"Deleted file from S3: {key}")
                return True
            except Exception as e:
                logger.error(f"Error deleting file from S3: {e}")
                return False

    async def exists(self, key: str) -> bool:
        """Check if file exists in S3."""
        session = aioboto3.Session()

        async with session.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
            region_name=self.region,
        ) as s3_client:
            try:
                await s3_client.head_object(Bucket=self.bucket_name, Key=key)
                return True
            except Exception:
                return False


def create_storage_adapter(config: dict) -> StorageAdapter:
    """
    Factory function to create storage adapter based on configuration.

    Args:
        config: Configuration dictionary

    Returns:
        StorageAdapter instance

    Raises:
        ValueError: If storage mode is invalid or required settings are missing
    """
    storage_mode = config.get("storage_mode", "local")

    if storage_mode == "local":
        return LocalStorageAdapter(base_path=config.get("storage_local_path", "./storage"))
    elif storage_mode == "s3":
        # Validate S3 settings
        required_keys = ["s3_endpoint_url", "s3_access_key_id", "s3_secret_access_key", "s3_bucket_name"]
        missing_keys = [key for key in required_keys if not config.get(key)]

        if missing_keys:
            raise ValueError(f"Missing required S3 configuration: {', '.join(missing_keys)}")

        return S3StorageAdapter(
            endpoint_url=config["s3_endpoint_url"],
            access_key_id=config["s3_access_key_id"],
            secret_access_key=config["s3_secret_access_key"],
            bucket_name=config["s3_bucket_name"],
            region=config.get("s3_region", "ru-central1"),
            public_url=config.get("s3_public_url"),
        )
    else:
        raise ValueError(f"Invalid storage mode: {storage_mode}. Must be 'local' or 's3'")

