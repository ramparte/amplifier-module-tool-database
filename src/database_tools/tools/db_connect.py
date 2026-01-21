"""Database connection tool."""

import logging
from typing import Any

from database_tools.adapters.sqlite import SQLiteAdapter
from database_tools.config import get_global_config
from database_tools.connection_manager import get_global_manager
from database_tools.exceptions import ConfigurationError, ConnectionError

logger = logging.getLogger(__name__)

# Tool JSON schema for Amplifier
DB_CONNECT_SCHEMA = {
    "name": "db_connect",
    "description": (
        "Establish or verify a database connection. "
        "Use named connections from settings.yaml or provide inline connection parameters. "
        "Connections are reused across calls."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "connection_name": {
                "type": "string",
                "description": "Name of connection defined in settings.yaml (recommended)",
            },
            "type": {
                "type": "string",
                "enum": ["sqlite"],
                "description": "Database type (sqlite for Phase 1, more coming in Phase 2)",
            },
            "path": {
                "type": "string",
                "description": "Path to SQLite database file or ':memory:' for in-memory (inline connection)",
            },
            "mode": {
                "type": "string",
                "enum": ["read_only", "read_write"],
                "description": "Connection mode (default: read_only)",
                "default": "read_only",
            },
        },
        "oneOf": [
            {"required": ["connection_name"]},
            {"required": ["type", "path"]},
        ],
    },
}


def db_connect(
    connection_name: str | None = None,
    type: str | None = None,
    path: str | None = None,
    mode: str = "read_only",
) -> dict[str, Any]:
    """
    Establish or verify a database connection.

    Two modes of operation:
    1. Named connection: Use connection_name to reference a connection from settings.yaml
    2. Inline connection: Provide type and path directly

    Args:
        connection_name: Name of connection from settings.yaml.
        type: Database type (sqlite for Phase 1).
        path: Database file path (for SQLite).
        mode: Connection mode (read_only or read_write).

    Returns:
        Dictionary with connection status:
        {
            "success": True/False,
            "connection_name": str,
            "database_type": str,
            "mode": str,
            "message": str,
            "error": str (if failed)
        }

    Examples:
        # Named connection from settings.yaml
        >>> db_connect(connection_name="local_app")

        # Inline connection
        >>> db_connect(type="sqlite", path="./data/app.db", mode="read_only")
    """
    try:
        manager = get_global_manager()
        config = get_global_config()

        # Determine connection configuration
        if connection_name:
            # Named connection from config
            if not config.has_connection(connection_name):
                return {
                    "success": False,
                    "error": f"Connection '{connection_name}' not found in configuration",
                    "available_connections": config.list_connections(),
                }

            conn_config = config.get_connection(connection_name)
            conn_name = connection_name

        elif type and path:
            # Inline connection
            conn_config = {
                "type": type,
                "path": path,
                "mode": mode,
            }
            # Generate name for inline connection
            conn_name = f"inline_{type}_{hash(path) % 10000}"

        else:
            return {
                "success": False,
                "error": "Must provide either connection_name or (type and path)",
            }

        # Check if connection already exists and is valid
        if manager.has_connection(conn_name):
            try:
                adapter = manager.get_connection(conn_name)
                if adapter.validate_connection():
                    return {
                        "success": True,
                        "connection_name": conn_name,
                        "database_type": adapter.database_type,
                        "mode": conn_config.get("mode", "read_only"),
                        "message": "Connection already established and valid",
                    }
            except ConnectionError:
                # Connection exists but is invalid - will recreate below
                manager.close_connection(conn_name)

        # Create new connection
        db_type = conn_config.get("type", "").lower()

        if db_type == "sqlite":
            adapter = SQLiteAdapter(conn_config)
        else:
            return {
                "success": False,
                "error": f"Unsupported database type: {db_type}. Phase 1 supports: sqlite",
            }

        # Connect
        adapter.connect()

        # Register with manager
        manager.register_connection(conn_name, adapter, conn_config)

        logger.info(f"Successfully connected: {conn_name} ({db_type})")

        return {
            "success": True,
            "connection_name": conn_name,
            "database_type": db_type,
            "mode": conn_config.get("mode", "read_only"),
            "message": "Connection established successfully",
        }

    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except ConnectionError as e:
        logger.error(f"Connection error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except Exception as e:
        logger.error(f"Unexpected error in db_connect: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Unexpected error: {e}",
        }
