"""Data models for database tools."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ColumnInfo:
    """Information about a database column."""

    name: str
    type: str
    nullable: bool = True
    default: Any | None = None
    primary_key: bool = False


@dataclass
class IndexInfo:
    """Information about a database index."""

    name: str
    columns: list[str]
    unique: bool = False
    partial: bool = False


@dataclass
class ForeignKeyInfo:
    """Information about a foreign key relationship."""

    column: str
    referenced_table: str
    referenced_column: str
    on_delete: str | None = None
    on_update: str | None = None


@dataclass
class TableInfo:
    """Information about a database table."""

    name: str
    columns: list[ColumnInfo]
    indexes: list[IndexInfo] = field(default_factory=list)
    foreign_keys: list[ForeignKeyInfo] = field(default_factory=list)


@dataclass
class SchemaInfo:
    """Complete database schema information."""

    tables: list[TableInfo]
    database_type: str
    total_tables: int = 0

    def __post_init__(self):
        if self.total_tables == 0:
            self.total_tables = len(self.tables)


@dataclass
class QueryResult:
    """Result of a query execution."""

    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    limited: bool = False
    query_time_ms: float = 0.0

    def __post_init__(self):
        if self.row_count == 0:
            self.row_count = len(self.rows)


@dataclass
class ConnectionInfo:
    """Information about a database connection."""

    name: str
    database_type: str
    mode: str
    connected: bool = True
    message: str = "Connection established"
