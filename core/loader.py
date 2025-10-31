"""
Dynamic module loader for AI SDK plugins.
Loads modules from Git repositories and local directories.
"""
import asyncio
import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from loguru import logger
from pydantic import BaseModel, Field

from core.registry import SDKAdapter, get_sdk_registry


class ModuleConfig(BaseModel):
    """Configuration for a module."""

    name: str = Field(..., description="Module name")
    version: str = Field(default="1.0.0", description="Module version")
    entrypoint: str = Field(..., description="Module entrypoint (e.g., 'sdk:OpenAIClient')")
    repository: Optional[str] = Field(None, description="Git repository URL")
    branch: str = Field(default="main", description="Git branch to use")
    dependencies: List[str] = Field(default_factory=list, description="Python dependencies")
    capabilities: List[str] = Field(default_factory=list, description="Module capabilities")
    enabled: bool = Field(default=True, description="Whether module is enabled")


class ModuleLoader:
    """
    Dynamic loader for AI SDK modules.
    Supports loading from Git repositories and local directories.
    """

    def __init__(self, storage_path: Path) -> None:
        """
        Initialize module loader.

        Args:
            storage_path: Path where modules are stored
        """
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._loaded_modules: Dict[str, Any] = {}
        self.registry = get_sdk_registry()

    async def load_from_config_file(self, config_file: Path) -> List[str]:
        """
        Load modules from a configuration file.

        Args:
            config_file: Path to YAML configuration file

        Returns:
            List of loaded module names
        """
        if not config_file.exists():
            logger.warning(f"Config file not found: {config_file}")
            return []

        with open(config_file, "r") as f:
            config_data = yaml.safe_load(f)

        modules_config = config_data.get("modules", [])
        loaded_modules = []

        for module_data in modules_config:
            try:
                module_config = ModuleConfig(**module_data)
                if module_config.enabled:
                    await self.load_module(module_config)
                    loaded_modules.append(module_config.name)
            except Exception as e:
                logger.error(f"Failed to load module {module_data.get('name')}: {e}")

        return loaded_modules

    async def load_module(self, config: ModuleConfig) -> None:
        """
        Load a module from configuration.

        Args:
            config: Module configuration

        Raises:
            Exception: If module loading fails
        """
        logger.info(f"Loading module: {config.name}")

        # Clone repository if URL provided
        if config.repository:
            await self._clone_repository(config)

        # Get module directory
        module_dir = self.storage_path / config.name
        if not module_dir.exists():
            raise FileNotFoundError(f"Module directory not found: {module_dir}")

        # Install dependencies if specified
        if config.dependencies:
            await self._install_dependencies(config.dependencies)

        # Load module dynamically
        adapter = await self._load_adapter(config, module_dir)

        # Register in SDK registry
        metadata = {
            "repository": config.repository,
            "branch": config.branch,
            "version": config.version,
            "entrypoint": config.entrypoint,
        }
        self.registry.register(config.name, adapter, metadata)

        self._loaded_modules[config.name] = adapter
        logger.info(f"Successfully loaded module: {config.name}")

    async def _clone_repository(self, config: ModuleConfig) -> None:
        """
        Clone a Git repository for a module.

        Args:
            config: Module configuration
        """
        if not config.repository:
            return

        module_dir = self.storage_path / config.name

        # Skip if already exists
        if module_dir.exists():
            logger.info(f"Module directory already exists, skipping clone: {config.name}")
            return

        logger.info(f"Cloning repository: {config.repository}")

        try:
            # Clone repository
            process = await asyncio.create_subprocess_exec(
                "git",
                "clone",
                "--branch",
                config.branch,
                config.repository,
                str(module_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise RuntimeError(f"Git clone failed: {stderr.decode()}")

            logger.info(f"Successfully cloned: {config.name}")

        except Exception as e:
            logger.error(f"Failed to clone repository for {config.name}: {e}")
            raise

    async def _install_dependencies(self, dependencies: List[str]) -> None:
        """
        Install Python dependencies for a module.

        Args:
            dependencies: List of package names
        """
        if not dependencies:
            return

        logger.info(f"Installing dependencies: {', '.join(dependencies)}")

        try:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "pip",
                "install",
                *dependencies,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise RuntimeError(f"Dependency installation failed: {stderr.decode()}")

            logger.info("Dependencies installed successfully")

        except Exception as e:
            logger.error(f"Failed to install dependencies: {e}")
            raise

    async def _load_adapter(self, config: ModuleConfig, module_dir: Path) -> SDKAdapter:
        """
        Dynamically load SDK adapter from module.

        Args:
            config: Module configuration
            module_dir: Path to module directory

        Returns:
            SDK adapter instance

        Raises:
            ImportError: If module cannot be loaded
        """
        # Parse entrypoint (e.g., "sdk:OpenAIClient")
        module_name, class_name = config.entrypoint.split(":")

        # Build module file path
        module_file = module_dir / f"{module_name}.py"
        if not module_file.exists():
            raise FileNotFoundError(f"Module file not found: {module_file}")

        # Load module dynamically
        spec = importlib.util.spec_from_file_location(f"modules.{config.name}", module_file)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module spec from {module_file}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[f"modules.{config.name}"] = module
        spec.loader.exec_module(module)

        # Get adapter class
        adapter_class = getattr(module, class_name)

        # Instantiate adapter
        adapter = adapter_class(
            name=config.name, version=config.version, capabilities=config.capabilities
        )

        return adapter

    async def reload_module(self, name: str) -> None:
        """
        Reload a module.

        Args:
            name: Module name

        Raises:
            KeyError: If module not found
        """
        if name not in self._loaded_modules:
            raise KeyError(f"Module '{name}' not loaded")

        logger.info(f"Reloading module: {name}")

        # Shutdown current instance
        adapter = self._loaded_modules[name]
        await adapter.shutdown()

        # Unregister
        self.registry.unregister(name)

        # TODO: Reload from config
        logger.warning("Module reload not fully implemented")

    def list_loaded_modules(self) -> List[str]:
        """
        Get list of loaded module names.

        Returns:
            List of module names
        """
        return list(self._loaded_modules.keys())

    async def sync_modules(self, config_file: Path) -> None:
        """
        Synchronize modules with configuration file.
        Clones repositories if needed.

        Args:
            config_file: Path to modules configuration file
        """
        logger.info("Synchronizing modules...")

        if not config_file.exists():
            logger.warning(f"Config file not found: {config_file}")
            return

        with open(config_file, "r") as f:
            config_data = yaml.safe_load(f)

        modules_config = config_data.get("modules", [])

        for module_data in modules_config:
            try:
                module_config = ModuleConfig(**module_data)
                if module_config.repository:
                    await self._clone_repository(module_config)
            except Exception as e:
                logger.error(f"Failed to sync module {module_data.get('name')}: {e}")

        logger.info("Module synchronization completed")
