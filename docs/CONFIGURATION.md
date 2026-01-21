# Database Configuration Guide

Complete guide for configuring database connections in `settings.yaml`.

## Configuration Structure

Database configuration lives under `tools.database` in your `settings.yaml`:

```yaml
tools:
  database:
    # Global safety settings
    default_mode: read_only
    max_rows: 1000
    default_limit: 100
    query_timeout: 30
    
    # Named connections
    connections:
      connection_name:
        type: sqlite  # Database type
        # ... connection-specific settings
```

---

## Global Settings

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `default_mode` | string | `read_only` | Default safety mode for connections |
| `max_rows` | integer | 1000 | Maximum rows per query result |
| `default_limit` | integer | 100 | Default limit when none specified |
| `query_timeout` | integer | 30 | Query timeout in seconds |

### Example

```yaml
tools:
  database:
    default_mode: read_only
    max_rows: 1000
    default_limit: 100
    query_timeout: 30
```

---

## SQLite Connections

### File-based Database

```yaml
tools:
  database:
    connections:
      local_app:
        type: sqlite
        path: "./data/app.db"
        mode: read_only
```

### In-memory Database

```yaml
tools:
  database:
    connections:
      temp_db:
        type: sqlite
        path: ":memory:"
        mode: read_only
```

### Absolute Path

```yaml
tools:
  database:
    connections:
      system_db:
        type: sqlite
        path: "/var/data/system.db"
        mode: read_only
```

---

## Environment Variables

Use `${VAR}` syntax for environment variable substitution.

### Basic Substitution

```yaml
tools:
  database:
    connections:
      user_db:
        type: sqlite
        path: "${HOME}/data/user.db"
        mode: read_only
```

### With Default Values

```yaml
tools:
  database:
    connections:
      app_db:
        type: sqlite
        path: "${DB_PATH:-./data/default.db}"
        mode: read_only
```

**Syntax:**
- `${VAR}` - Use environment variable or empty string
- `${VAR:-default}` - Use environment variable or default value

---

## Connection Modes

### read_only (Phase 1)

Default mode. Only SELECT queries allowed.

```yaml
connections:
  readonly_db:
    type: sqlite
    path: "./data/app.db"
    mode: read_only  # Enforced with PRAGMA query_only=ON
```

**Blocked operations:**
- DDL: DROP, TRUNCATE, ALTER, CREATE, GRANT, REVOKE
- DML: INSERT, UPDATE, DELETE

### read_write (Phase 2)

Allows write operations.

```yaml
connections:
  writable_db:
    type: sqlite
    path: "./data/app.db"
    mode: read_write
```

**Note:** Phase 1 only supports read-only mode. Write operations will be available in Phase 2.

---

## Complete Configuration Examples

### Development Environment

```yaml
tools:
  database:
    default_mode: read_only
    max_rows: 1000
    default_limit: 100
    query_timeout: 30
    
    connections:
      # Local development database
      dev_db:
        type: sqlite
        path: "./data/dev.db"
        mode: read_only
      
      # Test database
      test_db:
        type: sqlite
        path: ":memory:"
        mode: read_only
      
      # Shared team database
      shared_db:
        type: sqlite
        path: "/mnt/shared/team.db"
        mode: read_only
```

### Production Environment

```yaml
tools:
  database:
    default_mode: read_only
    max_rows: 1000
    default_limit: 100
    query_timeout: 30
    
    connections:
      # Production read replica
      prod_readonly:
        type: sqlite
        path: "${PROD_DB_PATH}"
        mode: read_only
      
      # Analytics database
      analytics:
        type: sqlite
        path: "${ANALYTICS_DB_PATH}"
        mode: read_only
```

### Research/Analysis Environment

```yaml
tools:
  database:
    default_mode: read_only
    max_rows: 5000  # Higher limit for data analysis
    default_limit: 500
    query_timeout: 60  # Longer timeout for complex queries
    
    connections:
      warehouse:
        type: sqlite
        path: "${DATA_WAREHOUSE_PATH}"
        mode: read_only
      
      experiments:
        type: sqlite
        path: "./experiments/results.db"
        mode: read_only
```

---

## Configuration Locations

The system searches for `settings.yaml` in these locations (in order):

1. Current directory: `./settings.yaml`
2. Workspace: `./.amplifier/settings.yaml`
3. User home: `~/.amplifier/settings.yaml`

**Recommended:** Place configuration in workspace `.amplifier/settings.yaml` for project-specific settings.

---

## Connection Naming Best Practices

**Good names:**
- `local_app` - Descriptive purpose
- `prod_readonly` - Indicates environment and mode
- `analytics_warehouse` - Clear function

**Avoid:**
- `db1`, `db2` - Not descriptive
- `temp`, `test` - Too generic

---

## Security Best Practices

### 1. Use Environment Variables for Sensitive Paths

```yaml
# Good
connections:
  secure_db:
    type: sqlite
    path: "${SECURE_DB_PATH}"

# Avoid
connections:
  secure_db:
    type: sqlite
    path: "/path/to/sensitive/data.db"
```

### 2. Default to read_only Mode

```yaml
# Good - explicit read-only
connections:
  app_db:
    type: sqlite
    path: "./app.db"
    mode: read_only

# Acceptable - defaults to read_only
connections:
  app_db:
    type: sqlite
    path: "./app.db"
```

### 3. Use Appropriate Limits

```yaml
# For general use
max_rows: 1000
default_limit: 100

# For large data analysis
max_rows: 10000
default_limit: 1000
```

### 4. Set Reasonable Timeouts

```yaml
# For interactive queries
query_timeout: 30

# For batch processing
query_timeout: 120
```

---

## Validation and Troubleshooting

### Check Configuration

```python
from database_tools.config import ConfigLoader

config = ConfigLoader("settings.yaml")

# List all connections
print(config.list_connections())

# Check if connection exists
if config.has_connection("my_db"):
    conn = config.get_connection("my_db")
    print(conn)
```

### Common Issues

**Connection not found:**
```
ConfigurationError: Connection 'my_db' not found
```
- Check spelling of connection name
- Verify `settings.yaml` is in correct location
- Use `list_connections()` to see available connections

**Database file not found:**
```
ConnectionError: Database file not found: ./data/app.db
```
- Verify file path is correct
- Check file permissions
- Ensure path is relative to correct directory

**Environment variable not set:**
```
# Connection gets empty string or default
path: ""  # or default value
```
- Set environment variable before running
- Use default values: `${VAR:-./default.db}`

---

## Phase 2 Preview (Coming Soon)

Phase 2 will add support for:

### PostgreSQL

```yaml
connections:
  postgres_db:
    type: postgresql
    host: localhost
    port: 5432
    database: myapp
    user: ${POSTGRES_USER}
    password: ${POSTGRES_PASSWORD}
    mode: read_only
```

### MySQL

```yaml
connections:
  mysql_db:
    type: mysql
    host: localhost
    port: 3306
    database: myapp
    user: ${MYSQL_USER}
    password: ${MYSQL_PASSWORD}
    mode: read_only
```

---

## Additional Resources

- [TOOLS.md](TOOLS.md) - Tool reference and usage
- [SAFETY.md](SAFETY.md) - Security features and best practices
- [BUNDLE_INTEGRATION.md](BUNDLE_INTEGRATION.md) - Using in Amplifier bundles
