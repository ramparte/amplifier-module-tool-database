"""Database query execution tool."""

import logging
from typing import Any

from database_tools.config import get_global_config
from database_tools.connection_manager import get_global_manager
from database_tools.exceptions import (
    ConnectionError,
    PermissionError,
    QueryExecutionError,
    QueryValidationError,
    TimeoutError,
)
from database_tools.safety.validator import QueryValidator

logger = logging.getLogger(__name__)

# Tool JSON schema for Amplifier
DB_QUERY_SCHEMA = {
    "name": "db_query",
    "description": (
        "Execute a read-only SQL query (SELECT) with safety features. "
        "Phase 1: Only SELECT queries allowed. Automatic row limits and timeouts applied. "
        "Use parameterized queries to prevent SQL injection."
    ),
    "parameters": {
        "type": "object",
        "required": ["connection_name", "query"],
        "properties": {
            "connection_name": {
                "type": "string",
                "description": "Name of the database connection to query",
            },
            "query": {
                "type": "string",
                "description": "SQL SELECT query to execute (use ? or :name for parameters)",
            },
            "parameters": {
                "type": ["array", "object"],
                "description": "Query parameters (list for ? placeholders, dict for :name placeholders)",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum rows to return (default: 100, max: 1000)",
                "minimum": 1,
                "maximum": 1000,
            },
        },
    },
}


def db_query(
    connection_name: str,
    query: str,
    parameters: list[Any] | dict[str, Any] | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """
    Execute a read-only SQL query.

    Phase 1: Only SELECT queries are allowed (read-only mode).
    All queries are validated for safety, automatically limited, and have timeouts applied.

    Args:
        connection_name: Name of the database connection.
        query: SQL SELECT query to execute.
        parameters: Optional parameters for parameterized queries.
        limit: Optional row limit (default: 100, max: 1000).

    Returns:
        Dictionary with query results:
        {
            "success": True/False,
            "columns": [str, ...],
            "rows": [[value, ...], ...],
            "row_count": int,
            "limited": bool,  # Was limit applied?
            "query_time_ms": float,
        }

    Examples:
        # Simple query
        >>> db_query(
        ...     connection_name="local_app",
        ...     query="SELECT * FROM users LIMIT 10"
        ... )

        # Parameterized query (positional)
        >>> db_query(
        ...     connection_name="local_app",
        ...     query="SELECT * FROM users WHERE status = ? AND age > ?",
        ...     parameters=["active", 18],
        ...     limit=50
        ... )

        # Parameterized query (named)
        >>> db_query(
        ...     connection_name="local_app",
        ...     query="SELECT * FROM users WHERE email = :email",
        ...     parameters={"email": "user@example.com"}
        ... )
    """
    try:
        manager = get_global_manager()
        config = get_global_config()

        # Get connection
        adapter = manager.get_connection(connection_name)

        # Get safety configuration
        safety_config = config.get_safety_config()

        # Validate query
        validator = QueryValidator(safety_config)
        validator.validate(query)

        # Determine effective limit
        effective_limit = safety_config.get_effective_limit(limit)

        # Add limit to query if needed
        query_with_limit = validator.add_limit_clause(query, effective_limit)

        # Execute query
        result = adapter.execute_query(
            sql=query_with_limit,
            parameters=parameters,
            limit=effective_limit,
        )

        logger.info(
            f"Query executed on {connection_name}: "
            f"{result.row_count} rows, {result.query_time_ms:.2f}ms"
        )

        return {
            "success": True,
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
            "limited": result.limited,
            "query_time_ms": result.query_time_ms,
        }

    except ConnectionError as e:
        logger.error(f"Connection error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except (QueryValidationError, PermissionError) as e:
        logger.error(f"Query validation error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except TimeoutError as e:
        logger.error(f"Query timeout: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except QueryExecutionError as e:
        logger.error(f"Query execution error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_code": e.error_code,
            "details": e.details,
        }
    except Exception as e:
        logger.error(f"Unexpected error in db_query: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Unexpected error: {e}",
        }
