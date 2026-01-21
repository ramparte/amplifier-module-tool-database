"""SQL query validation and safety checks."""

import re

from database_tools.exceptions import PermissionError, QueryValidationError
from database_tools.safety.modes import SafetyConfig, SafetyMode


class QueryValidator:
    """
    Validates SQL queries for safety and compliance with configured rules.

    Checks for blocked keywords, dangerous operations, and mode-specific restrictions.
    """

    def __init__(self, safety_config: SafetyConfig):
        """
        Initialize validator with safety configuration.

        Args:
            safety_config: Safety configuration defining constraints.
        """
        self.config = safety_config

    def validate(self, sql: str) -> tuple[bool, str | None]:
        """
        Validate a SQL query against safety rules.

        Args:
            sql: SQL query to validate.

        Returns:
            Tuple of (is_valid, error_message).
            If valid, error_message is None.

        Raises:
            QueryValidationError: If query is invalid.
            PermissionError: If query violates read-only mode.
        """
        # Normalize whitespace and remove comments
        normalized_sql = self._normalize_sql(sql)

        # Check for blocked keywords
        keyword, is_ddl = self._check_blocked_keywords(normalized_sql)
        if keyword:
            if is_ddl:
                # DDL operations are always validation errors (never allowed)
                raise QueryValidationError(
                    f"Keyword '{keyword}' is blocked for safety. "
                    f"Operations like DROP, TRUNCATE, ALTER, and CREATE are never allowed.",
                    details={"keyword": keyword},
                )
            else:
                # DML operations in read-only mode are permission errors
                raise PermissionError(
                    f"Operation '{keyword}' is not allowed in read-only mode. "
                    f"Only SELECT queries are permitted.",
                    details={"keyword": keyword, "mode": self.config.mode.value},
                )

        # Check if it's a SELECT query in read-only mode
        if self.config.mode == SafetyMode.READ_ONLY:
            if not self._is_select_query(normalized_sql):
                raise PermissionError(
                    "Only SELECT queries are allowed in read-only mode. "
                    "Use read_write mode for write operations.",
                    details={"mode": self.config.mode.value},
                )

        return True, None

    def _normalize_sql(self, sql: str) -> str:
        """
        Normalize SQL by removing comments and extra whitespace.

        Args:
            sql: Raw SQL query.

        Returns:
            Normalized SQL string.
        """
        # Remove single-line comments (-- ...)
        sql = re.sub(r"--[^\n]*", "", sql)

        # Remove multi-line comments (/* ... */)
        sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)

        # Normalize whitespace
        sql = " ".join(sql.split())

        return sql.strip()

    def _check_blocked_keywords(self, sql: str) -> tuple[str | None, bool]:
        """
        Check if SQL contains any blocked keywords.

        Args:
            sql: Normalized SQL query.

        Returns:
            Tuple of (keyword, is_ddl) where keyword is the blocked keyword if found,
            and is_ddl indicates if it's a DDL operation (vs DML).
        """
        sql_upper = sql.upper()

        # Check for DDL keywords (always blocked - these are validation errors)
        ddl_keywords = ["DROP", "TRUNCATE", "ALTER", "CREATE", "GRANT", "REVOKE"]
        for keyword in ddl_keywords:
            # Use word boundaries to avoid false positives
            if re.search(rf"\b{keyword}\b", sql_upper):
                return keyword, True

        # Check for DML keywords in read-only mode (these are permission errors)
        if self.config.mode == SafetyMode.READ_ONLY:
            dml_keywords = ["INSERT", "UPDATE", "DELETE"]
            for keyword in dml_keywords:
                if re.search(rf"\b{keyword}\b", sql_upper):
                    return keyword, False

        return None, False

    def _is_select_query(self, sql: str) -> bool:
        """
        Check if query is a SELECT statement.

        Args:
            sql: Normalized SQL query.

        Returns:
            True if query starts with SELECT, False otherwise.
        """
        sql_upper = sql.upper().strip()

        # Allow WITH clauses (CTEs) that end in SELECT
        if sql_upper.startswith("WITH "):
            return "SELECT" in sql_upper

        # Standard SELECT query
        return sql_upper.startswith("SELECT ")

    def add_limit_clause(self, sql: str, limit: int) -> str:
        """
        Add or enforce LIMIT clause in SQL query.

        Args:
            sql: SQL query.
            limit: Maximum number of rows.

        Returns:
            SQL query with LIMIT clause.
        """
        sql_upper = sql.upper()

        # Check if LIMIT already exists
        limit_match = re.search(r"\bLIMIT\s+(\d+)", sql_upper)

        if limit_match:
            # LIMIT exists - enforce maximum
            existing_limit = int(limit_match.group(1))
            if existing_limit > limit:
                # Replace with enforced limit
                sql = re.sub(
                    r"\bLIMIT\s+\d+",
                    f"LIMIT {limit}",
                    sql,
                    flags=re.IGNORECASE,
                )
        else:
            # No LIMIT - add one
            # Handle queries with or without semicolon
            sql = sql.rstrip(";").strip()
            sql = f"{sql} LIMIT {limit}"

        return sql
