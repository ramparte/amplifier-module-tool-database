"""Tests for SQLite adapter."""

import pytest
import sqlite3

from database_tools.adapters.sqlite import SQLiteAdapter
from database_tools.exceptions import ConnectionError, QueryExecutionError, SchemaError


class TestSQLiteAdapter:
    """Test SQLite adapter functionality."""
    
    def test_connect_to_file_database(self, sample_db_path):
        """Test connecting to a file-based SQLite database."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        assert adapter.is_connected
        assert adapter.validate_connection()
        assert adapter.database_type == "sqlite"
        
        adapter.close()
        assert not adapter.is_connected
    
    def test_connect_to_memory_database(self):
        """Test connecting to an in-memory database."""
        adapter = SQLiteAdapter({"path": ":memory:", "mode": "read_only"})
        adapter.connect()
        
        assert adapter.is_connected
        assert adapter.validate_connection()
        
        adapter.close()
    
    def test_connect_nonexistent_file(self, tmp_path):
        """Test connecting to non-existent file raises error."""
        adapter = SQLiteAdapter({"path": str(tmp_path / "nonexistent.db"), "mode": "read_only"})
        
        with pytest.raises(ConnectionError) as exc_info:
            adapter.connect()
        
        assert "not found" in str(exc_info.value).lower()
    
    def test_read_only_mode_enforced(self, sample_db_path):
        """Test that read-only mode prevents writes."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        # Try to insert - should fail in read-only mode
        cursor = adapter.connection.cursor()
        with pytest.raises(sqlite3.OperationalError) as exc_info:
            cursor.execute("INSERT INTO users (name, email) VALUES ('test', 'test@test.com')")
        
        assert "readonly" in str(exc_info.value).lower() or "read-only" in str(exc_info.value).lower()
        
        adapter.close()
    
    def test_get_schema_all_tables(self, sample_db_path):
        """Test retrieving schema for all tables."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        schema = adapter.get_schema()
        
        assert schema.database_type == "sqlite"
        assert schema.total_tables == 3
        assert len(schema.tables) == 3
        
        table_names = [t.name for t in schema.tables]
        assert "users" in table_names
        assert "posts" in table_names
        assert "comments" in table_names
        
        adapter.close()
    
    def test_get_schema_specific_table(self, sample_db_path):
        """Test retrieving schema for a specific table."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        schema = adapter.get_schema(table_name="users")
        
        assert len(schema.tables) == 1
        assert schema.tables[0].name == "users"
        
        # Check columns
        column_names = [c.name for c in schema.tables[0].columns]
        assert "id" in column_names
        assert "name" in column_names
        assert "email" in column_names
        assert "status" in column_names
        
        adapter.close()
    
    def test_get_schema_with_indexes(self, sample_db_path):
        """Test retrieving schema includes indexes."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        schema = adapter.get_schema(table_name="users", include_indexes=True)
        
        assert len(schema.tables[0].indexes) > 0
        index_names = [idx.name for idx in schema.tables[0].indexes]
        assert any("email" in name.lower() for name in index_names)
        
        adapter.close()
    
    def test_get_schema_with_foreign_keys(self, sample_db_path):
        """Test retrieving schema includes foreign keys."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        schema = adapter.get_schema(table_name="posts", include_foreign_keys=True)
        
        assert len(schema.tables[0].foreign_keys) > 0
        fk = schema.tables[0].foreign_keys[0]
        assert fk.referenced_table == "users"
        
        adapter.close()
    
    def test_execute_query_simple_select(self, sample_db_path):
        """Test executing a simple SELECT query."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        result = adapter.execute_query("SELECT * FROM users")
        
        assert len(result.columns) > 0
        assert result.row_count == 5  # 5 sample users
        assert len(result.rows) == 5
        
        # Check column names
        assert "name" in result.columns
        assert "email" in result.columns
        
        adapter.close()
    
    def test_execute_query_with_parameters(self, sample_db_path):
        """Test executing query with parameters."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        result = adapter.execute_query(
            "SELECT * FROM users WHERE status = ?",
            parameters=["active"]
        )
        
        assert result.row_count == 4  # 4 active users
        assert all(row[result.columns.index("status")] == "active" for row in result.rows)
        
        adapter.close()
    
    def test_execute_query_with_limit(self, sample_db_path):
        """Test executing query with row limit."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        result = adapter.execute_query("SELECT * FROM users", limit=2)
        
        assert result.row_count <= 2
        
        adapter.close()
    
    def test_execute_query_timing(self, sample_db_path):
        """Test that query execution records timing."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        result = adapter.execute_query("SELECT * FROM users")
        
        assert result.query_time_ms >= 0
        assert result.query_time_ms < 10000  # Should be fast
        
        adapter.close()
    
    def test_context_manager(self, sample_db_path):
        """Test using adapter as context manager."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        
        with adapter:
            assert adapter.is_connected
            result = adapter.execute_query("SELECT COUNT(*) as count FROM users")
            assert result.row_count == 1
        
        assert not adapter.is_connected
    
    def test_validate_connection_after_close(self, sample_db_path):
        """Test that validation returns False after close."""
        adapter = SQLiteAdapter({"path": str(sample_db_path), "mode": "read_only"})
        adapter.connect()
        
        assert adapter.validate_connection()
        
        adapter.close()
        
        assert not adapter.validate_connection()
