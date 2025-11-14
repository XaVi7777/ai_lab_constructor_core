"""Business logic for storage service."""

import uuid
from datetime import datetime
from typing import BinaryIO

from fastapi import HTTPException, UploadFile
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.storage_service.models import StoredFile
from modules.storage_service.schemas import FileDeleteResponse, FileInfoResponse, FileUploadResponse
from modules.storage_service.storage_adapter import StorageAdapter


class StorageService:
    """Service for file storage operations."""

    def __init__(self, storage_adapter: StorageAdapter, max_file_size: int = 10 * 1024 * 1024):
        """
        Initialize storage service.

        Args:
            storage_adapter: Storage adapter instance
            max_file_size: Maximum file size in bytes
        """
        self.storage_adapter = storage_adapter
        self.max_file_size = max_file_size

    def _generate_storage_key(self, user_id: uuid.UUID, filename: str) -> str:
        """
        Generate unique storage key for file.

        Args:
            user_id: User ID
            filename: Original filename

        Returns:
            Storage key (path)
        """
        # Generate unique key: user_id/timestamp_uuid_filename
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        safe_filename = filename.replace(" ", "_").replace("/", "_")
        return f"{user_id}/{timestamp}_{unique_id}_{safe_filename}"

    async def upload_file(
        self,
        file: UploadFile,
        user_id: uuid.UUID,
        db: AsyncSession,
        is_public: bool = False,
    ) -> FileUploadResponse:
        """
        Upload file and save metadata.

        Args:
            file: Uploaded file
            user_id: User ID
            db: Database session
            is_public: Whether file should be publicly accessible

        Returns:
            FileUploadResponse with file information

        Raises:
            HTTPException: If file is too large or upload fails
        """
        # Validate file size
        content = await file.read()
        file_size = len(content)

        if file_size > self.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size is {self.max_file_size / (1024 * 1024):.2f}MB",
            )

        if file_size == 0:
            raise HTTPException(status_code=400, detail="File is empty")

        # Reset file pointer
        await file.seek(0)

        # Generate storage key
        storage_key = self._generate_storage_key(user_id, file.filename or "unknown")

        try:
            # Upload to storage
            await self.storage_adapter.upload(
                key=storage_key,
                file=file.file,
                content_type=file.content_type or "application/octet-stream",
            )

            # Save metadata to database
            stored_file = StoredFile(
                id=uuid.uuid4(),
                user_id=user_id,
                filename=file.filename or "unknown",
                key=storage_key,
                mime_type=file.content_type or "application/octet-stream",
                size=file_size,
                is_public=is_public,
                uploaded_at=datetime.utcnow(),
            )

            db.add(stored_file)
            await db.commit()
            await db.refresh(stored_file)

            logger.info(f"File uploaded successfully: {stored_file.id} ({stored_file.filename})")

            return FileUploadResponse(
                file_id=stored_file.id,
                filename=stored_file.filename,
                mime_type=stored_file.mime_type,
                size=stored_file.size,
                is_public=stored_file.is_public,
                uploaded_at=stored_file.uploaded_at,
            )

        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            await db.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")

    async def get_file(
        self,
        file_id: uuid.UUID,
        user_id: uuid.UUID,
        db: AsyncSession,
        presigned_expiration: int = 3600,
    ) -> FileInfoResponse:
        """
        Get file information and URL.

        Args:
            file_id: File ID
            user_id: User ID (for permission check)
            db: Database session
            presigned_expiration: Presigned URL expiration time

        Returns:
            FileInfoResponse with file information and URL

        Raises:
            HTTPException: If file not found or access denied
        """
        # Get file metadata from database
        result = await db.execute(select(StoredFile).where(StoredFile.id == file_id))
        stored_file = result.scalar_one_or_none()

        if not stored_file:
            raise HTTPException(status_code=404, detail="File not found")

        # Check permissions (only owner can access private files)
        if not stored_file.is_public and stored_file.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get file URL
        try:
            file_url = await self.storage_adapter.get_url(
                key=stored_file.key,
                is_public=stored_file.is_public,
                expiration=presigned_expiration,
            )

            return FileInfoResponse(
                file_id=stored_file.id,
                filename=stored_file.filename,
                mime_type=stored_file.mime_type,
                size=stored_file.size,
                is_public=stored_file.is_public,
                uploaded_at=stored_file.uploaded_at,
                url=file_url,
            )

        except Exception as e:
            logger.error(f"Error getting file URL: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to get file URL: {str(e)}")

    async def delete_file(
        self,
        file_id: uuid.UUID,
        user_id: uuid.UUID,
        db: AsyncSession,
    ) -> FileDeleteResponse:
        """
        Delete file from storage and database.

        Args:
            file_id: File ID
            user_id: User ID (for permission check)
            db: Database session

        Returns:
            FileDeleteResponse with deletion status

        Raises:
            HTTPException: If file not found or access denied
        """
        # Get file metadata from database
        result = await db.execute(select(StoredFile).where(StoredFile.id == file_id))
        stored_file = result.scalar_one_or_none()

        if not stored_file:
            raise HTTPException(status_code=404, detail="File not found")

        # Check permissions (only owner can delete)
        if stored_file.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        try:
            # Delete from storage
            storage_deleted = await self.storage_adapter.delete(stored_file.key)

            # Delete from database
            await db.delete(stored_file)
            await db.commit()

            logger.info(f"File deleted successfully: {file_id}")

            return FileDeleteResponse(
                file_id=file_id,
                success=True,
                message="File deleted successfully" if storage_deleted else "File deleted from database, but storage deletion failed",
            )

        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            await db.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to delete file: {str(e)}")

