"""Pydantic schemas for storage service."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class FileUploadResponse(BaseModel):
    """Response schema for file upload."""

    file_id: UUID = Field(description="Unique file identifier")
    filename: str = Field(description="Original filename")
    mime_type: str = Field(description="MIME type")
    size: int = Field(description="File size in bytes")
    is_public: bool = Field(description="Whether file is publicly accessible")
    uploaded_at: datetime = Field(description="Upload timestamp")

    class Config:
        """Pydantic config."""

        from_attributes = True


class FileInfoResponse(BaseModel):
    """Response schema for file information."""

    file_id: UUID = Field(description="Unique file identifier")
    filename: str = Field(description="Original filename")
    mime_type: str = Field(description="MIME type")
    size: int = Field(description="File size in bytes")
    is_public: bool = Field(description="Whether file is publicly accessible")
    uploaded_at: datetime = Field(description="Upload timestamp")
    url: str = Field(description="File URL (public or presigned)")

    class Config:
        """Pydantic config."""

        from_attributes = True


class FileDeleteResponse(BaseModel):
    """Response schema for file deletion."""

    file_id: UUID = Field(description="Deleted file identifier")
    success: bool = Field(description="Whether deletion was successful")
    message: str = Field(description="Status message")

