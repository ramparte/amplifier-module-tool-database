"""Integration tests for database tools."""

import pytest

from database_tools import db_connect, db_query, db_schema
from database_tools.config import ConfigLoader


class TestToolsIntegration:
    """Integration tests for all tools working together."""
    
    def test_connect_and_query_inline(self, sample_db_path):
        """Test connecting and querying with inline connection."""
        # Connect
        result = db_connect(type="sqlite", path=str(sample_db_path), mode="read_only")
        
        assert result["success"]
        conn_name = result["connection_name"]
        
        # Query
        query_result = db_query(
            connection_name=conn_name,
            query="SELECT * FROM users WHERE status = ?",
            parameters=["active"]
        )
        
        assert query_result["success"]
        assert query_result["row_count"] == 4
        assert "name" in query_result["columns"]
        assert "email" in query_result["columns"]
    
    def test_connect_and_schema_inline(self, sample_db_path):
        """Test connecting and getting schema with inline connection."""
        # Connect
        result = db_connect(type="sqlite", path=str(sample_db_path), mode="read_only")
        assert result["success"]
        conn_name = result["connection_name"]
        
        # Get schema
        schema_result = db_schema(connection_name=conn_name)
        
        assert schema_result["success"]
        assert schema_result["total_tables"] == 3
        
        table_names = [t["name"] for t in schema_result["tables"]]
        assert "users" in table_names
        assert "posts" in table_names
        assert "comments" in table_names
    
    def test_connect_query_schema_workflow(self, sample_db_path):
        """Test complete workflow: connect, explore schema, query data."""
        # Step 1: Connect
        connect_result = db_connect(type="sqlite", path=str(sample_db_path))
        assert connect_result["success"]
        conn_name = connect_result["connection_name"]
        
        # Step 2: Explore schema to understand structure
        schema_result = db_schema(connection_name=conn_name, table_name="users")
        assert schema_result["success"]
        
        # Verify we got the users table structure
        assert len(schema_result["tables"]) == 1
        user_table = schema_result["tables"][0]
        columns = [c["name"] for c in user_table["columns"]]
        assert "name" in columns
        assert "email" in columns
        assert "status" in columns
        
        # Step 3: Query based on schema knowledge
        query_result = db_query(
            connection_name=conn_name,
            query="SELECT name, email FROM users WHERE status = ?",
            parameters=["active"],
            limit=10
        )
        
        assert query_result["success"]
        assert query_result["columns"] == ["name", "email"]
        assert query_result["row_count"] <= 10
    
    def test_query_with_row_limit_enforcement(self, sample_db_path):
        """Test that row limits are enforced."""
        result = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name = result["connection_name"]
        
        # Query without explicit limit - should get default limit
        query_result = db_query(
            connection_name=conn_name,
            query="SELECT * FROM users"
        )
        
        assert query_result["success"]
        # Should have limit applied automatically
        assert query_result["row_count"] <= 100
    
    def test_query_blocks_dangerous_operations(self, sample_db_path):
        """Test that dangerous queries are blocked."""
        result = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name = result["connection_name"]
        
        # Try DROP - should be blocked
        drop_result = db_query(
            connection_name=conn_name,
            query="DROP TABLE users"
        )
        assert not drop_result["success"]
        assert "DROP" in drop_result["error"]
        
        # Try DELETE - should be blocked in read-only mode
        delete_result = db_query(
            connection_name=conn_name,
            query="DELETE FROM users WHERE id = 1"
        )
        assert not delete_result["success"]
        assert "DELETE" in delete_result["error"] or "read-only" in delete_result["error"].lower()
        
        # Try UPDATE - should be blocked in read-only mode
        update_result = db_query(
            connection_name=conn_name,
            query="UPDATE users SET status = 'inactive'"
        )
        assert not update_result["success"]
        assert "UPDATE" in update_result["error"] or "read-only" in update_result["error"].lower()
    
    def test_query_with_parameterized_queries(self, sample_db_path):
        """Test parameterized queries prevent SQL injection."""
        result = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name = result["connection_name"]
        
        # Parameterized query (safe)
        query_result = db_query(
            connection_name=conn_name,
            query="SELECT * FROM users WHERE email = ?",
            parameters=["alice@example.com"]
        )
        
        assert query_result["success"]
        assert query_result["row_count"] == 1
    
    def test_schema_with_filters(self, sample_db_path):
        """Test schema tool with various filters."""
        result = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name = result["connection_name"]
        
        # Get specific table
        schema_result = db_schema(
            connection_name=conn_name,
            table_name="posts"
        )
        
        assert schema_result["success"]
        assert len(schema_result["tables"]) == 1
        assert schema_result["tables"][0]["name"] == "posts"
        
        # Check for foreign keys
        fks = schema_result["tables"][0].get("foreign_keys", [])
        assert len(fks) > 0
        assert any(fk["referenced_table"] == "users" for fk in fks)
    
    def test_connection_reuse(self, sample_db_path):
        """Test that connections are reused."""
        # Connect first time
        result1 = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name1 = result1["connection_name"]
        
        # Connect again with same parameters
        result2 = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name2 = result2["connection_name"]
        
        # Should reuse same connection name
        assert conn_name1 == conn_name2
    
    def test_connect_with_named_connection(self, test_config_file):
        """Test connecting with named connection from config."""
        from database_tools.config import set_global_config
        config = ConfigLoader(test_config_file)
        set_global_config(config)
        
        # Connect using named connection
        result = db_connect(connection_name="test_db")
        
        assert result["success"]
        assert result["database_type"] == "sqlite"
        assert result["mode"] == "read_only"
    
    def test_error_handling_nonexistent_connection(self):
        """Test error handling for non-existent connection."""
        result = db_connect(connection_name="nonexistent")
        
        assert not result["success"]
        assert "not found" in result["error"].lower()
    
    def test_error_handling_invalid_query(self, sample_db_path):
        """Test error handling for invalid SQL."""
        result = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name = result["connection_name"]
        
        # Invalid SQL syntax
        query_result = db_query(
            connection_name=conn_name,
            query="SELECT * FROMMMM users"  # Typo
        )
        
        assert not query_result["success"]
        assert "error" in query_result
    
    def test_query_execution_timing(self, sample_db_path):
        """Test that query execution includes timing information."""
        result = db_connect(type="sqlite", path=str(sample_db_path))
        conn_name = result["connection_name"]
        
        query_result = db_query(
            connection_name=conn_name,
            query="SELECT * FROM users"
        )
        
        assert query_result["success"]
        assert "query_time_ms" in query_result
        assert query_result["query_time_ms"] >= 0


class TestConfiguredConnections:
    """Test tools with configured connections."""
    
    def test_named_connection_from_config(self, test_config_file, sample_db_path):
        """Test using named connection from settings.yaml."""
        from database_tools.config import set_global_config
        # Load config
        config = ConfigLoader(test_config_file)
        set_global_config(config)
        
        # Use named connection
        result = db_connect(connection_name="test_db")
        
        assert result["success"]
        
        # Query using named connection
        query_result = db_query(
            connection_name="test_db",
            query="SELECT COUNT(*) as count FROM users"
        )
        
        assert query_result["success"]
        assert query_result["row_count"] == 1
    
    def test_list_available_connections(self, test_config_file):
        """Test listing available connections."""
        config = ConfigLoader(test_config_file)
        
        connections = config.list_connections()
        
        assert "test_db" in connections
        assert "test_memory" in connections
        assert "test_writable" in connections
