"""Dynamic module loader for loading modules from Git repositories."""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from loguru import logger

from core.config import settings
from core.registry import ModuleInfo, registry


class ModuleLoader:
    """Loader for dynamically loading modules from Git repositories."""

    def __init__(self, modules_dir: Path | None = None) -> None:
        """
        Initialize module loader.

        Args:
            modules_dir: Directory where modules will be loaded
        """
        self.modules_dir = modules_dir or Path("modules/.loaded")
        self.modules_dir.mkdir(parents=True, exist_ok=True)

    def load_module(
        self,
        name: str,
        repository: str | None = None,
        branch: str = "main",
        local_path: Path | None = None,
        version: str = "1.0.0",
        enabled: bool = True,
    ) -> ModuleInfo:
        """
        Load a module from Git repository or local path.

        Args:
            name: Module name
            repository: Git repository URL (optional if local_path provided)
            branch: Git branch to clone
            local_path: Local path to module (alternative to repository)
            version: Module version
            enabled: Whether module is enabled

        Returns:
            ModuleInfo object

        Raises:
            RuntimeError: If module loading fails
        """
        if not enabled:
            logger.info(f"Module {name} is disabled, skipping")
            module_info = ModuleInfo(name=name, version=version, enabled=False)
            registry.register(module_info)
            return module_info

        try:
            # Determine module path
            if local_path:
                module_path = Path(local_path)
                logger.info(f"Loading module {name} from local path: {module_path}")
            elif repository:
                module_path = self._clone_repository(name, repository, branch)
            else:
                raise ValueError(f"Either repository or local_path must be provided for module {name}")

            # Import module
            router = self._import_module_router(name, module_path)

            # Create module info
            module_info = ModuleInfo(
                name=name,
                version=version,
                router=router,
                enabled=enabled,
            )

            # Register module
            registry.register(module_info)

            logger.success(f"Successfully loaded module: {name} v{version}")
            return module_info

        except Exception as e:
            logger.error(f"Failed to load module {name}: {e}")
            raise RuntimeError(f"Failed to load module {name}") from e

    def _clone_repository(self, name: str, repository: str, branch: str) -> Path:
        """
        Clone Git repository.

        Args:
            name: Module name
            repository: Git repository URL
            branch: Git branch

        Returns:
            Path to cloned repository
        """
        module_path = self.modules_dir / name

        # Remove existing directory if exists
        if module_path.exists():
            logger.warning(f"Module directory {module_path} exists, removing...")
            shutil.rmtree(module_path)

        # Clone repository
        logger.info(f"Cloning {repository} (branch: {branch}) to {module_path}")

        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", "--branch", branch, repository, str(module_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            logger.success(f"Successfully cloned repository for {name}")
            return module_path

        except subprocess.CalledProcessError as e:
            logger.error(f"Git clone failed: {e.stderr}")
            raise

    def _import_module_router(self, name: str, module_path: Path) -> APIRouter | None:
        """
        Import module's router.

        Args:
            name: Module name
            module_path: Path to module directory

        Returns:
            APIRouter instance or None
        """
        # Add module path to sys.path
        if str(module_path) not in sys.path:
            sys.path.insert(0, str(module_path))

        # Try to import router
        router_file = module_path / "router.py"
        if not router_file.exists():
            logger.warning(f"No router.py found in module {name}")
            return None

        # Import module
        spec = importlib.util.spec_from_file_location(f"{name}.router", router_file)
        if spec is None or spec.loader is None:
            logger.error(f"Failed to load spec for {name}")
            return None

        module = importlib.util.module_from_spec(spec)
        sys.modules[f"{name}.router"] = module
        spec.loader.exec_module(module)

        # Get router
        if hasattr(module, "router"):
            logger.info(f"Found router in module {name}")
            return module.router

        logger.warning(f"No 'router' attribute found in {name}/router.py")
        return None

    def load_from_config(self, config: list[dict[str, Any]]) -> list[ModuleInfo]:
        """
        Load multiple modules from configuration.

        Args:
            config: List of module configurations

        Returns:
            List of loaded ModuleInfo objects
        """
        loaded_modules = []

        for module_config in config:
            try:
                module_info = self.load_module(**module_config)
                loaded_modules.append(module_info)
            except Exception as e:
                logger.error(f"Failed to load module {module_config.get('name')}: {e}")
                # Continue loading other modules

        return loaded_modules

    def unload_module(self, name: str) -> None:
        """
        Unload a module.

        Args:
            name: Module name
        """
        registry.unregister(name)
        logger.info(f"Unloaded module: {name}")


# Singleton instance
loader = ModuleLoader()
