# Database Safety and Security

Comprehensive guide to safety features, security model, and best practices.

## Overview

The database tools module implements multiple layers of safety to prevent:
- Accidental data destruction
- SQL injection attacks
- Resource exhaustion
- Unauthorized operations

## Safety Layers

```
User Query
    ↓
[1. Query Validator] ← Block dangerous keywords
    ↓
[2. Limit Enforcer] ← Apply row limits
    ↓
[3. Parameter Binder] ← Prevent SQL injection
    ↓
[4. Timeout Handler] ← Prevent runaway queries
    ↓
[5. Read-only Mode] ← Database-level protection
    ↓
Execute Query
```

---

## 1. Read-Only Mode (Default)

**What it does:**
- Enforces read-only access at the SQLite database level
- Uses `PRAGMA query_only = ON` for SQLite
- Prevents all write operations

**Blocked operations:**
- INSERT, UPDATE, DELETE
- DROP, TRUNCATE, ALTER
- CREATE, GRANT, REVOKE

**Configuration:**
```yaml
connections:
  safe_db:
    type: sqlite
    path: "./data.db"
    mode: read_only  # Default
```

**Example:**
```python
# This will fail
db_query(
    connection_name="safe_db",
    query="DELETE FROM users WHERE id = 1"
)
# Error: "DELETE is not allowed in read-only mode"
```

---

## 2. Keyword Blocking

**What it does:**
- Scans SQL queries for dangerous keywords
- Blocks operations that could harm data or structure

**Always blocked (all modes):**
- `DROP` - Deleting tables
- `TRUNCATE` - Clearing tables
- `ALTER` - Modifying structure
- `CREATE` - Creating objects
- `GRANT` - Granting permissions
- `REVOKE` - Revoking permissions

**Blocked in read-only mode (Phase 1):**
- `INSERT` - Adding data
- `UPDATE` - Modifying data
- `DELETE` - Removing data

**How it works:**
```python
# Blocked - contains DROP
db_query(query="DROP TABLE users")

# Blocked - contains DELETE in read-only
db_query(query="DELETE FROM users")

# Allowed - SELECT only
db_query(query="SELECT * FROM users")
```

**Case-insensitive:**
```python
# All variations blocked
db_query(query="DROP TABLE users")
db_query(query="drop table users")
db_query(query="DrOp TaBlE users")
```

---

## 3. Row Limits

**What it does:**
- Prevents queries from returning excessive data
- Automatically adds LIMIT clauses
- Enforces maximum row counts

**Default limits:**
- Default limit: 100 rows
- Maximum limit: 1000 rows

**Configuration:**
```yaml
tools:
  database:
    default_limit: 100  # Applied when no limit specified
    max_rows: 1000      # Maximum allowed
```

**Behavior:**

| Query | Applied Limit | Result |
|-------|---------------|--------|
| `SELECT * FROM users` | 100 (default) | Returns max 100 rows |
| `SELECT * FROM users LIMIT 50` | 50 | Returns max 50 rows |
| `SELECT * FROM users LIMIT 5000` | 1000 (max) | Enforced to 1000 rows |

**Example:**
```python
# No limit specified - gets default 100
result = db_query(
    connection_name="db",
    query="SELECT * FROM users"
)
# Returns max 100 rows

# Explicit limit
result = db_query(
    connection_name="db",
    query="SELECT * FROM users",
    limit=50
)
# Returns max 50 rows

# Check if limited
if result["limited"]:
    print("More rows available, query was limited")
```

---

## 4. Query Timeout

**What it does:**
- Prevents long-running queries from blocking system
- Automatically terminates queries exceeding timeout
- Provides clear timeout error messages

**Default:** 30 seconds

**Configuration:**
```yaml
tools:
  database:
    query_timeout: 30  # seconds
```

**How it works:**
- SQLite: Uses `set_progress_handler()` to check periodically
- Interrupts query if timeout exceeded
- Returns clear error message

**Example:**
```python
# This query times out after 30 seconds
result = db_query(
    connection_name="db",
    query="SELECT * FROM huge_table WHERE complex_calculation(...)"
)

if not result["success"]:
    # TimeoutError: Query exceeded timeout of 30 seconds
    print(result["error"])
```

---

## 5. SQL Injection Prevention

**What it does:**
- Requires parameterized queries
- Separates SQL code from data
- Prevents malicious SQL injection

**How it works:**

**❌ VULNERABLE - Never do this:**
```python
email = user_input  # Could be: "'; DROP TABLE users; --"
query = f"SELECT * FROM users WHERE email = '{email}'"
db_query(connection_name="db", query=query)
```

**✅ SAFE - Always do this:**
```python
email = user_input
result = db_query(
    connection_name="db",
    query="SELECT * FROM users WHERE email = ?",
    parameters=[email]
)
```

**Parameter styles:**

**Positional (?):**
```python
db_query(
    query="SELECT * FROM users WHERE status = ? AND age > ?",
    parameters=["active", 18]
)
```

**Named (:name):**
```python
db_query(
    query="SELECT * FROM users WHERE email = :email",
    parameters={"email": "user@example.com"}
)
```

---

## 6. Connection String Sanitization

**What it does:**
- Removes sensitive information from logs
- Protects credentials in error messages
- Sanitizes connection details in output

