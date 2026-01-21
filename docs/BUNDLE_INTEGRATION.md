# Bundle Integration Guide

Guide for integrating the database tools module into Amplifier bundles.

## Overview

The database tools module provides three tools that can be integrated into any Amplifier bundle:
- `db_connect` - Database connection management
- `db_schema` - Schema exploration
- `db_query` - Query execution (read-only in Phase 1)

## Quick Start

### 1. Install Module

```bash
# Install from source
cd amplifier-module-tool-database
pip install -e .

# Or install from package
pip install amplifier-database-tools
```

### 2. Create bundle.md

```yaml
---
name: my-data-bundle
version: 1.0.0
tools:
  - database_tools.db_connect
  - database_tools.db_schema
  - database_tools.db_query
---

# My Data Bundle

This bundle provides data analysis capabilities using database tools.
```

### 3. Configure Connections

Create `.amplifier/settings.yaml`:

```yaml
tools:
  database:
    default_mode: read_only
    max_rows: 1000
    default_limit: 100
    query_timeout: 30
    
    connections:
      app_db:
        type: sqlite
        path: "./data/app.db"
        mode: read_only
```

### 4. Use in Bundle

```python
# In your bundle code
from database_tools import db_connect, db_query, db_schema

# Connect
result = db_connect(connection_name="app_db")

# Explore
schema = db_schema(connection_name="app_db")

# Query
data = db_query(
    connection_name="app_db",
    query="SELECT * FROM users WHERE status = ?",
    parameters=["active"]
)
```

---

## Bundle Patterns

### Pattern 1: Data Analysis Bundle

**Use case:** Provide data exploration and analysis capabilities.

```yaml
---
name: data-analyzer
version: 1.0.0
description: Interactive data analysis and exploration
tools:
  - database_tools.db_connect
  - database_tools.db_schema
  - database_tools.db_query
---

# Data Analyzer Bundle

Analyze and explore database contents interactively.

## Features

- Automatic schema discovery
- Safe read-only queries
- Data aggregation and filtering
- Export capabilities

## Usage

1. Connect to your database
2. Explore schema to understand structure
3. Query data with filters and aggregations
4. Analyze results
```

**Implementation:**

```python
def analyze_database(connection_name: str):
    """Analyze database and provide insights."""
    # Get schema
    schema = db_schema(connection_name=connection_name)
    
    insights = []
    
    # Analyze each table
    for table in schema["tables"]:
        table_name = table["name"]
        
        # Count rows
        result = db_query(
            connection_name=connection_name,
            query=f"SELECT COUNT(*) as count FROM {table_name}"
        )
        
        count = result["rows"][0][0] if result["success"] else 0
        
        insights.append({
            "table": table_name,
            "row_count": count,
            "column_count": len(table["columns"])
        })
    
    return insights
```

### Pattern 2: Report Generator Bundle

**Use case:** Generate reports from database data.

```yaml
---
name: report-generator
version: 1.0.0
description: Generate reports from database queries
tools:
  - database_tools.db_connect
  - database_tools.db_query
dependencies:
  - pandas
  - matplotlib
---

# Report Generator

Generate formatted reports from database queries.

## Features

- Templated queries
- Data visualization
- Export to multiple formats
- Scheduled report generation
```

**Implementation:**

```python
import pandas as pd

def generate_user_report(connection_name: str) -> pd.DataFrame:
    """Generate user activity report."""
    query = """
        SELECT 
            u.name,
            COUNT(p.id) as posts,
            COUNT(DISTINCT c.id) as comments,
            MAX(p.created_at) as last_post
        FROM users u
        LEFT JOIN posts p ON u.id = p.user_id
        LEFT JOIN comments c ON u.id = c.user_id
        WHERE u.status = 'active'
        GROUP BY u.id, u.name
        ORDER BY posts DESC
    """
    
    result = db_query(
        connection_name=connection_name,
        query=query,
        limit=1000
    )
    
    if result["success"]:
        # Convert to DataFrame
        df = pd.DataFrame(result["rows"], columns=result["columns"])
        return df
    else:
        raise Exception(f"Query failed: {result['error']}")
```

