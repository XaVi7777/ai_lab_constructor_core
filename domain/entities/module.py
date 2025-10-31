"""
Module domain entity.
Represents an AI SDK module in the system.
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ModuleStatus(str, Enum):
    """Module status enumeration."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    LOADING = "loading"


class Module(BaseModel):
    """
    Module entity representing an AI SDK module.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique module identifier")
    name: str = Field(..., description="Module name")
    version: str = Field(..., description="Module version")
    description: Optional[str] = Field(None, description="Module description")
    status: ModuleStatus = Field(default=ModuleStatus.INACTIVE, description="Module status")
    capabilities: List[str] = Field(default_factory=list, description="Module capabilities")
    repository: Optional[str] = Field(None, description="Git repository URL")
    branch: str = Field(default="main", description="Git branch")
    entrypoint: str = Field(..., description="Module entrypoint")
    config: Dict[str, Any] = Field(default_factory=dict, description="Module configuration")
    health_status: bool = Field(default=False, description="Health check status")
    last_health_check: Optional[datetime] = Field(
        None, description="Last health check timestamp"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Update timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    def activate(self) -> None:
        """Activate the module."""
        self.status = ModuleStatus.ACTIVE
        self.updated_at = datetime.utcnow()

    def deactivate(self) -> None:
        """Deactivate the module."""
        self.status = ModuleStatus.INACTIVE
        self.updated_at = datetime.utcnow()

    def mark_error(self, error: str) -> None:
        """
        Mark module as having an error.

        Args:
            error: Error message
        """
        self.status = ModuleStatus.ERROR
        self.config["last_error"] = error
        self.updated_at = datetime.utcnow()

    def update_health_status(self, is_healthy: bool) -> None:
        """
        Update health check status.

        Args:
            is_healthy: Whether the module is healthy
        """
        self.health_status = is_healthy
        self.last_health_check = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def has_capability(self, capability: str) -> bool:
        """
        Check if module has a specific capability.

        Args:
            capability: Capability to check

        Returns:
            True if module has the capability
        """
        return capability in self.capabilities

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert module to dictionary representation.

        Returns:
            Dictionary representation of the module
        """
        return {
            "id": str(self.id),
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "status": self.status.value,
            "capabilities": self.capabilities,
            "repository": self.repository,
            "branch": self.branch,
            "health_status": self.health_status,
            "last_health_check": (
                self.last_health_check.isoformat() if self.last_health_check else None
            ),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
