"""Shared utility functions."""

from datetime import datetime
from typing import Any


def utcnow() -> datetime:
    """
    Get current UTC datetime.

    Returns:
        Current UTC datetime
    """
    return datetime.utcnow()


def to_dict(obj: Any, exclude: set[str] | None = None) -> dict:
    """
    Convert SQLAlchemy model to dictionary.

    Args:
        obj: SQLAlchemy model instance
        exclude: Set of fields to exclude

    Returns:
        Dictionary representation
    """
    exclude = exclude or set()

    if hasattr(obj, "__table__"):
        return {
            column.name: getattr(obj, column.name)
            for column in obj.__table__.columns
            if column.name not in exclude
        }

    return {}
