#!/usr/bin/env python3
"""
Basic usage examples for database tools.

Demonstrates:
- Connecting to databases
- Exploring schema
- Executing queries
- Error handling
"""

from database_tools import db_connect, db_query, db_schema


def example_1_connect_and_explore():
    """Connect to a database and explore its structure."""
    print("=" * 60)
    print("Example 1: Connect and Explore")
    print("=" * 60)
    
    # Connect to database
    result = db_connect(
        type="sqlite",
        path="./examples/sample.db",
        mode="read_only"
    )
    
    if not result["success"]:
        print(f"Connection failed: {result['error']}")
        return
    
    conn_name = result["connection_name"]
    print(f"✓ Connected: {conn_name} ({result['database_type']})")
    
    # Explore schema
    schema = db_schema(connection_name=conn_name)
    
    if schema["success"]:
        print(f"\n✓ Found {schema['total_tables']} tables:")
        for table in schema["tables"]:
            print(f"  - {table['name']} ({len(table['columns'])} columns)")


def example_2_simple_query():
    """Execute a simple SELECT query."""
    print("\n" + "=" * 60)
    print("Example 2: Simple Query")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Query all users
    result = db_query(
        connection_name=conn_name,
        query="SELECT * FROM users LIMIT 5"
    )
    
    if result["success"]:
        print(f"\n✓ Query returned {result['row_count']} rows")
        print(f"  Columns: {', '.join(result['columns'])}")
        print(f"  Time: {result['query_time_ms']:.2f}ms")
        
        # Display rows
        for i, row in enumerate(result["rows"], 1):
            print(f"  Row {i}: {row}")


def example_3_parameterized_query():
    """Execute a parameterized query (safe from SQL injection)."""
    print("\n" + "=" * 60)
    print("Example 3: Parameterized Query")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Query with parameters (positional)
    result = db_query(
        connection_name=conn_name,
        query="SELECT * FROM users WHERE status = ? AND age > ?",
        parameters=["active", 25]
    )
    
    if result["success"]:
        print(f"\n✓ Found {result['row_count']} active users over 25")
        for row in result["rows"]:
            idx = result["columns"].index("name")
            print(f"  - {row[idx]}")


def example_4_named_parameters():
    """Execute query with named parameters."""
    print("\n" + "=" * 60)
    print("Example 4: Named Parameters")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Query with named parameters
    result = db_query(
        connection_name=conn_name,
        query="SELECT * FROM users WHERE email = :email",
        parameters={"email": "alice@example.com"}
    )
    
    if result["success"]:
        print(f"\n✓ Found {result['row_count']} user(s)")
        if result["rows"]:
            row = result["rows"][0]
            name_idx = result["columns"].index("name")
            email_idx = result["columns"].index("email")
            print(f"  Name: {row[name_idx]}")
            print(f"  Email: {row[email_idx]}")


def example_5_aggregation():
    """Execute aggregation queries."""
    print("\n" + "=" * 60)
    print("Example 5: Aggregation")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Count by status
    result = db_query(
        connection_name=conn_name,
        query="""
            SELECT status, COUNT(*) as count
            FROM users
            GROUP BY status
            ORDER BY count DESC
        """
    )
    
    if result["success"]:
        print("\n✓ User counts by status:")
        status_idx = result["columns"].index("status")
        count_idx = result["columns"].index("count")
        for row in result["rows"]:
            print(f"  {row[status_idx]}: {row[count_idx]}")


def example_6_joins():
    """Execute queries with JOINs."""
    print("\n" + "=" * 60)
    print("Example 6: JOIN Query")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Join users and posts
    result = db_query(
        connection_name=conn_name,
        query="""
            SELECT u.name, COUNT(p.id) as post_count
            FROM users u
            LEFT JOIN posts p ON u.id = p.user_id
            GROUP BY u.id, u.name
            ORDER BY post_count DESC
            LIMIT 5
        """
    )
    
    if result["success"]:
        print("\n✓ Top users by post count:")
        name_idx = result["columns"].index("name")
        count_idx = result["columns"].index("post_count")
        for row in result["rows"]:
            print(f"  {row[name_idx]}: {row[count_idx]} posts")


def example_7_error_handling():
    """Demonstrate error handling."""
    print("\n" + "=" * 60)
    print("Example 7: Error Handling")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Try an invalid query
    result = db_query(
        connection_name=conn_name,
        query="SELECT * FROM nonexistent_table"
    )
    
    if not result["success"]:
        print(f"\n✗ Query failed (expected):")
        print(f"  Error: {result['error']}")
        if "error_code" in result:
            print(f"  Code: {result['error_code']}")
    
    # Try a blocked operation
    result = db_query(
        connection_name=conn_name,
        query="DROP TABLE users"
    )
    
    if not result["success"]:
        print(f"\n✗ DROP blocked (expected):")
        print(f"  Error: {result['error']}")


def example_8_schema_details():
    """Explore detailed schema information."""
    print("\n" + "=" * 60)
    print("Example 8: Detailed Schema")
    print("=" * 60)
    
    # Connect
    result = db_connect(type="sqlite", path="./examples/sample.db")
    conn_name = result["connection_name"]
    
    # Get detailed schema for users table
    schema = db_schema(
        connection_name=conn_name,
        table_name="users",
        include_indexes=True,
        include_foreign_keys=True
    )
    
    if schema["success"] and schema["tables"]:
        table = schema["tables"][0]
        print(f"\n✓ Table: {table['name']}")
        
        print("\n  Columns:")
        for col in table["columns"]:
            pk = " [PK]" if col["primary_key"] else ""
            nullable = "NULL" if col["nullable"] else "NOT NULL"
            print(f"    - {col['name']}: {col['type']} {nullable}{pk}")
        
        if "indexes" in table and table["indexes"]:
            print("\n  Indexes:")
            for idx in table["indexes"]:
                unique = " [UNIQUE]" if idx["unique"] else ""
                cols = ", ".join(idx["columns"])
                print(f"    - {idx['name']}: ({cols}){unique}")


def example_9_named_connection():
    """Use a named connection from settings.yaml."""
    print("\n" + "=" * 60)
    print("Example 9: Named Connection")
    print("=" * 60)
    
    # Connect using named connection (requires settings.yaml)
    result = db_connect(connection_name="local_app")
    
    if result["success"]:
        print(f"\n✓ Connected via named connection")
        print(f"  Name: {result['connection_name']}")
        print(f"  Type: {result['database_type']}")
        print(f"  Mode: {result['mode']}")
    else:
        print(f"\n✗ Named connection not found: {result['error']}")
        print("  (This is expected if settings.yaml not configured)")


if __name__ == "__main__":
    try:
        example_1_connect_and_explore()
        example_2_simple_query()
        example_3_parameterized_query()
        example_4_named_parameters()
        example_5_aggregation()
        example_6_joins()
        example_7_error_handling()
        example_8_schema_details()
        example_9_named_connection()
        
        print("\n" + "=" * 60)
        print("All examples completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
