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

            # Import module (returns router, socket_app tuple)
            router, socket_app = self._import_module_router(name, module_path)

            # Create module info
            module_info = ModuleInfo(
                name=name,
                version=version,
                router=router,
                socket_app=socket_app,
                enabled=enabled,
            )

            # Register module
            registry.register(module_info)

            if socket_app:
                logger.success(f"Successfully loaded module: {name} v{version} (with Socket.IO)")
            else:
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
        Import module's router and initialize with dependencies (DI pattern).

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

        # Register module as a package first (for relative imports)
        init_file = module_path / "__init__.py"
        if init_file.exists() and name not in sys.modules:
            package_spec = importlib.util.spec_from_file_location(
                name,
                init_file,
                submodule_search_locations=[str(module_path)]
            )
            if package_spec and package_spec.loader:
                package = importlib.util.module_from_spec(package_spec)
                sys.modules[name] = package
                package_spec.loader.exec_module(package)
                logger.debug(f"Registered {name} as package")

        # Import router module
        spec = importlib.util.spec_from_file_location(f"{name}.router", router_file)
        if spec is None or spec.loader is None:
            logger.error(f"Failed to load spec for {name}")
            return None

        module = importlib.util.module_from_spec(spec)
        sys.modules[f"{name}.router"] = module
        spec.loader.exec_module(module)

        # Check for factory function (DI pattern - preferred)
        if hasattr(module, "create_router"):
            logger.info(f"Found create_router() in module {name}, injecting dependencies")
            dependencies = self._prepare_dependencies()
            try:
                result = module.create_router(**dependencies)

                # Handle both router-only and (router, socket_app) returns
                if isinstance(result, tuple):
                    router, socket_app = result
                    logger.success(f"Successfully created router and Socket.IO app for {name} with DI")
                    return router, socket_app
                else:
                    router = result
                    logger.success(f"Successfully created router for {name} with DI")
                    return router, None

            except Exception as e:
                logger.error(f"Failed to call create_router() for {name}: {e}")
                raise

        # Fallback to legacy pattern (for backward compatibility)
        elif hasattr(module, "router"):
            logger.warning(f"Module {name} using legacy pattern (no DI). Consider updating to create_router().")
            return module.router, None

        logger.warning(f"No 'create_router()' or 'router' found in {name}/router.py")
        return None, None

    def _prepare_dependencies(self) -> dict[str, Any]:
        """
        Prepare dependencies to inject into modules.

        Returns:
            Dictionary with all dependencies modules need
        """
        from core.database import get_db
        from core.dependencies import get_current_user_id
        from core.redis import get_redis
        from core.security import (
            create_access_token,
            create_refresh_token,
            decode_token,
            hash_password,
            verify_password,
        )

        return {
            # Database
            "get_db": get_db,
            # Redis
            "get_redis": get_redis,
            # Security & Hashing
            "hash_password": hash_password,
            "verify_password": verify_password,
            "create_access_token": create_access_token,
            "create_refresh_token": create_refresh_token,
            "decode_token": decode_token,
            # Authentication
            "get_current_user_id": get_current_user_id,
            # Configuration (ALL settings accessible to modules)
            "config": {
                # Core settings
                "app_name": settings.APP_NAME,
                "app_env": settings.APP_ENV,
                "debug": settings.DEBUG,
                "host": settings.HOST,
                "port": settings.PORT,
                # Security
                "secret_key": settings.SECRET_KEY,
                "access_token_expire_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
                "refresh_token_expire_days": settings.REFRESH_TOKEN_EXPIRE_DAYS,
                # Database
                "database_url": settings.DATABASE_URL,
                # Redis
                "redis_url": settings.REDIS_URL,
                # AI Providers
                "openai_api_key": settings.OPENAI_API_KEY,
                "anthropic_api_key": settings.ANTHROPIC_API_KEY,
                # Onboarding Bot
                "onboarding_bot_name": settings.ONBOARDING_BOT_NAME,
                "onboarding_bot_avatar_url": settings.ONBOARDING_BOT_AVATAR_URL,
                "onboarding_bot_websocket_path": settings.ONBOARDING_BOT_WEBSOCKET_PATH,
                "onboarding_session_ttl": settings.ONBOARDING_SESSION_TTL,
                "onboarding_gpt_model": settings.ONBOARDING_GPT_MODEL,
                "onboarding_gpt_temperature": settings.ONBOARDING_GPT_TEMPERATURE,
                "onboarding_gpt_max_tokens": settings.ONBOARDING_GPT_MAX_TOKENS,
                # Storage Service
                "storage_mode": settings.STORAGE_MODE,
                "storage_local_path": settings.STORAGE_LOCAL_PATH,
                "storage_max_file_size": settings.STORAGE_MAX_FILE_SIZE,
                "s3_endpoint_url": settings.S3_ENDPOINT_URL,
                "s3_access_key_id": settings.S3_ACCESS_KEY_ID,
                "s3_secret_access_key": settings.S3_SECRET_ACCESS_KEY,
                "s3_bucket_name": settings.S3_BUCKET_NAME,
                "s3_region": settings.S3_REGION,
                "s3_public_url": settings.S3_PUBLIC_URL,
                "s3_presigned_url_expiration": settings.S3_PRESIGNED_URL_EXPIRATION,
            },
        }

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
