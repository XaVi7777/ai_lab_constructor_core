"""
Module Manager - Use case for managing AI SDK modules.
Handles module lifecycle, health checks, and status monitoring.
"""
from pathlib import Path
from typing import Dict, List, Optional

from loguru import logger

from core.events import Event, EventBus
from core.loader import ModuleConfig, ModuleLoader
from core.registry import get_sdk_registry
from domain.entities.module import Module, ModuleStatus


class ModuleManager:
    """
    Manages AI SDK modules.
    Handles module loading, activation, deactivation, and health monitoring.
    """

    def __init__(
        self, storage_path: Path, event_bus: Optional[EventBus] = None
    ) -> None:
        """
        Initialize module manager.

        Args:
            storage_path: Path where modules are stored
            event_bus: Optional event bus for publishing events
        """
        self.loader = ModuleLoader(storage_path)
        self.sdk_registry = get_sdk_registry()
        self.event_bus = event_bus
        self._modules: Dict[str, Module] = {}

    async def load_modules_from_config(self, config_file: Path) -> List[str]:
        """
        Load modules from configuration file.

        Args:
            config_file: Path to configuration file

        Returns:
            List of successfully loaded module names
        """
        logger.info(f"Loading modules from config: {config_file}")

        loaded_names = await self.loader.load_from_config_file(config_file)

        # Create module entities
        for name in loaded_names:
            if self.sdk_registry.has(name):
                adapter = self.sdk_registry.get(name)
                metadata = self.sdk_registry.get_metadata(name)

                module = Module(
                    name=name,
                    version=adapter.version,
                    status=ModuleStatus.ACTIVE,
                    capabilities=adapter.capabilities,
                    repository=metadata.get("repository"),
                    branch=metadata.get("branch", "main"),
                    entrypoint=metadata.get("entrypoint", ""),
                )

                self._modules[name] = module

                # Publish event
                if self.event_bus:
                    await self.event_bus.publish(
                        Event(
                            type="module.loaded",
                            payload={
                                "module_name": name,
                                "version": adapter.version,
                                "capabilities": adapter.capabilities,
                            },
                        )
                    )

        logger.info(f"Successfully loaded {len(loaded_names)} modules")
        return loaded_names

    async def activate_module(self, name: str) -> Module:
        """
        Activate a module.

        Args:
            name: Module name

        Returns:
            Updated module entity

        Raises:
            KeyError: If module not found
        """
        if name not in self._modules:
            raise KeyError(f"Module '{name}' not found")

        module = self._modules[name]

        try:
            # Initialize SDK adapter
            adapter = self.sdk_registry.get(name)
            await adapter.initialize()

            module.activate()
            logger.info(f"Activated module: {name}")

            # Publish event
            if self.event_bus:
                await self.event_bus.publish(
                    Event(
                        type="module.activated",
                        payload={"module_name": name},
                    )
                )

            return module

        except Exception as e:
            logger.error(f"Failed to activate module '{name}': {e}")
            module.mark_error(str(e))
            raise

    async def deactivate_module(self, name: str) -> Module:
        """
        Deactivate a module.

        Args:
            name: Module name

        Returns:
            Updated module entity

        Raises:
            KeyError: If module not found
        """
        if name not in self._modules:
            raise KeyError(f"Module '{name}' not found")

        module = self._modules[name]

        try:
            # Shutdown SDK adapter
            adapter = self.sdk_registry.get(name)
            await adapter.shutdown()

            module.deactivate()
            logger.info(f"Deactivated module: {name}")

            # Publish event
            if self.event_bus:
                await self.event_bus.publish(
                    Event(
                        type="module.deactivated",
                        payload={"module_name": name},
                    )
                )

            return module

        except Exception as e:
            logger.error(f"Failed to deactivate module '{name}': {e}")
            module.mark_error(str(e))
            raise

    async def check_module_health(self, name: str) -> bool:
        """
        Check health of a module.

        Args:
            name: Module name

        Returns:
            True if module is healthy

        Raises:
            KeyError: If module not found
        """
        if name not in self._modules:
            raise KeyError(f"Module '{name}' not found")

        module = self._modules[name]

        try:
            adapter = self.sdk_registry.get(name)
            is_healthy = await adapter.health_check()

            module.update_health_status(is_healthy)
            logger.debug(f"Health check for '{name}': {'healthy' if is_healthy else 'unhealthy'}")

            return is_healthy

        except Exception as e:
            logger.error(f"Health check failed for '{name}': {e}")
            module.update_health_status(False)
            return False

    async def check_all_health(self) -> Dict[str, bool]:
        """
        Check health of all modules.

        Returns:
            Dictionary mapping module names to health status
        """
        health_status = {}

        for name in self._modules.keys():
            health_status[name] = await self.check_module_health(name)

        return health_status

    def get_module(self, name: str) -> Module:
        """
        Get a module by name.

        Args:
            name: Module name

        Returns:
            Module entity

        Raises:
            KeyError: If module not found
        """
        if name not in self._modules:
            raise KeyError(f"Module '{name}' not found")

        return self._modules[name]

    def list_modules(self) -> List[Module]:
        """
        Get list of all modules.

        Returns:
            List of module entities
        """
        return list(self._modules.values())

    def list_active_modules(self) -> List[Module]:
        """
        Get list of active modules.

        Returns:
            List of active module entities
        """
        return [m for m in self._modules.values() if m.status == ModuleStatus.ACTIVE]

    def get_modules_by_capability(self, capability: str) -> List[Module]:
        """
        Get modules that support a specific capability.

        Args:
            capability: Capability to search for

        Returns:
            List of modules with the capability
        """
        return [m for m in self._modules.values() if m.has_capability(capability)]

    def get_module_info(self, name: str) -> Dict[str, any]:
        """
        Get detailed information about a module.

        Args:
            name: Module name

        Returns:
            Dictionary with module information

        Raises:
            KeyError: If module not found
        """
        if name not in self._modules:
            raise KeyError(f"Module '{name}' not found")

        module = self._modules[name]
        return module.to_dict()

    def get_all_modules_info(self) -> List[Dict[str, any]]:
        """
        Get information about all modules.

        Returns:
            List of module information dictionaries
        """
        return [module.to_dict() for module in self._modules.values()]
