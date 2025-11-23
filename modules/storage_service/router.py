"""API router for storage service."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from modules.storage_service.schemas import FileDeleteResponse, FileInfoResponse, FileUploadResponse
from modules.storage_service.service import StorageService
from modules.storage_service.storage_adapter import create_storage_adapter


def create_router(
    get_db,
    get_current_user_id,
    config: dict,
    **kwargs,
) -> APIRouter:
    """
    Create and configure storage router with dependency injection.

    Args:
        get_db: Database session dependency
        get_current_user_id: Current user ID dependency
        config: Configuration dictionary
        **kwargs: Additional dependencies (ignored)

    Returns:
        Configured APIRouter
    """
    router = APIRouter(prefix="/storage", tags=["Storage"])

    # Create storage adapter based on configuration
    storage_config = {
        "storage_mode": config.get("storage_mode", "local"),
        "storage_local_path": config.get("storage_local_path", "./storage"),
        "s3_endpoint_url": config.get("s3_endpoint_url"),
        "s3_access_key_id": config.get("s3_access_key_id"),
        "s3_secret_access_key": config.get("s3_secret_access_key"),
        "s3_bucket_name": config.get("s3_bucket_name"),
        "s3_region": config.get("s3_region", "ru-central1"),
        "s3_public_url": config.get("s3_public_url"),
    }

    try:
        storage_adapter = create_storage_adapter(storage_config)
        max_file_size = config.get("storage_max_file_size", 10 * 1024 * 1024)
        storage_service = StorageService(storage_adapter, max_file_size)
        logger.success(f"Storage service initialized in {storage_config['storage_mode']} mode")
    except Exception as e:
        logger.error(f"Failed to initialize storage service: {e}")
        raise

    @router.post("/upload", response_model=FileUploadResponse, status_code=201)
    async def upload_file(
        file: Annotated[UploadFile, File(description="File to upload")],
        is_public: Annotated[bool, Form(description="Make file publicly accessible")] = False,
        db: AsyncSession = Depends(get_db),
        user_id: uuid.UUID = Depends(get_current_user_id),
    ) -> FileUploadResponse:
        """
        Upload a file.

        Args:
            file: File to upload (multipart/form-data)
            is_public: Whether file should be publicly accessible
            db: Database session
            user_id: Current user ID

        Returns:
            FileUploadResponse with file metadata
        """
        logger.info(f"User {user_id} uploading file: {file.filename}")
        return await storage_service.upload_file(file, user_id, db, is_public)

    @router.get("/file/{file_id}", response_model=FileInfoResponse)
    async def get_file(
        file_id: uuid.UUID,
        db: AsyncSession = Depends(get_db),
        user_id: uuid.UUID = Depends(get_current_user_id),
    ) -> FileInfoResponse:
        """
        Get file information and URL.

        Args:
            file_id: File ID
            db: Database session
            user_id: Current user ID

        Returns:
            FileInfoResponse with file metadata and URL
        """
        logger.info(f"User {user_id} requesting file: {file_id}")
        presigned_expiration = config.get("s3_presigned_url_expiration", 3600)
        return await storage_service.get_file(file_id, user_id, db, presigned_expiration)

    @router.delete("/file/{file_id}", response_model=FileDeleteResponse)
    async def delete_file(
        file_id: uuid.UUID,
        db: AsyncSession = Depends(get_db),
        user_id: uuid.UUID = Depends(get_current_user_id),
    ) -> FileDeleteResponse:
        """
        Delete a file.

        Args:
            file_id: File ID
            db: Database session
            user_id: Current user ID

        Returns:
            FileDeleteResponse with deletion status
        """
        logger.info(f"User {user_id} deleting file: {file_id}")
        return await storage_service.delete_file(file_id, user_id, db)

    @router.get("/health", status_code=200)
    async def health_check() -> dict:
        """
        Health check endpoint.

        Returns:
            Health status
        """
        return {
            "status": "healthy",
            "service": "storage",
            "mode": storage_config["storage_mode"],
        }

    return router

