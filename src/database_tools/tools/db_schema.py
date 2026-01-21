"""Database schema exploration tool."""

import logging
from typing import Any

from database_tools.connection_manager import get_global_manager
from database_tools.exceptions import ConnectionError, SchemaError

logger = logging.getLogger(__name__)

# Tool JSON schema for Amplifier
DB_SCHEMA_SCHEMA = {
    "name": "db_schema",
    "description": (
        "Explore database structure including tables, columns, indexes, and relationships. "
        "Returns comprehensive schema information for analysis and understanding."
    ),
    "parameters": {
        "type": "object",
        "required": ["connection_name"],
        "properties": {
            "connection_name": {
                "type": "string",
                "description": "Name of the database connection to inspect",
            },
            "table_name": {
                "type": "string",
                "description": "Optional: specific table to inspect (returns all tables if omitted)",
            },
            "include_indexes": {
                "type": "boolean",
                "description": "Include index information (default: true)",
                "default": True,
            },
            "include_foreign_keys": {
                "type": "boolean",
                "description": "Include foreign key relationships (default: true)",
                "default": True,
            },
        },
    },
}


def db_schema(
    connection_name: str,
    table_name: str | None = None,
    include_indexes: bool = True,
    include_foreign_keys: bool = True,
) -> dict[str, Any]:
    """
    Explore database schema structure.

    Returns information about tables, columns, data types, indexes, and relationships.
    Use this to understand database structure before querying.

    Args:
        connection_name: Name of the database connection.
        table_name: Optional specific table to inspect.
        include_indexes: Whether to include index information.
        include_foreign_keys: Whether to include foreign key relationships.

    Returns:
        Dictionary with schema information:
        {
            "success": True/False,
            "database_type": str,
            "total_tables": int,
            "tables": [
                {
                    "name": str,
                    "columns": [
                        {
                            "name": str,
                            "type": str,
                            "nullable": bool,
                            "default": any,
                            "primary_key": bool
                        }
                    ],
                    "indexes": [...],  # if include_indexes
                    "foreign_keys": [...],  # if include_foreign_keys
                }
            ]
        }

    Examples:
        # Get all tables
        >>> db_schema(connection_name="local_app")

        # Get specific table with all details
        >>> db_schema(
        ...     connection_name="local_app",
        ...     table_name="users",
        ...     include_indexes=True,
        ...     include_foreign_keys=True
        ... )
    """
    try:
        manager = get_global_manager()

        # Get connection
        adapter = manager.get_connection(connection_name)

        # Get schema information
        schema_info = adapter.get_schema(
            table_name=table_name,
            include_indexes=include_indexes,
            include_foreign_keys=include_foreign_keys,
        )

        # Convert to dictionary format
        tables_data = []
        for table in schema_info.tables:
            table_dict = {
                "name": table.name,
                "columns": [
                    {
                        "name": col.name,
                        "type": col.type,
                        "nullable": col.nullable,
                        "default": col.default,
                        "primary_key": col.primary_key,
                    }
                    for col in table.columns
                ],
            }

            if include_indexes:
                table_dict["indexes"] = [
                    {
                        "name": idx.name,
                        "columns": idx.columns,
                        "unique": idx.unique,
                    }
                    for idx in table.indexes
                ]

            if include_foreign_keys:
                table_dict["foreign_keys"] = [
                    {
                        "column": fk.column,
                        "referenced_table": fk.referenced_table,
                        "referenced_column": fk.referenced_column,
                        "on_delete": fk.on_delete,
                        "on_update": fk.on_update,
                    }
                    for fk in table.foreign_keys
                ]

            tables_data.append(table_dict)

        logger.info(f"Retrieved schema for {connection_name}: {len(tables_data)} tables")

        return {
            "success": True,
            "database_type": schema_info.database_type,
            "total_tables": schema_info.total_tables,
            "tables": tables_data,
        }

    except ConnectionError as e:
        logger.error(f"Connection error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except SchemaError as e:
        logger.error(f"Schema error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except Exception as e:
        logger.error(f"Unexpected error in db_schema: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Unexpected error: {e}",
        }
