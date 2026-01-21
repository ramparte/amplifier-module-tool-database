# Database Tools Reference

Complete reference for all database tools in Phase 1.

## Overview

Phase 1 provides three tools for SQLite database interaction with read-only operations:

| Tool | Purpose | Phase |
|------|---------|-------|
| `db_connect` | Establish/verify database connections | Phase 1 ✅ |
| `db_schema` | Explore database structure | Phase 1 ✅ |
| `db_query` | Execute SELECT queries | Phase 1 ✅ |

---

## db_connect

Establish or verify a database connection. Supports named connections from `settings.yaml` or inline connection parameters.

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `connection_name` | string | Conditional* | Name of connection from settings.yaml |
| `type` | string | Conditional* | Database type (currently: "sqlite") |
| `path` | string | Conditional* | Path to SQLite file or ":memory:" |
| `mode` | string | Optional | "read_only" (default) or "read_write" |

*Either `connection_name` OR (`type` + `path`) is required.

### Returns

```json
{
  "success": true,
  "connection_name": "my_db",
  "database_type": "sqlite",
  "mode": "read_only",
  "message": "Connection established successfully"
}
```

### Examples

**Named connection from settings.yaml:**
```python
result = db_connect(connection_name="local_app")
```

**Inline connection:**
```python
result = db_connect(
    type="sqlite",
    path="./data/app.db",
    mode="read_only"
)
```

**In-memory database:**
```python
result = db_connect(
    type="sqlite",
    path=":memory:",
    mode="read_only"
)
```

### Error Handling

Returns `success: false` with error details:
- Connection not found in configuration
- Database file doesn't exist
- Permission errors
- Invalid database type

---

## db_schema

Explore database structure including tables, columns, indexes, and relationships.

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `connection_name` | string | Yes | Name of the database connection |
| `table_name` | string | No | Specific table (omit for all tables) |
| `include_indexes` | boolean | No | Include index information (default: true) |
| `include_foreign_keys` | boolean | No | Include foreign keys (default: true) |

### Returns

```json
{
  "success": true,
  "database_type": "sqlite",
  "total_tables": 3,
  "tables": [
    {
      "name": "users",
      "columns": [
        {
          "name": "id",
          "type": "INTEGER",
          "nullable": false,
          "default": null,
          "primary_key": true
        },
        {
          "name": "email",
          "type": "TEXT",
          "nullable": false,
          "default": null,
          "primary_key": false
        }
      ],
      "indexes": [
        {
          "name": "idx_users_email",
          "columns": ["email"],
          "unique": true
        }
      ],
      "foreign_keys": []
    }
  ]
}
```

### Examples

**Get all tables:**
```python
schema = db_schema(connection_name="local_app")

for table in schema["tables"]:
    print(f"Table: {table['name']}")
    for col in table["columns"]:
        print(f"  - {col['name']}: {col['type']}")
```

**Get specific table:**
```python
schema = db_schema(
    connection_name="local_app",
    table_name="users"
)
```

**Schema without indexes/foreign keys:**
```python
schema = db_schema(
    connection_name="local_app",
    include_indexes=False,
    include_foreign_keys=False
)
```

### Use Cases

1. **Database exploration**: Understand structure before querying
2. **Schema documentation**: Generate schema documentation
3. **Query construction**: Know column names and types
4. **Relationship mapping**: Understand table relationships

---

## db_query

Execute read-only SQL queries (SELECT) with automatic safety features.

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `connection_name` | string | Yes | Name of the database connection |
| `query` | string | Yes | SQL SELECT query |
| `parameters` | list/dict | No | Query parameters for placeholders |
| `limit` | integer | No | Max rows (default: 100, max: 1000) |

### Returns

```json
{
  "success": true,
  "columns": ["id", "name", "email"],
  "rows": [
    [1, "Alice", "alice@example.com"],
    [2, "Bob", "bob@example.com"]
  ],
  "row_count": 2,
  "limited": false,
  "query_time_ms": 1.23
}
```

### Examples

**Simple query:**
```python
result = db_query(
    connection_name="local_app",
    query="SELECT * FROM users LIMIT 10"
)

for row in result["rows"]:
    print(row)
```

**Parameterized query (positional):**
```python
result = db_query(
    connection_name="local_app",
    query="SELECT * FROM users WHERE status = ? AND age > ?",
    parameters=["active", 18]
)
```

**Parameterized query (named):**
```python
result = db_query(
    connection_name="local_app",
    query="SELECT * FROM users WHERE email = :email",
    parameters={"email": "user@example.com"}
)
```

