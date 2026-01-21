"""Safety modes and configuration."""

from dataclasses import dataclass, field
from enum import Enum


class SafetyMode(Enum):
    """Safety mode for database operations."""

    READ_ONLY = "read_only"
    READ_WRITE = "read_write"


@dataclass
class SafetyConfig:
    """
    Configuration for safety features.

    Defines the safety constraints applied to database operations.
    """

    mode: SafetyMode = SafetyMode.READ_ONLY
    max_rows: int = 1000
    default_limit: int = 100
    query_timeout: int = 30  # seconds
    blocked_keywords: list[str] = field(
        default_factory=lambda: [
            # DDL - always blocked
            "DROP",
            "TRUNCATE",
            "ALTER",
            "CREATE",
            "GRANT",
            "REVOKE",
            # DML - blocked in read-only mode
            "INSERT",
            "UPDATE",
            "DELETE",
        ]
    )

    def is_keyword_blocked(self, keyword: str) -> bool:
        """
        Check if a keyword is blocked in the current mode.

        Args:
            keyword: SQL keyword to check (case-insensitive).

        Returns:
            True if keyword is blocked, False otherwise.
        """
        keyword_upper = keyword.upper()

        # DDL keywords always blocked
        ddl_keywords = {"DROP", "TRUNCATE", "ALTER", "CREATE", "GRANT", "REVOKE"}
        if keyword_upper in ddl_keywords:
            return True

        # DML keywords blocked in read-only mode
        if self.mode == SafetyMode.READ_ONLY:
            dml_keywords = {"INSERT", "UPDATE", "DELETE"}
            if keyword_upper in dml_keywords:
                return True

        return False

    def get_effective_limit(self, requested_limit: int | None = None) -> int:
        """
        Get the effective row limit for a query.

        Args:
            requested_limit: User-requested limit (if any).

        Returns:
            Effective limit to apply (respects max_rows constraint).
        """
        if requested_limit is None:
            return self.default_limit

        # Ensure limit doesn't exceed maximum
        return min(requested_limit, self.max_rows)


# Default safety configuration
DEFAULT_SAFETY_CONFIG = SafetyConfig(
    mode=SafetyMode.READ_ONLY,
    max_rows=1000,
    default_limit=100,
    query_timeout=30,
)
