"""
SDK Registry for managing and accessing AI SDK adapters.
Implements singleton pattern for centralized SDK management.
"""
from typing import Any, Dict, List, Optional, Protocol

from loguru import logger


class SDKAdapter(Protocol):
    """Protocol defining the interface for SDK adapters."""

    name: str
    version: str
    capabilities: List[str]

    async def initialize(self) -> None:
        """Initialize the SDK adapter."""
        ...

    async def shutdown(self) -> None:
        """Shutdown the SDK adapter."""
        ...

    async def health_check(self) -> bool:
        """Check if the SDK is healthy and accessible."""
        ...


class SDKRegistry:
    """
    Registry for managing SDK adapters.
    Provides centralized access to all registered AI SDKs.
    """

    def __init__(self) -> None:
        """Initialize the SDK registry."""
        self._adapters: Dict[str, SDKAdapter] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}

    def register(
        self,
        name: str,
        adapter: SDKAdapter,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Register an SDK adapter.

        Args:
            name: Unique name for the SDK
            adapter: SDK adapter instance
            metadata: Optional metadata about the SDK

        Raises:
            ValueError: If SDK with the same name already registered
        """
        if name in self._adapters:
            raise ValueError(f"SDK '{name}' is already registered")

        self._adapters[name] = adapter
        self._metadata[name] = metadata or {}
        logger.info(f"Registered SDK: {name} (version: {adapter.version})")

    def unregister(self, name: str) -> None:
        """
        Unregister an SDK adapter.

        Args:
            name: Name of the SDK to unregister

        Raises:
            KeyError: If SDK not found
        """
        if name not in self._adapters:
            raise KeyError(f"SDK '{name}' not found in registry")

        del self._adapters[name]
        del self._metadata[name]
        logger.info(f"Unregistered SDK: {name}")

    def get(self, name: str) -> SDKAdapter:
        """
        Get an SDK adapter by name.

        Args:
            name: Name of the SDK

        Returns:
            SDK adapter instance

        Raises:
            KeyError: If SDK not found
        """
        if name not in self._adapters:
            raise KeyError(f"SDK '{name}' not found in registry")

        return self._adapters[name]

    def has(self, name: str) -> bool:
        """
        Check if an SDK is registered.

        Args:
            name: Name of the SDK

        Returns:
            True if SDK is registered, False otherwise
        """
        return name in self._adapters

    def list_sdks(self) -> List[str]:
        """
        Get list of all registered SDK names.

        Returns:
            List of SDK names
        """
        return list(self._adapters.keys())

    def list_by_capability(self, capability: str) -> List[str]:
        """
        Get list of SDKs that support a specific capability.

        Args:
            capability: Capability to search for

        Returns:
            List of SDK names that support the capability
        """
        return [
            name
            for name, adapter in self._adapters.items()
            if capability in adapter.capabilities
        ]

    def get_metadata(self, name: str) -> Dict[str, Any]:
        """
        Get metadata for an SDK.

        Args:
            name: Name of the SDK

        Returns:
            SDK metadata

        Raises:
            KeyError: If SDK not found
        """
        if name not in self._metadata:
            raise KeyError(f"SDK '{name}' not found in registry")

        return self._metadata[name]

    async def initialize_all(self) -> None:
        """Initialize all registered SDK adapters."""
        logger.info(f"Initializing {len(self._adapters)} SDK adapters...")

        for name, adapter in self._adapters.items():
            try:
                await adapter.initialize()
                logger.info(f"Initialized SDK: {name}")
            except Exception as e:
                logger.error(f"Failed to initialize SDK '{name}': {e}", exc_info=True)

    async def shutdown_all(self) -> None:
        """Shutdown all registered SDK adapters."""
        logger.info(f"Shutting down {len(self._adapters)} SDK adapters...")

        for name, adapter in self._adapters.items():
            try:
                await adapter.shutdown()
                logger.info(f"Shutdown SDK: {name}")
            except Exception as e:
                logger.error(f"Failed to shutdown SDK '{name}': {e}", exc_info=True)

    async def health_check_all(self) -> Dict[str, bool]:
        """
        Check health of all registered SDKs.

        Returns:
            Dictionary mapping SDK names to health status
        """
        health_status = {}

        for name, adapter in self._adapters.items():
            try:
                health_status[name] = await adapter.health_check()
            except Exception as e:
                logger.error(f"Health check failed for SDK '{name}': {e}")
                health_status[name] = False

        return health_status

    def get_info(self) -> Dict[str, Any]:
        """
        Get information about all registered SDKs.

        Returns:
            Dictionary with SDK information
        """
        return {
            "total_sdks": len(self._adapters),
            "sdks": {
                name: {
                    "version": adapter.version,
                    "capabilities": adapter.capabilities,
                    "metadata": self._metadata.get(name, {}),
                }
                for name, adapter in self._adapters.items()
            },
        }

    def clear(self) -> None:
        """Clear all registered SDKs."""
        self._adapters.clear()
        self._metadata.clear()
        logger.warning("Cleared all SDKs from registry")


# Global singleton instance
_registry: Optional[SDKRegistry] = None


def get_sdk_registry() -> SDKRegistry:
    """
    Get the global SDK registry instance.

    Returns:
        SDKRegistry singleton instance
    """
    global _registry
    if _registry is None:
        _registry = SDKRegistry()
    return _registry


# Convenience singleton
sdk_registry = get_sdk_registry()