### Pattern 3: Data Migration Bundle

**Use case:** Migrate data between databases (Phase 2).

```yaml
---
name: data-migrator
version: 2.0.0  # Phase 2
description: Migrate data between databases
tools:
  - database_tools.db_connect
  - database_tools.db_schema
  - database_tools.db_query
  - database_tools.db_execute  # Phase 2
---

# Data Migrator

Safely migrate data between databases.

## Features (Phase 2)

- Schema comparison
- Data validation
- Incremental migration
- Rollback support
```

### Pattern 4: Schema Documentation Bundle

**Use case:** Generate schema documentation.

```yaml
---
name: schema-documenter
version: 1.0.0
description: Generate database schema documentation
tools:
  - database_tools.db_connect
  - database_tools.db_schema
---

# Schema Documenter

Generate comprehensive database schema documentation.

## Features

- Markdown documentation
- ER diagrams
- Data dictionary
- Relationship mapping
```

**Implementation:**

```python
def generate_schema_docs(connection_name: str) -> str:
    """Generate markdown documentation for database schema."""
    schema = db_schema(
        connection_name=connection_name,
        include_indexes=True,
        include_foreign_keys=True
    )
    
    if not schema["success"]:
        return f"Error: {schema['error']}"
    
    docs = ["# Database Schema\n"]
    docs.append(f"Total tables: {schema['total_tables']}\n")
    
    for table in schema["tables"]:
        docs.append(f"\n## Table: {table['name']}\n")
        docs.append("\n### Columns\n")
        docs.append("| Column | Type | Nullable | Default | Primary Key |")
        docs.append("|--------|------|----------|---------|-------------|")
        
        for col in table["columns"]:
            docs.append(
                f"| {col['name']} | {col['type']} | "
                f"{'Yes' if col['nullable'] else 'No'} | "
                f"{col['default'] or 'None'} | "
                f"{'Yes' if col['primary_key'] else 'No'} |"
            )
        
        if table.get("indexes"):
            docs.append("\n### Indexes\n")
            for idx in table["indexes"]:
                unique = "[UNIQUE] " if idx["unique"] else ""
                cols = ", ".join(idx["columns"])
                docs.append(f"- {unique}**{idx['name']}**: ({cols})")
        
        if table.get("foreign_keys"):
            docs.append("\n### Foreign Keys\n")
            for fk in table["foreign_keys"]:
                docs.append(
                    f"- {fk['column']} → "
                    f"{fk['referenced_table']}.{fk['referenced_column']}"
                )
    
    return "\n".join(docs)
```

---

## Configuration Management

### Workspace Configuration

Place in `.amplifier/settings.yaml`:

```yaml
tools:
  database:
    connections:
      local_db:
        type: sqlite
        path: "./data/local.db"
        mode: read_only
```

**Benefits:**
- Version controlled with project
- Shared across team
- Project-specific settings

### User Configuration

Place in `~/.amplifier/settings.yaml`:

```yaml
tools:
  database:
    connections:
      personal_db:
        type: sqlite
        path: "${HOME}/data/personal.db"
        mode: read_only
```

**Benefits:**
- User-specific databases
- Not in version control
- Persists across projects

### Environment-Specific

Use environment variables:

```yaml
tools:
  database:
    connections:
      prod_db:
        type: sqlite
        path: "${PROD_DB_PATH}"
        mode: read_only
```

```bash
# Development
export PROD_DB_PATH=/mnt/dev/data.db

# Production
export PROD_DB_PATH=/mnt/prod/data.db
```

---

## Tool Registration

### Option 1: Python Package

```python
# setup.py or pyproject.toml
[project.entry-points."amplifier.tools"]
db_connect = "database_tools.tools:db_connect"
db_schema = "database_tools.tools:db_schema"
db_query = "database_tools.tools:db_query"
```

### Option 2: Bundle Manifest

```yaml
# bundle.md
---
name: my-bundle
tools:
  - database_tools.db_connect
  - database_tools.db_schema
  - database_tools.db_query
---
```

### Option 3: Direct Import

```python
from database_tools import db_connect, db_query, db_schema

# Use directly in code
```

---

## Best Practices

