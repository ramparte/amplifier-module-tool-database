"""Custom exception hierarchy for database tools."""

from typing import Any


class DatabaseToolError(Exception):
    """Base exception for all database tool errors."""

    def __init__(self, message: str, error_code: str | None = None, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or "UNKNOWN_ERROR"
        self.details = details or {}


class ConnectionError(DatabaseToolError):
    """Raised when database connection fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "CONNECTION_ERROR", details)


class ConfigurationError(DatabaseToolError):
    """Raised when configuration is invalid or missing."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "CONFIGURATION_ERROR", details)


class QueryValidationError(DatabaseToolError):
    """Raised when query fails safety validation."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "QUERY_VALIDATION_ERROR", details)


class QueryExecutionError(DatabaseToolError):
    """Raised when query execution fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "QUERY_EXECUTION_ERROR", details)


class TimeoutError(DatabaseToolError):
    """Raised when query exceeds timeout limit."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "TIMEOUT_ERROR", details)


class PermissionError(DatabaseToolError):
    """Raised when operation violates read-only mode or other permissions."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "PERMISSION_ERROR", details)


class SchemaError(DatabaseToolError):
    """Raised when schema introspection fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "SCHEMA_ERROR", details)
