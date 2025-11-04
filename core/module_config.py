"""Module configuration loader."""

from pathlib import Path
from typing import Any

import yaml
from loguru import logger


def load_modules_config(config_path: Path | str = "modules/modules.yaml") -> list[dict[str, Any]]:
    """
    Load modules configuration from YAML file.

    Args:
        config_path: Path to modules.yaml file

    Returns:
        List of module configurations

    Raises:
        FileNotFoundError: If config file not found
        yaml.YAMLError: If config file is invalid
    """
    config_file = Path(config_path)

    if not config_file.exists():
        logger.warning(f"Modules config file not found: {config_path}")
        return []

    try:
        with open(config_file, "r") as f:
            config = yaml.safe_load(f)

        if not config or "modules" not in config:
            logger.warning("No modules found in configuration")
            return []

        modules = config["modules"]
        logger.info(f"Loaded {len(modules)} module configurations")
        return modules

    except yaml.YAMLError as e:
        logger.error(f"Failed to parse modules config: {e}")
        raise
