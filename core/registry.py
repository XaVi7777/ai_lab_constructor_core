"""Module registry for managing loaded modules."""

from typing import Any

from fastapi import APIRouter
from loguru import logger


class ModuleInfo:
    """Information about a loaded module."""

    def __init__(
        self,
        name: str,
        version: str,
        router: APIRouter | None = None,
        enabled: bool = True,
        socket_app: Any | None = None,
    ) -> None:
        """
        Initialize module info.

        Args:
            name: Module name
            version: Module version
            router: FastAPI router instance
            enabled: Whether module is enabled
            socket_app: Socket.IO ASGI app (optional)
        """
        self.name = name
        self.version = version
        self.router = router
        self.enabled = enabled
        self.socket_app = socket_app
        self.metadata: dict[str, Any] = {}

    def __repr__(self) -> str:
        return f"<ModuleInfo(name={self.name}, version={self.version}, enabled={self.enabled})>"


class ModuleRegistry:
    """Registry for managing loaded modules (Singleton pattern)."""

    _instance: "ModuleRegistry | None" = None

    def __new__(cls) -> "ModuleRegistry":
        """Create singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._modules: dict[str, ModuleInfo] = {}
        return cls._instance

    def register(self, module_info: ModuleInfo) -> None:
        """
        Register a module.

        Args:
            module_info: Module information
        """
        self._modules[module_info.name] = module_info
        logger.info(f"Registered module: {module_info.name} v{module_info.version}")

    def unregister(self, name: str) -> None:
        """
        Unregister a module.

        Args:
            name: Module name
        """
        if name in self._modules:
            del self._modules[name]
            logger.info(f"Unregistered module: {name}")

    def get(self, name: str) -> ModuleInfo | None:
        """
        Get module info by name.

        Args:
            name: Module name

        Returns:
            ModuleInfo or None if not found
        """
        return self._modules.get(name)

    def get_all(self) -> list[ModuleInfo]:
        """
        Get all registered modules.

        Returns:
            List of all module info objects
        """
        return list(self._modules.values())

    def get_enabled(self) -> list[ModuleInfo]:
        """
        Get all enabled modules.

        Returns:
            List of enabled module info objects
        """
        return [m for m in self._modules.values() if m.enabled]

    def is_registered(self, name: str) -> bool:
        """
        Check if module is registered.

        Args:
            name: Module name

        Returns:
            True if module is registered
        """
        return name in self._modules

    def clear(self) -> None:
        """Clear all registered modules."""
        self._modules.clear()
        logger.info("Cleared all modules from registry")


# Singleton instance
registry = ModuleRegistry()