### 1. Connection Management

```python
# Good - use named connections
def analyze_data():
    db_connect(connection_name="app_db")
    # ... use connection

# Avoid - inline credentials
def analyze_data():
    db_connect(type="sqlite", path="/sensitive/path.db")
```

### 2. Error Handling

```python
# Always check success
result = db_query(connection_name="db", query="...")

if not result["success"]:
    # Log error
    logger.error(f"Query failed: {result.get('error')}")
    # Return user-friendly message
    return "Unable to retrieve data. Please try again."

# Use data
process_results(result["rows"])
```

### 3. Query Parameterization

```python
# Good - parameterized
def get_user(email: str):
    return db_query(
        connection_name="db",
        query="SELECT * FROM users WHERE email = ?",
        parameters=[email]
    )

# Bad - string concatenation
def get_user(email: str):
    return db_query(
        connection_name="db",
        query=f"SELECT * FROM users WHERE email = '{email}'"
    )
```

### 4. Schema-Driven Queries

```python
def query_table(table_name: str):
    # First, verify table exists
    schema = db_schema(connection_name="db", table_name=table_name)
    
    if not schema["success"] or not schema["tables"]:
        return {"error": f"Table {table_name} not found"}
    
    # Now query safely
    return db_query(
        connection_name="db",
        query=f"SELECT * FROM {table_name} LIMIT 100"
    )
```

### 5. Resource Limits

```python
# For interactive use - small limit
result = db_query(
    connection_name="db",
    query="SELECT * FROM users",
    limit=100  # Fast response
)

# For analysis - larger limit
result = db_query(
    connection_name="db",
    query="SELECT * FROM analytics",
    limit=1000  # More comprehensive
)
```

---

## Testing Bundles

### Unit Tests

```python
import pytest
from database_tools import db_connect, db_query

def test_bundle_query(sample_db):
    """Test bundle query function."""
    # Connect to test database
    result = db_connect(type="sqlite", path=sample_db)
    conn_name = result["connection_name"]
    
    # Run bundle function
    data = my_bundle_function(conn_name)
    
    # Assert results
    assert len(data) > 0
```

### Integration Tests

```python
def test_bundle_workflow(test_config):
    """Test complete bundle workflow."""
    # Setup
    db_connect(connection_name="test_db")
    
    # Execute workflow
    result = bundle_workflow()
    
    # Verify
    assert result["success"]
```

---

## Performance Tips

### 1. Use Appropriate Limits

```python
# Don't fetch everything
result = db_query(
    connection_name="db",
    query="SELECT * FROM large_table",
    limit=100  # Only what you need
)
```

### 2. Monitor Query Time

```python
result = db_query(connection_name="db", query="...")

if result["query_time_ms"] > 5000:  # > 5 seconds
    logger.warning(f"Slow query: {result['query_time_ms']}ms")
```

### 3. Use Indexes

```python
# Check indexes first
schema = db_schema(connection_name="db", table_name="users")

for idx in schema["tables"][0]["indexes"]:
    print(f"Index on: {idx['columns']}")

# Query using indexed columns
result = db_query(
    connection_name="db",
    query="SELECT * FROM users WHERE email = ?",  # email is indexed
    parameters=[email]
)
```

---

## Troubleshooting

### Issue: Connection Not Found

```python
result = db_connect(connection_name="my_db")
# Error: Connection 'my_db' not found
```

**Solution:**
1. Check `settings.yaml` exists
2. Verify connection name spelling
3. Check file is in correct location

### Issue: Permission Denied

```python
# Error: Database file not found or permission denied
```

**Solution:**
1. Check file path is correct
2. Verify file permissions
3. Ensure path is accessible

### Issue: Query Blocked

```python
# Error: DROP is not allowed in read-only mode
```

**Solution:**
1. Verify query is SELECT only
2. Check connection mode
3. Review blocked keywords

---

## Additional Resources

- [TOOLS.md](TOOLS.md) - Complete tool reference
- [CONFIGURATION.md](CONFIGURATION.md) - Configuration guide
- [SAFETY.md](SAFETY.md) - Security features
- [../examples/](../examples/) - Code examples
