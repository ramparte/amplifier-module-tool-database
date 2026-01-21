"""Tests for safety validation features."""

import pytest

from database_tools.exceptions import PermissionError, QueryValidationError
from database_tools.safety.limits import LimitEnforcer
from database_tools.safety.modes import SafetyConfig, SafetyMode
from database_tools.safety.validator import QueryValidator


class TestQueryValidator:
    """Test query validation."""
    
    def test_validate_safe_select(self):
        """Test that safe SELECT queries pass validation."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        # Should not raise
        validator.validate("SELECT * FROM users")
        validator.validate("SELECT id, name FROM users WHERE status = 'active'")
        validator.validate("SELECT COUNT(*) FROM posts")
    
    def test_block_drop_in_read_only(self):
        """Test that DROP is blocked."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(QueryValidationError) as exc_info:
            validator.validate("DROP TABLE users")
        
        assert "DROP" in str(exc_info.value)
    
    def test_block_truncate_in_read_only(self):
        """Test that TRUNCATE is blocked."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(QueryValidationError) as exc_info:
            validator.validate("TRUNCATE TABLE users")
        
        assert "TRUNCATE" in str(exc_info.value)
    
    def test_block_alter_in_read_only(self):
        """Test that ALTER is blocked."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(QueryValidationError) as exc_info:
            validator.validate("ALTER TABLE users ADD COLUMN test TEXT")
        
        assert "ALTER" in str(exc_info.value)
    
    def test_block_create_in_read_only(self):
        """Test that CREATE is blocked."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(QueryValidationError) as exc_info:
            validator.validate("CREATE TABLE test (id INTEGER)")
        
        assert "CREATE" in str(exc_info.value)
    
    def test_block_insert_in_read_only(self):
        """Test that INSERT is blocked in read-only mode."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(PermissionError) as exc_info:
            validator.validate("INSERT INTO users (name, email) VALUES ('test', 'test@test.com')")
        
        assert "INSERT" in str(exc_info.value)
        assert "read-only" in str(exc_info.value).lower()
    
    def test_block_update_in_read_only(self):
        """Test that UPDATE is blocked in read-only mode."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(PermissionError) as exc_info:
            validator.validate("UPDATE users SET status = 'inactive'")
        
        assert "UPDATE" in str(exc_info.value)
    
    def test_block_delete_in_read_only(self):
        """Test that DELETE is blocked in read-only mode."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        with pytest.raises(PermissionError) as exc_info:
            validator.validate("DELETE FROM users WHERE id = 1")
        
        assert "DELETE" in str(exc_info.value)
    
    def test_case_insensitive_blocking(self):
        """Test that keyword blocking is case-insensitive."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        # All variations should be blocked
        with pytest.raises(QueryValidationError):
            validator.validate("drop table users")
        
        with pytest.raises(QueryValidationError):
            validator.validate("DROP TABLE users")
        
        with pytest.raises(QueryValidationError):
            validator.validate("DrOp TaBlE users")
    
    def test_normalize_sql_removes_comments(self):
        """Test that SQL normalization removes comments."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        sql_with_comments = """
        -- This is a comment
        SELECT * FROM users
        /* Multi-line
           comment */
        WHERE status = 'active'
        """
        
        # Should not raise
        validator.validate(sql_with_comments)
    
    def test_add_limit_clause_to_query(self):
        """Test adding LIMIT clause to query without one."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        sql = "SELECT * FROM users"
        limited = validator.add_limit_clause(sql, 100)
        
        assert "LIMIT 100" in limited
    
    def test_enforce_max_limit(self):
        """Test enforcing maximum limit when existing limit is too high."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        sql = "SELECT * FROM users LIMIT 5000"
        limited = validator.add_limit_clause(sql, 1000)
        
        assert "LIMIT 1000" in limited
        assert "LIMIT 5000" not in limited
    
    def test_respect_lower_limit(self):
        """Test respecting existing limit if lower than max."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        validator = QueryValidator(config)
        
        sql = "SELECT * FROM users LIMIT 50"
        limited = validator.add_limit_clause(sql, 1000)
        
        assert "LIMIT 50" in limited


