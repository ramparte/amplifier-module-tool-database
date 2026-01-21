---
name: database-tools
version: 1.0.0
description: Database tools for SQLite with read-only operations (Phase 1)
author: Amplifier Team
license: MIT
tags:
  - database
  - sqlite
  - data-analysis
  - sql
  - read-only

tools:
  - name: db_connect
    module: database_tools.tools.db_connect
    function: db_connect
    
  - name: db_schema
    module: database_tools.tools.db_schema
    function: db_schema
    
  - name: db_query
    module: database_tools.tools.db_query
    function: db_query

dependencies:
  python: ">=3.10"
  packages:
    - pyyaml>=6.0

configuration:
  file: settings.yaml
  path: .amplifier/settings.yaml
  schema:
    tools:
      database:
        default_mode: read_only
        max_rows: 1000
        default_limit: 100
        query_timeout: 30
        connections: {}
---

# Database Tools Module (Phase 1)

**Status:** Phase 1 Complete ✅  
**Databases:** SQLite  
**Operations:** Read-only (SELECT)

Safe, production-ready database tools for Amplifier with comprehensive safety features.

## Features

### Phase 1 (Current)

✅ **SQLite Support**
- File-based and in-memory databases
- Read-only mode enforcement
- Connection pooling and management

✅ **Read Operations**
- `db_connect` - Establish/verify connections
- `db_schema` - Explore database structure
- `db_query` - Execute SELECT queries

✅ **Safety Features**
- DDL blocking (DROP, ALTER, CREATE, etc.)
- Write blocking (INSERT, UPDATE, DELETE)
- Automatic row limits (default 100, max 1000)
- Query timeout (30 seconds)
- SQL injection prevention (parameterized queries)
- Read-only mode enforcement at database level

✅ **Configuration**
- Named connections in settings.yaml
- Environment variable substitution
- Per-connection safety settings
- Global defaults

## Quick Start

### 1. Install

```bash
cd amplifier-module-tool-database
pip install -e .
```

### 2. Configure

Create `.amplifier/settings.yaml`:

```yaml
tools:
  database:
    connections:
      my_db:
        type: sqlite
        path: "./data/app.db"
        mode: read_only
```

### 3. Use

```python
from database_tools import db_connect, db_schema, db_query

# Connect
db_connect(connection_name="my_db")

# Explore schema
schema = db_schema(connection_name="my_db")

# Query data
result = db_query(
    connection_name="my_db",
    query="SELECT * FROM users WHERE status = ?",
    parameters=["active"],
    limit=100
)
```

## Tools

### db_connect

Establish or verify a database connection.

**Usage:**
```python
# Named connection
db_connect(connection_name="my_db")

# Inline connection
db_connect(type="sqlite", path="./data.db", mode="read_only")
```

**Returns:**
```json
{
  "success": true,
  "connection_name": "my_db",
  "database_type": "sqlite",
  "mode": "read_only"
}
```

### db_schema

Explore database structure.

**Usage:**
```python
# All tables
db_schema(connection_name="my_db")

# Specific table
db_schema(connection_name="my_db", table_name="users")
```

**Returns:**
```json
{
  "success": true,
  "total_tables": 3,
  "tables": [
    {
      "name": "users",
      "columns": [...],
      "indexes": [...],
      "foreign_keys": [...]
    }
  ]
}
```

### db_query

Execute read-only SQL queries.

**Usage:**
```python
# Simple query
db_query(
    connection_name="my_db",
    query="SELECT * FROM users LIMIT 10"
)

# Parameterized query
db_query(
    connection_name="my_db",
    query="SELECT * FROM users WHERE email = ?",
    parameters=["user@example.com"]
)
```

**Returns:**
```json
{
  "success": true,
  "columns": ["id", "name", "email"],
  "rows": [[1, "Alice", "alice@example.com"]],
  "row_count": 1,
  "query_time_ms": 1.23
}
```

## Safety Model

**Multi-layer protection:**

1. **Read-Only Mode** (Database-level)
   - PRAGMA query_only = ON
   - Prevents all writes

2. **Keyword Blocking** (Query validation)
   - Blocks: DROP, TRUNCATE, ALTER, CREATE
   - Blocks: INSERT, UPDATE, DELETE (Phase 1)

3. **Row Limits** (Resource protection)
   - Default: 100 rows
   - Maximum: 1000 rows

4. **Query Timeout** (Performance protection)
   - Default: 30 seconds

5. **SQL Injection Prevention**
   - Parameterized queries only
   - No string concatenation

## Configuration

### Global Settings

```yaml
tools:
  database:
    default_mode: read_only      # Default safety mode
    max_rows: 1000               # Maximum rows per query
    default_limit: 100           # Default limit when none specified
    query_timeout: 30            # Query timeout in seconds
```

### Named Connections

```yaml
tools:
  database:
    connections:
      local_app:
        type: sqlite
        path: "./data/app.db"
        mode: read_only
      
      prod_readonly:
        type: sqlite
        path: "${PROD_DB_PATH}"
        mode: read_only
```

## Documentation

- **[TOOLS.md](docs/TOOLS.md)** - Complete tool reference
- **[CONFIGURATION.md](docs/CONFIGURATION.md)** - Configuration guide
- **[SAFETY.md](docs/SAFETY.md)** - Security features and best practices
- **[BUNDLE_INTEGRATION.md](docs/BUNDLE_INTEGRATION.md)** - Bundle integration guide

## Examples

See [examples/](examples/) directory:
- `settings.yaml` - Example configuration
- `basic_usage.py` - Usage examples

## Testing

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=database_tools --cov-report=html
```

## Phase 2 Preview (Coming Soon)

🔜 **PostgreSQL Support**
- Connection to PostgreSQL databases
- PostgreSQL-specific schema features

🔜 **MySQL Support**
- Connection to MySQL databases
- MySQL-specific schema features

🔜 **Write Operations**
- `db_execute` - INSERT, UPDATE, DELETE
- Transaction support
- WHERE clause validation

🔜 **Query Analysis**
- `db_explain` - Query plan analysis
- Performance insights

## Architecture

```
database_tools/
├── adapters/          # Database-specific adapters
│   ├── base.py       # Base adapter interface
│   └── sqlite.py     # SQLite implementation
├── safety/           # Safety validation
│   ├── validator.py  # Query validator
│   ├── limits.py     # Row limit enforcer
│   └── modes.py      # Safety mode configuration
├── tools/            # Amplifier tools
│   ├── db_connect.py
│   ├── db_schema.py
│   └── db_query.py
├── config.py         # Configuration management
├── connection_manager.py  # Connection pooling
└── exceptions.py     # Exception hierarchy
```

## License

MIT License - See [LICENSE](LICENSE) file

## Support

- **Documentation:** [docs/](docs/)
- **Examples:** [examples/](examples/)
- **Issues:** Report bugs and feature requests
- **Phase 2:** Track progress for PostgreSQL, MySQL, and write operations
