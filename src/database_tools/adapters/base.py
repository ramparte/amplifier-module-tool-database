"""Abstract base class for database adapters."""

from abc import ABC, abstractmethod
from typing import Any

from database_tools.models import QueryResult, SchemaInfo


class DatabaseAdapter(ABC):
    """
    Abstract base class for database adapters.

    All database-specific implementations (SQLite, PostgreSQL, MySQL)
    must implement this interface to ensure consistent behavior across
    different database types.
    """

    def __init__(self, connection_config: dict[str, Any]):
        """
        Initialize the adapter with connection configuration.

        Args:
            connection_config: Dictionary containing connection parameters
                             specific to the database type.
        """
        self.connection_config = connection_config
        self.connection: Any = None
        self._is_connected = False

    @abstractmethod
    def connect(self) -> None:
        """
        Establish connection to the database.

        Raises:
            ConnectionError: If connection fails.
        """
        pass

    @abstractmethod
    def close(self) -> None:
        """
        Close the database connection and clean up resources.
        """
        pass

    @abstractmethod
    def validate_connection(self) -> bool:
        """
        Check if the connection is still valid and alive.

        Returns:
            True if connection is valid, False otherwise.
        """
        pass

    @abstractmethod
    def get_schema(
        self,
        table_name: str | None = None,
        include_indexes: bool = True,
        include_foreign_keys: bool = True,
    ) -> SchemaInfo:
        """
        Retrieve schema information for the database.

        Args:
            table_name: Optional table name to filter results.
                       If None, returns schema for all tables.
            include_indexes: Whether to include index information.
            include_foreign_keys: Whether to include foreign key information.

        Returns:
            SchemaInfo object containing table and column information.

        Raises:
            SchemaError: If schema introspection fails.
        """
        pass

    @abstractmethod
    def execute_query(
        self,
        sql: str,
        parameters: list[Any] | dict[str, Any] | None = None,
        limit: int | None = None,
    ) -> QueryResult:
        """
        Execute a SQL query and return results.

        Args:
            sql: SQL query string (must be parameterized).
            parameters: Query parameters (list for positional, dict for named).
            limit: Maximum number of rows to return.

        Returns:
            QueryResult object containing columns and rows.

        Raises:
            QueryExecutionError: If query execution fails.
            TimeoutError: If query exceeds timeout limit.
        """
        pass

    @property
    def is_connected(self) -> bool:
        """Check if adapter is currently connected."""
        return self._is_connected

    @property
    def database_type(self) -> str:
        """Return the database type identifier."""
        return self.__class__.__name__.replace("Adapter", "").lower()

    def __enter__(self):
        """Context manager entry."""
        if not self.is_connected:
            self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False
