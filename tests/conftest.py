"""Pytest configuration and fixtures."""

import sqlite3
import tempfile
from pathlib import Path

import pytest

from database_tools.config import ConfigLoader, reset_global_config
from database_tools.connection_manager import reset_global_manager


@pytest.fixture
def sample_db_path(tmp_path):
    """Create a sample SQLite database for testing."""
    db_path = tmp_path / "test.db"
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'active',
            age INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create posts table
    cursor.execute("""
        CREATE TABLE posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            published BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    
    # Create comments table
    cursor.execute("""
        CREATE TABLE comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX idx_users_email ON users(email)")
    cursor.execute("CREATE INDEX idx_users_status ON users(status)")
    cursor.execute("CREATE INDEX idx_posts_user_id ON posts(user_id)")
    cursor.execute("CREATE INDEX idx_comments_post_id ON comments(post_id)")
    
    # Insert sample data
    cursor.execute("""
        INSERT INTO users (name, email, status, age)
        VALUES 
            ('Alice', 'alice@example.com', 'active', 30),
            ('Bob', 'bob@example.com', 'active', 25),
            ('Charlie', 'charlie@example.com', 'inactive', 35),
            ('Diana', 'diana@example.com', 'active', 28),
            ('Eve', 'eve@example.com', 'active', 32)
    """)
    
    cursor.execute("""
        INSERT INTO posts (user_id, title, content, published)
        VALUES
            (1, 'First Post', 'Hello World!', 1),
            (1, 'Second Post', 'More content', 1),
            (2, 'Bob Post', 'Bob writing', 1),
            (3, 'Charlie Post', 'Inactive user post', 0),
            (4, 'Diana Post', 'Diana content', 1)
    """)
    
    cursor.execute("""
        INSERT INTO comments (post_id, user_id, text)
        VALUES
            (1, 2, 'Great post!'),
            (1, 3, 'Nice work'),
            (1, 4, 'Interesting'),
            (2, 2, 'Good content'),
            (3, 1, 'Thanks Bob!')
    """)
    
    conn.commit()
    conn.close()
    
    return db_path


@pytest.fixture
def memory_db():
    """Create an in-memory SQLite database for testing."""
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE test_table (
            id INTEGER PRIMARY KEY,
            value TEXT
        )
    """)
    
    cursor.execute("""
        INSERT INTO test_table (id, value)
        VALUES (1, 'test'), (2, 'data')
    """)
    
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def test_config_file(tmp_path, sample_db_path):
    """Create a test configuration file."""
    config_path = tmp_path / "settings.yaml"
    
    config_content = f"""
tools:
  database:
    default_mode: read_only
    max_rows: 1000
    default_limit: 100
    query_timeout: 30
    
    connections:
      test_db:
        type: sqlite
        path: "{sample_db_path}"
        mode: read_only
      
      test_memory:
        type: sqlite
        path: ":memory:"
        mode: read_only
      
      test_writable:
        type: sqlite
        path: "{sample_db_path}"
        mode: read_write
"""
    
    config_path.write_text(config_content)
    return config_path


@pytest.fixture(autouse=True)
def reset_globals():
    """Reset global state before each test."""
    reset_global_config()
    reset_global_manager()
    yield
    reset_global_config()
    reset_global_manager()
