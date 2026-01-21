"""Row limit enforcement utilities."""

import re


class LimitEnforcer:
    """
    Enforces row limits on SQL queries.

    Automatically adds or adjusts LIMIT clauses to prevent excessive data retrieval.
    """

    @staticmethod
    def extract_limit(sql: str) -> int | None:
        """
        Extract existing LIMIT value from SQL query.

        Args:
            sql: SQL query string.

        Returns:
            LIMIT value if present, None otherwise.
        """
        match = re.search(r"\bLIMIT\s+(\d+)", sql, flags=re.IGNORECASE)
        return int(match.group(1)) if match else None

    @staticmethod
    def has_limit(sql: str) -> bool:
        """
        Check if SQL query has a LIMIT clause.

        Args:
            sql: SQL query string.

        Returns:
            True if LIMIT clause exists, False otherwise.
        """
        return bool(re.search(r"\bLIMIT\s+\d+", sql, flags=re.IGNORECASE))

    @staticmethod
    def inject_limit(sql: str, limit: int) -> str:
        """
        Add LIMIT clause to SQL query if not present.

        Args:
            sql: SQL query string.
            limit: Maximum number of rows.

        Returns:
            SQL query with LIMIT clause.
        """
        if LimitEnforcer.has_limit(sql):
            return sql

        # Remove trailing semicolon if present
        sql = sql.rstrip(";").strip()

        # Add LIMIT clause
        return f"{sql} LIMIT {limit}"

    @staticmethod
    def enforce_max_limit(sql: str, max_limit: int) -> str:
        """
        Ensure LIMIT clause doesn't exceed maximum.

        Args:
            sql: SQL query string.
            max_limit: Maximum allowed limit.

        Returns:
            SQL query with enforced maximum limit.
        """
        existing_limit = LimitEnforcer.extract_limit(sql)

        if existing_limit is None:
            # No limit - add maximum
            return LimitEnforcer.inject_limit(sql, max_limit)

        if existing_limit > max_limit:
            # Existing limit too high - replace with maximum
            sql = re.sub(
                r"\bLIMIT\s+\d+",
                f"LIMIT {max_limit}",
                sql,
                flags=re.IGNORECASE,
            )

        return sql
