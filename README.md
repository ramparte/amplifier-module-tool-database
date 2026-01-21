# amplifier-module-tool-database

Database interaction tools for Amplifier AI system - providing safe, controlled access to SQL databases.

## Phase 1: SQLite + Read Operations (Current)

This is Phase 1 implementation with:
- ✅ SQLite adapter (file and `:memory:` databases)
- ✅ Read-only operations (SELECT queries)
- ✅ Three core tools: `db_connect`, `db_schema`, `db_query`
- ✅ Comprehensive safety features
- ❌ PostgreSQL/MySQL (deferred to Phase 2)
- ❌ Write operations (deferred to Phase 2)

## Features

### Tools

| Tool | Purpose | Status |
|------|---------|--------|
| `db_connect` | Establish/verify database connection | ✅ Phase 1 |
| `db_schema` | Explore tables, columns, indexes, relationships | ✅ Phase 1 |
| `db_query` | Execute read-only SELECT queries | ✅ Phase 1 |
| `db_execute` | Write operations (INSERT/UPDATE/DELETE) | 🚧 Phase 2 |
| `db_explain` | Query execution plan analysis | 🚧 Phase 2 |

### Safety Features

| Feature | Default | Description |
|---------|---------|-------------|
| **Read-only mode** | ✅ ON | Enforced via `PRAGMA query_only=ON` |
| **DDL blocking** | ✅ ON | Blocks DROP, TRUNCATE, ALTER, CREATE, GRANT, REVOKE |
| **Write blocking** | ✅ ON | Blocks INSERT, UPDATE, DELETE in Phase 1 |
| **Row limits** | 1000 max | Prevents excessive data retrieval |
| **Query timeout** | 30 seconds | Prevents long-running queries |
| **Parameterized queries** | ✅ Required | Prevents SQL injection |
| **Connection sanitization** | ✅ ON | Sanitizes connection strings in logs |

## Quick Start

### Installation

```bash
# Clone and install
cd amplifier-module-tool-database
pip install -e .

# With development dependencies
pip install -e ".[dev]"
```

### Configuration

Create `settings.yaml` in your bundle or workspace:

```yaml
tools:
  database:
    default_mode: read_only
    max_rows: 1000
    query_timeout: 30
    connections:
      local_app:
        type: sqlite
        path: "./data/app.db"
        mode: read_only
      
      test_db:
        type: sqlite
        path: ":memory:"  # In-memory database
        mode: read_only
```

### Usage Example

```python
from database_tools import db_connect, db_schema, db_query

# Connect to database
result = db_connect(connection_name="local_app")
# {"success": true, "connection_name": "local_app", ...}

# Explore schema
schema = db_schema(connection_name="local_app")
# Returns tables, columns, indexes, foreign keys

# Query data (read-only)
data = db_query(
    connection_name="local_app",
    query="SELECT * FROM users WHERE status = ?",
    parameters=["active"],
    limit=100
)
# Returns: {"columns": [...], "rows": [...], "row_count": 42}
```

## Architecture

```
database_tools/
├── adapters/           # Database-specific implementations
│   ├── base.py        # Abstract adapter interface
│   └── sqlite.py      # SQLite adapter (Phase 1)
├── safety/            # Safety validation pipeline
│   ├── validator.py   # Query validation (keyword blocking)
│   ├── limits.py      # Row limit enforcement
│   ├── timeout.py     # Query timeout handling
│   └── modes.py       # Safety modes (read_only/read_write)
├── tools/             # Tool implementations
│   ├── db_connect.py  # Connection tool
│   ├── db_schema.py   # Schema exploration tool
│   └── db_query.py    # Query execution tool
├── config.py          # Configuration loader
├── connection_manager.py  # Connection lifecycle management
├── exceptions.py      # Custom exception hierarchy
└── models.py          # Data models (SchemaInfo, QueryResult, etc.)
```

## Documentation

- [Tool Documentation](docs/TOOLS.md) - Detailed tool reference
- [Configuration Guide](docs/CONFIGURATION.md) - Connection setup and options
- [Safety Documentation](docs/SAFETY.md) - Security model and best practices
- [Bundle Integration](docs/BUNDLE_INTEGRATION.md) - How to use in bundles
- [Phase 1 Details](PHASE1.md) - Current implementation scope

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=database_tools --cov-report=html

# Run specific test file
pytest tests/test_sqlite_adapter.py -v

# Run linting
ruff check src/

# Run type checking
pyright src/
```

## License

MIT