**Example:**
```python
# Connection details are sanitized in logs
db_connect(
    type="sqlite",
    path="/sensitive/path/data.db"
)
# Log: "Connected to SQLite database (path sanitized)"
```

---

## Safety Modes

### Mode: read_only (Phase 1 Default)

**Guarantees:**
- ✅ No data modification possible
- ✅ No schema changes possible
- ✅ Database-level protection (PRAGMA)
- ✅ All safety features active

**Allowed:**
- SELECT queries
- Schema introspection
- Connection management

**Use cases:**
- Production database access
- Data analysis and reporting
- Schema exploration
- Read-only replicas

**Example:**
```yaml
connections:
  prod_readonly:
    type: sqlite
    path: "${PROD_DB}"
    mode: read_only
```

### Mode: read_write (Phase 2)

**Guarantees:**
- ✅ DDL still blocked (DROP, ALTER, etc.)
- ✅ Row limits still enforced
- ✅ Timeout still enforced
- ✅ Parameterization still required
- ⚠️ INSERT, UPDATE, DELETE allowed

**Additional safety (Phase 2):**
- WHERE clause required for UPDATE/DELETE
- Confirmation for mass updates
- Transaction support

**Use cases:**
- Application databases
- ETL pipelines
- Data maintenance
- Testing environments

---

## Security Best Practices

### 1. Default to Read-Only

```yaml
# Good - explicit read-only
tools:
  database:
    default_mode: read_only
```

### 2. Use Named Connections

```yaml
# Good - centralized configuration
connections:
  app_db:
    type: sqlite
    path: "./data.db"
    mode: read_only

# Usage
db_connect(connection_name="app_db")
```

```python
# Avoid - inline credentials
db_connect(type="sqlite", path="/sensitive/path.db")
```

### 3. Always Parameterize Queries

```python
# Good
db_query(
    query="SELECT * FROM users WHERE email = ?",
    parameters=[email]
)

# Bad
db_query(query=f"SELECT * FROM users WHERE email = '{email}'")
```

### 4. Set Appropriate Limits

```yaml
# For general use
max_rows: 1000

# For data export (if needed)
max_rows: 10000
```

### 5. Use Environment Variables

```yaml
connections:
  prod_db:
    type: sqlite
    path: "${PROD_DB_PATH}"  # Not hardcoded
```

### 6. Monitor Query Performance

```python
result = db_query(connection_name="db", query="...")

if result["query_time_ms"] > 5000:  # > 5 seconds
    print(f"Slow query: {result['query_time_ms']}ms")
```

### 7. Handle Errors Gracefully

```python
result = db_query(connection_name="db", query="...")

if not result["success"]:
    # Log error, don't expose to end users
    logger.error(f"Query failed: {result['error_code']}")
    # Show generic message to user
    return "An error occurred. Please try again."
```

---

## What's NOT Protected (Known Limitations)

### Phase 1 Limitations

1. **No transaction support** - Each query is independent
2. **No audit logging** - Operations not logged by default
3. **No rate limiting** - No built-in query rate limits
4. **No connection pooling optimization** - Basic pooling only
5. **SQLite only** - PostgreSQL/MySQL in Phase 2

### User Responsibilities

1. **File permissions** - Ensure database files have correct permissions
2. **Backup strategy** - Module doesn't handle backups
3. **Network security** - Secure database connections (Phase 2)
4. **Access control** - Manage who can use the tools
5. **Data validation** - Validate data returned from queries

---

## Threat Model

### What We Protect Against

| Threat | Protection |
|--------|------------|
| SQL injection | ✅ Parameterized queries |
| Accidental data deletion | ✅ Read-only mode, keyword blocking |
| Schema destruction | ✅ DDL blocking |
| Resource exhaustion | ✅ Row limits, timeouts |
| Credential leakage | ✅ Connection string sanitization |

### What You Must Protect Against

| Threat | Your Responsibility |
|--------|---------------------|
| Unauthorized tool access | Access control, authentication |
| Database file access | File system permissions |
| Network interception | TLS/encryption (Phase 2) |
| Application logic bugs | Input validation, business logic |
| Data privacy | Data classification, access policies |

---

## Compliance Considerations

**GDPR / Data Privacy:**
- Read-only mode prevents accidental data modification
- Consider logging which user accessed what data
- Implement data access policies separately

**SOC 2 / Security:**
- All queries validated before execution
- Dangerous operations blocked by default
- Connection details sanitized in logs

**Note:** This module provides technical safeguards but doesn't replace organizational security policies.

---

## Incident Response

**If a safety feature blocks legitimate use:**

1. **Review the query** - Is it actually safe?
2. **Check mode** - Are you in read-only when you need read-write?
3. **Adjust limits** - Do you need higher row limits?
4. **Use Phase 2** - Do you need write operations?

**If you find a safety bypass:**

1. Document the bypass
2. Report to maintainers
3. Update documentation
4. Patch if needed

---

## Additional Resources

- [TOOLS.md](TOOLS.md) - Tool usage and examples
- [CONFIGURATION.md](CONFIGURATION.md) - Configuration options
- [BUNDLE_INTEGRATION.md](BUNDLE_INTEGRATION.md) - Bundle integration
