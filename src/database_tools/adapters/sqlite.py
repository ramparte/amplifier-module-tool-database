"""SQLite database adapter implementation."""

import logging
import sqlite3
import time
from pathlib import Path
from typing import Any

from database_tools.adapters.base import DatabaseAdapter
from database_tools.exceptions import (
    ConnectionError,
    QueryExecutionError,
    SchemaError,
    TimeoutError,
)
from database_tools.models import (
    ColumnInfo,
    ForeignKeyInfo,
    IndexInfo,
    QueryResult,
    SchemaInfo,
    TableInfo,
)
from database_tools.safety.limits import LimitEnforcer
from database_tools.safety.timeout import TimeoutHandler

logger = logging.getLogger(__name__)


class SQLiteAdapter(DatabaseAdapter):
    """
    SQLite database adapter.

    Supports:
    - File-based databases
    - In-memory databases (:memory:)
    - Read-only mode enforcement via PRAGMA
    - Schema introspection
    - Parameterized query execution
    """

    def __init__(self, connection_config: dict[str, Any]):
        """
        Initialize SQLite adapter.

        Args:
            connection_config: Configuration with 'path' and optional 'mode'.
        """
        super().__init__(connection_config)
        self.path = connection_config.get("path", ":memory:")
        self.mode = connection_config.get("mode", "read_only")
        self.timeout = connection_config.get("timeout", 30)
        self.timeout_handler: TimeoutHandler | None = None

    def connect(self) -> None:
        """
        Establish connection to SQLite database.

        Raises:
            ConnectionError: If connection fails.
        """
        try:
            # Validate file path (if not :memory:)
            if self.path != ":memory:":
                db_path = Path(self.path)
                if not db_path.exists():
                    raise ConnectionError(
                        f"Database file not found: {self.path}",
                        details={"path": self.path},
                    )

            # Create connection
            self.connection = sqlite3.connect(
                self.path,
                timeout=self.timeout,
                check_same_thread=False,  # Allow multi-threaded access
            )

            # Enable row factory for dict-like access
            self.connection.row_factory = sqlite3.Row

            # Configure read-only mode
            if self.mode == "read_only":
                # PRAGMA query_only=ON enforces read-only at SQLite level
                self.connection.execute("PRAGMA query_only = ON")

            # Enable foreign keys
            self.connection.execute("PRAGMA foreign_keys = ON")

            # Set up timeout handler
            self.timeout_handler = TimeoutHandler(self.timeout)

            self._is_connected = True
            logger.info(f"Connected to SQLite database: {self.path} (mode: {self.mode})")

        except sqlite3.Error as e:
            raise ConnectionError(
                f"Failed to connect to SQLite database: {e}",
                details={"path": self.path, "error": str(e)},
            )

    def close(self) -> None:
        """Close the SQLite connection."""
        if self.connection:
            try:
                self.connection.close()
                self._is_connected = False
                logger.info(f"Closed SQLite connection: {self.path}")
            except sqlite3.Error as e:
                logger.error(f"Error closing SQLite connection: {e}")

    def validate_connection(self) -> bool:
        """
        Validate that the connection is still alive.

        Returns:
            True if connection is valid, False otherwise.
        """
        if not self.connection:
            return False

        try:
            # Try a simple query
            self.connection.execute("SELECT 1")
            return True
        except sqlite3.Error:
            return False

    def get_schema(
        self,
        table_name: str | None = None,
        include_indexes: bool = True,
        include_foreign_keys: bool = True,
    ) -> SchemaInfo:
        """
        Retrieve schema information from SQLite database.

        Args:
            table_name: Optional table name filter.
            include_indexes: Whether to include index information.
            include_foreign_keys: Whether to include foreign key information.

        Returns:
            SchemaInfo object with database schema.

        Raises:
            SchemaError: If schema introspection fails.
        """
        try:
            cursor = self.connection.cursor()
            tables = []

            # Get list of tables
            if table_name:
                # Specific table
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table_name,),
                )
            else:
                # All tables
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )

            table_names = [row[0] for row in cursor.fetchall()]

            # Get detailed info for each table
            for tbl_name in table_names:
                table_info = self._get_table_info(
                    cursor,
                    tbl_name,
                    include_indexes,
                    include_foreign_keys,
                )
                tables.append(table_info)

            return SchemaInfo(
                tables=tables,
                database_type="sqlite",
                total_tables=len(tables),
            )

        except sqlite3.Error as e:
            raise SchemaError(
                f"Failed to retrieve schema information: {e}",
                details={"error": str(e)},
            )

    def _get_table_info(
        self,
        cursor: sqlite3.Cursor,
        table_name: str,
        include_indexes: bool,
        include_foreign_keys: bool,
    ) -> TableInfo:
        """
        Get detailed information about a table.

        Args:
            cursor: Database cursor.
            table_name: Name of the table.
            include_indexes: Whether to include indexes.
            include_foreign_keys: Whether to include foreign keys.

        Returns:
            TableInfo object.
        """
        # Get columns
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = []
        for row in cursor.fetchall():
            columns.append(
                ColumnInfo(
                    name=row[1],
                    type=row[2],
                    nullable=row[3] == 0,
                    default=row[4],
                    primary_key=row[5] == 1,
                )
            )

        # Get indexes
        indexes = []
        if include_indexes:
            cursor.execute(f"PRAGMA index_list({table_name})")
            for idx_row in cursor.fetchall():
                idx_name = idx_row[1]
                is_unique = idx_row[2] == 1

                # Get index columns
                cursor.execute(f"PRAGMA index_info({idx_name})")
                idx_columns = [col[2] for col in cursor.fetchall()]

                indexes.append(
                    IndexInfo(
                        name=idx_name,
                        columns=idx_columns,
                        unique=is_unique,
                    )
                )

        # Get foreign keys
        foreign_keys = []
        if include_foreign_keys:
            cursor.execute(f"PRAGMA foreign_key_list({table_name})")
            for fk_row in cursor.fetchall():
                foreign_keys.append(
                    ForeignKeyInfo(
                        column=fk_row[3],
                        referenced_table=fk_row[2],
                        referenced_column=fk_row[4],
                        on_delete=fk_row[6],
                        on_update=fk_row[5],
                    )
                )

        return TableInfo(
            name=table_name,
            columns=columns,
            indexes=indexes,
            foreign_keys=foreign_keys,
        )

    def execute_query(
        self,
        sql: str,
        parameters: list[Any] | dict[str, Any] | None = None,
        limit: int | None = None,
    ) -> QueryResult:
        """
        Execute a SQL query with safety features.

        Args:
            sql: SQL query (parameterized).
            parameters: Query parameters.
            limit: Row limit to enforce.

        Returns:
            QueryResult with columns and rows.

        Raises:
            QueryExecutionError: If query fails.
            TimeoutError: If query exceeds timeout.
        """
        try:
            # Enforce row limit
            limited = False
            if limit is not None:
                sql = LimitEnforcer.enforce_max_limit(sql, limit)
                limited = not LimitEnforcer.has_limit(sql)

            # Set up timeout using progress handler
            if self.timeout_handler:
                self.timeout_handler.start()
                self.connection.set_progress_handler(
                    self.timeout_handler.progress_handler,
                    10000,  # Check every 10000 VM instructions
                )

            # Execute query with timing
            start_time = time.time()

            cursor = self.connection.cursor()
            if parameters:
                cursor.execute(sql, parameters)
            else:
                cursor.execute(sql)

            # Fetch results
            rows = cursor.fetchall()

            # Get column names
            columns = [desc[0] for desc in cursor.description] if cursor.description else []

            # Convert Row objects to lists
            rows_list = [list(row) for row in rows]

            query_time_ms = (time.time() - start_time) * 1000

            # Reset timeout handler
            if self.timeout_handler:
                self.connection.set_progress_handler(None, 0)
                self.timeout_handler.reset()

            return QueryResult(
                columns=columns,
                rows=rows_list,
                row_count=len(rows_list),
                limited=limited,
                query_time_ms=query_time_ms,
            )

        except sqlite3.OperationalError as e:
            if "interrupted" in str(e).lower():
                raise TimeoutError(
                    f"Query exceeded timeout of {self.timeout} seconds",
                    details={"timeout": self.timeout, "sql": sql},
                )
            raise QueryExecutionError(
                f"Query execution failed: {e}",
                details={"error": str(e), "sql": sql},
            )
        except sqlite3.Error as e:
            raise QueryExecutionError(
                f"Query execution failed: {e}",
                details={"error": str(e), "sql": sql},
            )
        finally:
            # Ensure progress handler is cleared
            if self.connection:
                self.connection.set_progress_handler(None, 0)