class TestLimitEnforcer:
    """Test row limit enforcement."""
    
    def test_extract_limit(self):
        """Test extracting LIMIT value from query."""
        assert LimitEnforcer.extract_limit("SELECT * FROM users LIMIT 100") == 100
        assert LimitEnforcer.extract_limit("SELECT * FROM users LIMIT 50") == 50
        assert LimitEnforcer.extract_limit("SELECT * FROM users") is None
    
    def test_has_limit(self):
        """Test detecting LIMIT clause."""
        assert LimitEnforcer.has_limit("SELECT * FROM users LIMIT 100")
        assert not LimitEnforcer.has_limit("SELECT * FROM users")
    
    def test_inject_limit(self):
        """Test injecting LIMIT clause."""
        sql = "SELECT * FROM users"
        limited = LimitEnforcer.inject_limit(sql, 100)
        
        assert "LIMIT 100" in limited
    
    def test_inject_limit_with_semicolon(self):
        """Test injecting LIMIT with trailing semicolon."""
        sql = "SELECT * FROM users;"
        limited = LimitEnforcer.inject_limit(sql, 100)
        
        assert "LIMIT 100" in limited
        assert limited.count("LIMIT") == 1
    
    def test_enforce_max_limit(self):
        """Test enforcing maximum limit."""
        sql = "SELECT * FROM users LIMIT 5000"
        enforced = LimitEnforcer.enforce_max_limit(sql, 1000)
        
        assert "LIMIT 1000" in enforced
        assert "LIMIT 5000" not in enforced


class TestSafetyConfig:
    """Test safety configuration."""
    
    def test_default_config(self):
        """Test default safety configuration."""
        config = SafetyConfig()
        
        assert config.mode == SafetyMode.READ_ONLY
        assert config.max_rows == 1000
        assert config.default_limit == 100
        assert config.query_timeout == 30
    
    def test_is_keyword_blocked_ddl(self):
        """Test that DDL keywords are always blocked."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        
        assert config.is_keyword_blocked("DROP")
        assert config.is_keyword_blocked("TRUNCATE")
        assert config.is_keyword_blocked("ALTER")
        assert config.is_keyword_blocked("CREATE")
    
    def test_is_keyword_blocked_dml_read_only(self):
        """Test that DML keywords are blocked in read-only mode."""
        config = SafetyConfig(mode=SafetyMode.READ_ONLY)
        
        assert config.is_keyword_blocked("INSERT")
        assert config.is_keyword_blocked("UPDATE")
        assert config.is_keyword_blocked("DELETE")
    
    def test_is_keyword_blocked_dml_read_write(self):
        """Test that DML keywords are allowed in read-write mode."""
        config = SafetyConfig(mode=SafetyMode.READ_WRITE)
        
        # DDL still blocked
        assert config.is_keyword_blocked("DROP")
        assert config.is_keyword_blocked("ALTER")
        
        # DML allowed (for Phase 2)
        assert not config.is_keyword_blocked("INSERT")
        assert not config.is_keyword_blocked("UPDATE")
        assert not config.is_keyword_blocked("DELETE")
    
    def test_get_effective_limit_default(self):
        """Test getting effective limit with no request."""
        config = SafetyConfig(default_limit=100, max_rows=1000)
        
        assert config.get_effective_limit(None) == 100
    
    def test_get_effective_limit_within_max(self):
        """Test getting effective limit within maximum."""
        config = SafetyConfig(max_rows=1000)
        
        assert config.get_effective_limit(500) == 500
    
    def test_get_effective_limit_exceeds_max(self):
        """Test getting effective limit when request exceeds max."""
        config = SafetyConfig(max_rows=1000)
        
        assert config.get_effective_limit(5000) == 1000
