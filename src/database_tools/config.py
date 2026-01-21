"""Configuration loading and management."""

import os
import re
from pathlib import Path
from typing import Any

import yaml

from database_tools.exceptions import ConfigurationError
from database_tools.safety.modes import SafetyConfig, SafetyMode


class ConfigLoader:
    """
    Loads and manages database configuration from settings.yaml.

    Supports:
    - Named connection definitions
    - Environment variable substitution (${VAR} syntax)
    - Default configuration values
    - Validation of required fields
    """

    def __init__(self, config_path: str | Path | None = None):
        """
        Initialize configuration loader.

        Args:
            config_path: Path to settings.yaml file.
                        If None, searches in common locations.
        """
        self.config_path = self._find_config_path(config_path)
        self.config_data: dict[str, Any] = {}
        self.connections: dict[str, dict[str, Any]] = {}
        self.safety_config: SafetyConfig | None = None

        if self.config_path and self.config_path.exists():
            self.load()

    def _find_config_path(self, config_path: str | Path | None) -> Path | None:
        """
        Find configuration file in standard locations.

        Args:
            config_path: Explicit path or None to search.

        Returns:
            Path to config file or None if not found.
        """
        if config_path:
            return Path(config_path)

        # Search in standard locations
        search_paths = [
            Path.cwd() / "settings.yaml",
            Path.cwd() / ".amplifier" / "settings.yaml",
            Path.home() / ".amplifier" / "settings.yaml",
        ]

        for path in search_paths:
            if path.exists():
                return path

        return None

    def load(self) -> None:
        """
        Load configuration from YAML file.

        Raises:
            ConfigurationError: If configuration is invalid.
        """
        if not self.config_path or not self.config_path.exists():
            return

        try:
            with open(self.config_path, "r") as f:
                data = yaml.safe_load(f)

            if not data:
                return

            # Extract database configuration
            self.config_data = data.get("tools", {}).get("database", {})

            # Load connections
            self.connections = self.config_data.get("connections", {})

            # Substitute environment variables in connections
            self.connections = self._substitute_env_vars(self.connections)

            # Load safety configuration
            self.safety_config = self._load_safety_config()

        except yaml.YAMLError as e:
            raise ConfigurationError(
                f"Failed to parse configuration file: {e}",
                details={"path": str(self.config_path)},
            )
        except Exception as e:
            raise ConfigurationError(
                f"Failed to load configuration: {e}",
                details={"path": str(self.config_path)},
            )

    def _substitute_env_vars(self, data: Any) -> Any:
        """
        Recursively substitute environment variables in configuration.

        Supports ${VAR} and ${VAR:-default} syntax.

        Args:
            data: Configuration data (dict, list, or str).

        Returns:
            Data with environment variables substituted.
        """
        if isinstance(data, dict):
            return {k: self._substitute_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._substitute_env_vars(item) for item in data]
        elif isinstance(data, str):
            return self._substitute_env_var_string(data)
        else:
            return data

    def _substitute_env_var_string(self, value: str) -> str:
        """
        Substitute environment variables in a string.

        Args:
            value: String potentially containing ${VAR} references.

        Returns:
            String with variables substituted.
        """
        # Pattern: ${VAR} or ${VAR:-default}
        pattern = r"\$\{([^}:]+)(?::-(.*?))?\}"

        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ""
            return os.environ.get(var_name, default_value)

        return re.sub(pattern, replacer, value)

    def _load_safety_config(self) -> SafetyConfig:
        """
        Load safety configuration from config data.

        Returns:
            SafetyConfig with loaded or default values.
        """
        mode_str = self.config_data.get("default_mode", "read_only")
        mode = SafetyMode.READ_ONLY if mode_str == "read_only" else SafetyMode.READ_WRITE

        return SafetyConfig(
            mode=mode,
            max_rows=self.config_data.get("max_rows", 1000),
            default_limit=self.config_data.get("default_limit", 100),
            query_timeout=self.config_data.get("query_timeout", 30),
        )

    def get_connection(self, name: str) -> dict[str, Any]:
        """
        Get connection configuration by name.

        Args:
            name: Connection name.

        Returns:
            Connection configuration dictionary.

        Raises:
            ConfigurationError: If connection not found.
        """
        if name not in self.connections:
            raise ConfigurationError(
                f"Connection '{name}' not found in configuration. "
                f"Available connections: {list(self.connections.keys())}",
                details={"connection_name": name, "available": list(self.connections.keys())},
            )

        return self.connections[name].copy()

    def get_safety_config(self) -> SafetyConfig:
        """
        Get safety configuration.

        Returns:
            SafetyConfig instance.
        """
        if self.safety_config is None:
            # Return default configuration
            return SafetyConfig()
        return self.safety_config

    def has_connection(self, name: str) -> bool:
        """
        Check if a named connection exists.

        Args:
            name: Connection name.

        Returns:
            True if connection exists, False otherwise.
        """
        return name in self.connections

    def list_connections(self) -> list[str]:
        """
        List all available connection names.

        Returns:
            List of connection names.
        """
        return list(self.connections.keys())


# Global configuration instance
_global_config: ConfigLoader | None = None


def get_global_config() -> ConfigLoader:
    """
    Get or create global configuration instance.

    Returns:
        Global ConfigLoader instance.
    """
    global _global_config
    if _global_config is None:
        _global_config = ConfigLoader()
    return _global_config


def reset_global_config() -> None:
    """Reset global configuration (useful for testing)."""
    global _global_config
    _global_config = None


def set_global_config(config: ConfigLoader) -> None:
    """Set global configuration instance (useful for testing)."""
    global _global_config
    _global_config = config