**With explicit limit:**
```python
result = db_query(
    connection_name="local_app",
    query="SELECT * FROM posts ORDER BY created_at DESC",
    limit=50
)
```

**Complex query with JOIN:**
```python
result = db_query(
    connection_name="local_app",
    query="""
        SELECT u.name, COUNT(p.id) as post_count
        FROM users u
        LEFT JOIN posts p ON u.id = p.user_id
        GROUP BY u.id, u.name
        ORDER BY post_count DESC
    """,
    limit=100
)
```

### Safety Features

**Automatic protections:**
- ✅ DDL blocking (DROP, ALTER, CREATE, etc.)
- ✅ Write blocking (INSERT, UPDATE, DELETE in Phase 1)
- ✅ Automatic LIMIT injection (if missing)
- ✅ Row limit enforcement (max 1000)
- ✅ Query timeout (30 seconds)
- ✅ SQL injection prevention (parameterized queries)

**Blocked operations:**
```python
# These will fail with error:
db_query(connection_name="db", query="DROP TABLE users")
db_query(connection_name="db", query="DELETE FROM users")
db_query(connection_name="db", query="UPDATE users SET status='inactive'")
```

### Performance

**Timing information:**
```python
result = db_query(connection_name="db", query="SELECT * FROM large_table")
print(f"Query took {result['query_time_ms']:.2f}ms")
```

**Limit enforcement:**
- Default limit: 100 rows
- Maximum limit: 1000 rows
- Queries without LIMIT get default applied
- `limited` field indicates if limit was auto-applied

### Error Handling

Returns `success: false` with error details:
- Connection not found
- Invalid SQL syntax
- Blocked operations (DDL, DML)
- Query timeout exceeded
- Execution errors

---

## Common Patterns

### Pattern 1: Explore then Query

```python
# 1. Connect
db_connect(connection_name="app_db")

# 2. Explore schema
schema = db_schema(connection_name="app_db")
print(f"Found {schema['total_tables']} tables")

# 3. Query based on schema
result = db_query(
    connection_name="app_db",
    query="SELECT * FROM users WHERE status = ?",
    parameters=["active"]
)
```

### Pattern 2: Safe Parameterized Queries

```python
# BAD - vulnerable to SQL injection
email = user_input
query = f"SELECT * FROM users WHERE email = '{email}'"

# GOOD - parameterized query
result = db_query(
    connection_name="app_db",
    query="SELECT * FROM users WHERE email = ?",
    parameters=[email]
)
```

### Pattern 3: Batch Analysis

```python
# Get list of tables
schema = db_schema(connection_name="app_db")

# Query each table
for table in schema["tables"]:
    result = db_query(
        connection_name="app_db",
        query=f"SELECT COUNT(*) as count FROM {table['name']}"
    )
    print(f"{table['name']}: {result['rows'][0][0]} rows")
```

### Pattern 4: Error Handling

```python
result = db_query(
    connection_name="app_db",
    query="SELECT * FROM users"
)

if result["success"]:
    print(f"Got {result['row_count']} rows")
else:
    print(f"Error: {result['error']}")
    if "error_code" in result:
        print(f"Code: {result['error_code']}")
```

---

## Limitations (Phase 1)

**Database support:**
- ✅ SQLite only
- ❌ PostgreSQL (Phase 2)
- ❌ MySQL (Phase 2)

**Operations:**
- ✅ SELECT queries (read-only)
- ❌ INSERT, UPDATE, DELETE (Phase 2)
- ❌ Transactions (Phase 2)
- ❌ Query analysis/EXPLAIN (Phase 2)

**Row limits:**
- Default: 100 rows
- Maximum: 1000 rows
- For larger datasets, use OFFSET for pagination

---

## Best Practices

1. **Always use named connections**: Define in `settings.yaml` for security and maintainability
2. **Always parameterize queries**: Never concatenate user input into SQL
3. **Check success field**: Always check `result["success"]` before using data
4. **Explore schema first**: Use `db_schema` to understand structure before querying
5. **Set appropriate limits**: Don't retrieve more data than needed
6. **Handle errors gracefully**: Provide clear feedback when queries fail
7. **Use read-only mode**: Default to read-only unless writes are necessary

---

## Next Steps

- See [CONFIGURATION.md](CONFIGURATION.md) for connection setup
- See [SAFETY.md](SAFETY.md) for security details
- See [BUNDLE_INTEGRATION.md](BUNDLE_INTEGRATION.md) for bundle usage
