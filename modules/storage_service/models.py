"""Database models for storage service."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class StoredFile(Base):
    """Model for stored files metadata."""

    __tablename__ = "stored_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        comment="File owner",
    )
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Original filename",
    )
    key: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
        comment="Storage key (path in S3 or local filesystem)",
    )
    mime_type: Mapped[str] = mapped_column(
        String(127),
        nullable=False,
        comment="MIME type of the file",
    )
    size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="File size in bytes",
    )
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether file is publicly accessible",
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        comment="Upload timestamp",
    )

    def __repr__(self) -> str:
        """String representation of StoredFile."""
        return f"<StoredFile(id={self.id}, filename={self.filename}, size={self.size})>"

