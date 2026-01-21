"""Connection lifecycle management."""

import logging
from typing import Any

from database_tools.adapters.base import DatabaseAdapter
from database_tools.exceptions import ConnectionError

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages database connections with lifecycle handling.

    Features:
    - Named connection registry
    - Connection reuse
    - Health validation
    - Automatic cleanup
    """

    def __init__(self):
        """Initialize connection manager."""
        self._connections: dict[str, DatabaseAdapter] = {}
        self._connection_configs: dict[str, dict[str, Any]] = {}

    def register_connection(
        self,
        name: str,
        adapter: DatabaseAdapter,
        config: dict[str, Any],
    ) -> None:
        """
        Register a connection with the manager.

        Args:
            name: Connection name.
            adapter: Database adapter instance.
            config: Connection configuration.
        """
        self._connections[name] = adapter
        self._connection_configs[name] = config
        logger.info(f"Registered connection: {name} ({adapter.database_type})")

    def get_connection(self, name: str) -> DatabaseAdapter:
        """
        Get a connection by name.

        Args:
            name: Connection name.

        Returns:
            DatabaseAdapter instance.

        Raises:
            ConnectionError: If connection not found or invalid.
        """
        if name not in self._connections:
            raise ConnectionError(
                f"Connection '{name}' not found. "
                f"Available connections: {list(self._connections.keys())}",
                details={"connection_name": name, "available": list(self._connections.keys())},
            )

        adapter = self._connections[name]

        # Validate connection is still alive
        if not adapter.validate_connection():
            logger.warning(f"Connection '{name}' is no longer valid, reconnecting...")
            try:
                adapter.connect()
            except Exception as e:
                raise ConnectionError(
                    f"Failed to reconnect to '{name}': {e}",
                    details={"connection_name": name, "error": str(e)},
                )

        return adapter

    def has_connection(self, name: str) -> bool:
        """
        Check if a connection exists.

        Args:
            name: Connection name.

        Returns:
            True if connection exists, False otherwise.
        """
        return name in self._connections

    def close_connection(self, name: str) -> None:
        """
        Close a specific connection.

        Args:
            name: Connection name.
        """
        if name in self._connections:
            try:
                self._connections[name].close()
                logger.info(f"Closed connection: {name}")
            except Exception as e:
                logger.error(f"Error closing connection '{name}': {e}")
            finally:
                del self._connections[name]
                if name in self._connection_configs:
                    del self._connection_configs[name]

    def close_all(self) -> None:
        """Close all connections."""
        for name in list(self._connections.keys()):
            self.close_connection(name)
        logger.info("Closed all connections")

    def list_connections(self) -> list[str]:
        """
        List all registered connection names.

        Returns:
            List of connection names.
        """
        return list(self._connections.keys())

    def get_connection_info(self, name: str) -> dict[str, Any]:
        """
        Get information about a connection.

        Args:
            name: Connection name.

        Returns:
            Dictionary with connection information.
        """
        if name not in self._connections:
            raise ConnectionError(f"Connection '{name}' not found")

        adapter = self._connections[name]
        config = self._connection_configs.get(name, {})

        return {
            "name": name,
            "type": adapter.database_type,
            "connected": adapter.is_connected,
            "mode": config.get("mode", "read_only"),
        }

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close all connections."""
        self.close_all()
        return False


# Global connection manager instance
_global_manager: ConnectionManager | None = None


def get_global_manager() -> ConnectionManager:
    """
    Get or create global connection manager.

    Returns:
        Global ConnectionManager instance.
    """
    global _global_manager
    if _global_manager is None:
        _global_manager = ConnectionManager()
    return _global_manager


def reset_global_manager() -> None:
    """Reset global connection manager (useful for testing)."""
    global _global_manager
    if _global_manager is not None:
        _global_manager.close_all()
    _global_manager = None
