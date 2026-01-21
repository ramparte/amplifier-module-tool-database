# Quick Start Guide

Get started with the database tools module in 5 minutes.

## Installation

```bash
cd /mnt/c/ANext/amplifier-module-tool-database

# Install in development mode (no virtual env needed for basic use)
# Or just set PYTHONPATH
export PYTHONPATH=/mnt/c/ANext/amplifier-module-tool-database/src:$PYTHONPATH
```

## 1. Connect to a Database

```python
from database_tools import db_connect

# File-based SQLite database
result = db_connect(
    type="sqlite",
    path="./data/myapp.db",
    mode="read_only"
)

print(f"Connected: {result['connection_name']}")
# Output: Connected: sqlite_3f2a...
```

## 2. Explore Schema

```python
from database_tools import db_schema

# Get all tables
schema = db_schema(connection_name="sqlite_3f2a...")

print(f"Database has {schema['total_tables']} tables:")
for table in schema["tables"]:
    print(f"  - {table['name']}: {len(table['columns'])} columns")

# Output:
# Database has 3 tables:
#   - users: 5 columns
#   - posts: 6 columns
#   - comments: 4 columns
```

## 3. Query Data

```python
from database_tools import db_query

# Simple query
result = db_query(
    connection_name="sqlite_3f2a...",
    query="SELECT * FROM users LIMIT 5"
)

print(f"Found {result['row_count']} users")
for row in result["rows"]:
    print(row)

# Parameterized query (safe from SQL injection)
result = db_query(
    connection_name="sqlite_3f2a...",
    query="SELECT * FROM users WHERE status = ?",
    parameters=["active"]
)
```

## Complete Example

```python
from database_tools import db_connect, db_schema, db_query

# 1. Connect
conn = db_connect(type="sqlite", path="./data/app.db")
conn_name = conn["connection_name"]

# 2. Explore
schema = db_schema(connection_name=conn_name)
print(f"Tables: {[t['name'] for t in schema['tables']]}")

# 3. Query
result = db_query(
    connection_name=conn_name,
    query="""
        SELECT name, email 
        FROM users 
        WHERE status = ? 
        ORDER BY created_at DESC
        LIMIT 10
    """,
    parameters=["active"]
)

# 4. Process results
for row in result["rows"]:
    name_idx = result["columns"].index("name")
    email_idx = result["columns"].index("email")
    print(f"{row[name_idx]}: {row[email_idx]}")
```

## Using Named Connections

Create `.amplifier/settings.yaml`:

```yaml
tools:
  database:
    connections:
      myapp:
        type: sqlite
        path: "./data/app.db"
        mode: read_only
```

Then use by name:

```python
from database_tools import db_connect, db_query

# Connect using name
db_connect(connection_name="myapp")

# Query using name
result = db_query(
    connection_name="myapp",
    query="SELECT * FROM users"
)
```

## Safety Features (Automatic)

The module automatically protects you:

✅ **Read-only by default** - No accidental data changes
✅ **SQL injection prevention** - Parameterized queries
✅ **Row limits** - Max 1000 rows per query
✅ **Timeouts** - Queries stop after 30 seconds
✅ **Blocked operations** - DROP, DELETE, UPDATE blocked in read-only mode

## Try It Now

```bash
# Run the examples
cd /mnt/c/ANext/amplifier-module-tool-database
export PYTHONPATH=$PWD/src:$PYTHONPATH

# Create a test database (requires SQLite)
sqlite3 /tmp/test.db "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT); INSERT INTO users VALUES (1, 'Alice', 'alice@example.com');"

# Test it
python3 << 'PYTHON'
from database_tools import db_connect, db_query

result = db_connect(type="sqlite", path="/tmp/test.db")
conn_name = result["connection_name"]

data = db_query(connection_name=conn_name, query="SELECT * FROM users")
print(f"Found {data['row_count']} users")
print(data["rows"])
PYTHON
```

## Next Steps

- **Documentation:** See [docs/](docs/) for complete guides
- **Examples:** See [examples/basic_usage.py](examples/basic_usage.py)
- **Configuration:** See [docs/CONFIGURATION.md](docs/CONFIGURATION.md)
- **Safety:** See [docs/SAFETY.md](docs/SAFETY.md)

## Need Help?

- Check [README.md](README.md) for overview
- See [docs/TOOLS.md](docs/TOOLS.md) for API reference
- Review [examples/](examples/) for more examples
