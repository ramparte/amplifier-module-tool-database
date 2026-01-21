"""Tests for configuration system."""

import os
import tempfile
from pathlib import Path

import pytest

from database_tools.config import ConfigLoader
from database_tools.exceptions import ConfigurationError
from database_tools.safety.modes import SafetyMode


class TestConfigLoader:
    """Test configuration loading."""
    
    def test_load_valid_config(self, test_config_file):
        """Test loading valid configuration file."""
        config = ConfigLoader(test_config_file)
        
        assert len(config.connections) > 0
        assert "test_db" in config.connections
    
    def test_get_connection_by_name(self, test_config_file):
        """Test retrieving connection by name."""
        config = ConfigLoader(test_config_file)
        
        conn = config.get_connection("test_db")
        
        assert conn["type"] == "sqlite"
        assert "path" in conn
        assert conn["mode"] == "read_only"
    
    def test_get_nonexistent_connection(self, test_config_file):
        """Test error when getting non-existent connection."""
        config = ConfigLoader(test_config_file)
        
        with pytest.raises(ConfigurationError) as exc_info:
            config.get_connection("nonexistent")
        
        assert "not found" in str(exc_info.value).lower()
    
    def test_has_connection(self, test_config_file):
        """Test checking if connection exists."""
        config = ConfigLoader(test_config_file)
        
        assert config.has_connection("test_db")
        assert not config.has_connection("nonexistent")
    
    def test_list_connections(self, test_config_file):
        """Test listing all connections."""
        config = ConfigLoader(test_config_file)
        
        connections = config.list_connections()
        
        assert isinstance(connections, list)
        assert "test_db" in connections
        assert "test_memory" in connections
    
    def test_load_safety_config(self, test_config_file):
        """Test loading safety configuration."""
        config = ConfigLoader(test_config_file)
        
        safety_config = config.get_safety_config()
        
        assert safety_config.mode == SafetyMode.READ_ONLY
        assert safety_config.max_rows == 1000
        assert safety_config.query_timeout == 30
    
    def test_environment_variable_substitution(self, tmp_path):
        """Test environment variable substitution in config."""
        # Set env var
        os.environ["TEST_DB_PATH"] = "/tmp/test.db"
        
        # Create config with env var reference
        config_path = tmp_path / "settings.yaml"
        config_path.write_text("""
tools:
  database:
    connections:
      test:
        type: sqlite
        path: "${TEST_DB_PATH}"
        mode: read_only
""")
        
        config = ConfigLoader(config_path)
        conn = config.get_connection("test")
        
        assert conn["path"] == "/tmp/test.db"
        
        # Clean up
        del os.environ["TEST_DB_PATH"]
    
    def test_environment_variable_with_default(self, tmp_path):
        """Test environment variable with default value."""
        # Ensure env var doesn't exist
        if "NONEXISTENT_VAR" in os.environ:
            del os.environ["NONEXISTENT_VAR"]
        
        # Create config with env var and default
        config_path = tmp_path / "settings.yaml"
        config_path.write_text("""
tools:
  database:
    connections:
      test:
        type: sqlite
        path: "${NONEXISTENT_VAR:-/tmp/default.db}"
        mode: read_only
""")
        
        config = ConfigLoader(config_path)
        conn = config.get_connection("test")
        
        assert conn["path"] == "/tmp/default.db"
    
    def test_empty_config_file(self, tmp_path):
        """Test handling of empty config file."""
        config_path = tmp_path / "settings.yaml"
        config_path.write_text("")
        
        config = ConfigLoader(config_path)
        
        assert len(config.connections) == 0
    
    def test_missing_config_file(self, tmp_path):
        """Test handling of missing config file."""
        config_path = tmp_path / "nonexistent.yaml"
        
        config = ConfigLoader(config_path)
        
        # Should not raise, but have no connections
        assert len(config.connections) == 0
    
    def test_invalid_yaml_syntax(self, tmp_path):
        """Test error handling for invalid YAML."""
        config_path = tmp_path / "settings.yaml"
        config_path.write_text("invalid: yaml: syntax:")
        
        with pytest.raises(ConfigurationError) as exc_info:
            ConfigLoader(config_path)
        
        assert "parse" in str(exc_info.value).lower()
    
    def test_default_safety_config(self):
        """Test default safety configuration when no config file."""
        config = ConfigLoader(None)
        
        safety_config = config.get_safety_config()
        
        assert safety_config.mode == SafetyMode.READ_ONLY
        assert safety_config.max_rows == 1000
        assert safety_config.default_limit == 100
    
    def test_custom_safety_settings(self, tmp_path):
        """Test custom safety settings in config."""
        config_path = tmp_path / "settings.yaml"
        config_path.write_text("""
tools:
  database:
    default_mode: read_write
    max_rows: 500
    default_limit: 50
    query_timeout: 60
    connections: {}
""")
        
        config = ConfigLoader(config_path)
        safety_config = config.get_safety_config()
        
        assert safety_config.mode == SafetyMode.READ_WRITE
        assert safety_config.max_rows == 500
        assert safety_config.default_limit == 50
        assert safety_config.query_timeout == 60
    
    def test_connection_config_isolation(self, test_config_file):
        """Test that getting connection returns a copy."""
        config = ConfigLoader(test_config_file)
        
        conn1 = config.get_connection("test_db")
        conn2 = config.get_connection("test_db")
        
        # Modify one copy
        conn1["mode"] = "modified"
        
        # Other copy should be unchanged
        assert conn2["mode"] == "read_only"
