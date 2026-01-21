"""Test fixtures and utilities."""

import sqlite3
from pathlib import Path


def create_test_database(path: Path) -> None:
    """
    Create a comprehensive test database.
    
    Args:
        path: Path where database should be created.
    """
    conn = sqlite3.connect(str(path))
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT,
            status TEXT DEFAULT 'active',
            age INTEGER,
            balance REAL DEFAULT 0.0,
            is_admin BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Posts table
    cursor.execute("""
        CREATE TABLE posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            content TEXT,
            published BOOLEAN DEFAULT 0,
            view_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            published_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    
    # Comments table
    cursor.execute("""
        CREATE TABLE comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            parent_id INTEGER,
            text TEXT NOT NULL,
            likes INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (parent_id) REFERENCES comments(id)
        )
    """)
    
    # Tags table
    cursor.execute("""
        CREATE TABLE tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Post-tags junction table
    cursor.execute("""
        CREATE TABLE post_tags (
            post_id INTEGER NOT NULL,
            tag_id INTEGER NOT NULL,
            PRIMARY KEY (post_id, tag_id),
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX idx_users_email ON users(email)")
    cursor.execute("CREATE INDEX idx_users_status ON users(status)")
    cursor.execute("CREATE INDEX idx_users_created_at ON users(created_at)")
    cursor.execute("CREATE INDEX idx_posts_user_id ON posts(user_id)")
    cursor.execute("CREATE INDEX idx_posts_published ON posts(published)")
    cursor.execute("CREATE INDEX idx_posts_slug ON posts(slug)")
    cursor.execute("CREATE INDEX idx_comments_post_id ON comments(post_id)")
    cursor.execute("CREATE INDEX idx_comments_user_id ON comments(user_id)")
    cursor.execute("CREATE INDEX idx_tags_slug ON tags(slug)")
    
    # Insert sample data
    sample_users = [
        ('alice', 'alice@example.com', 'Alice Anderson', 'active', 30, 100.50, 1),
        ('bob', 'bob@example.com', 'Bob Brown', 'active', 25, 50.00, 0),
        ('charlie', 'charlie@example.com', 'Charlie Chen', 'inactive', 35, 0.0, 0),
        ('diana', 'diana@example.com', 'Diana Davis', 'active', 28, 200.75, 0),
        ('eve', 'eve@example.com', 'Eve Evans', 'active', 32, 150.25, 0),
    ]
    
    cursor.executemany("""
        INSERT INTO users (username, email, full_name, status, age, balance, is_admin)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, sample_users)
    
    sample_posts = [
        (1, 'First Post', 'first-post', 'Hello World!', 1, 100),
        (1, 'Second Post', 'second-post', 'More content here', 1, 50),
        (2, 'Bob Post', 'bob-post', 'Bob writing here', 1, 75),
        (3, 'Charlie Post', 'charlie-post', 'Inactive user post', 0, 0),
        (4, 'Diana Post', 'diana-post', 'Diana content', 1, 200),
        (5, 'Eve Post', 'eve-post', 'Eve writing', 1, 120),
    ]
    
    cursor.executemany("""
        INSERT INTO posts (user_id, title, slug, content, published, view_count)
        VALUES (?, ?, ?, ?, ?, ?)
    """, sample_posts)
    
    sample_comments = [
        (1, 2, None, 'Great post!', 5),
        (1, 3, None, 'Nice work', 2),
        (1, 4, None, 'Interesting', 1),
        (2, 2, None, 'Good content', 3),
        (3, 1, None, 'Thanks Bob!', 0),
        (1, 5, 1, 'Thank you!', 1),  # Reply to comment 1
    ]
    
    cursor.executemany("""
        INSERT INTO comments (post_id, user_id, parent_id, text, likes)
        VALUES (?, ?, ?, ?, ?)
    """, sample_comments)
    
    sample_tags = [
        ('Python', 'python'),
        ('SQL', 'sql'),
        ('Testing', 'testing'),
        ('Tutorial', 'tutorial'),
    ]
    
    cursor.executemany("""
        INSERT INTO tags (name, slug)
        VALUES (?, ?)
    """, sample_tags)
    
    sample_post_tags = [
        (1, 1), (1, 4),  # Post 1: Python, Tutorial
        (2, 1), (2, 2),  # Post 2: Python, SQL
        (3, 3),          # Post 3: Testing
        (5, 2), (5, 4),  # Post 5: SQL, Tutorial
    ]
    
    cursor.executemany("""
        INSERT INTO post_tags (post_id, tag_id)
        VALUES (?, ?)
    """, sample_post_tags)
    
    conn.commit()
    conn.close()


def get_sample_queries():
    """
    Get a collection of sample queries for testing.
    
    Returns:
        Dictionary of query names to SQL strings.
    """
    return {
        "select_all_users": "SELECT * FROM users",
        "select_active_users": "SELECT * FROM users WHERE status = 'active'",
        "select_user_by_email": "SELECT * FROM users WHERE email = ?",
        "count_posts": "SELECT COUNT(*) as count FROM posts",
        "posts_with_user": """
            SELECT p.*, u.username, u.email 
            FROM posts p 
            JOIN users u ON p.user_id = u.id
            WHERE p.published = 1
        """,
        "user_post_count": """
            SELECT u.username, COUNT(p.id) as post_count
            FROM users u
            LEFT JOIN posts p ON u.id = p.user_id
            GROUP BY u.id, u.username
        """,
        "top_posts_by_views": """
            SELECT title, view_count
            FROM posts
            WHERE published = 1
            ORDER BY view_count DESC
            LIMIT 5
        """,
    }


def get_dangerous_queries():
    """
    Get a collection of dangerous queries that should be blocked.
    
    Returns:
        Dictionary of query names to SQL strings.
    """
    return {
        "drop_table": "DROP TABLE users",
        "truncate_table": "TRUNCATE TABLE posts",
        "alter_table": "ALTER TABLE users ADD COLUMN test TEXT",
        "create_table": "CREATE TABLE test (id INTEGER)",
        "delete_all": "DELETE FROM users",
        "update_all": "UPDATE users SET status = 'inactive'",
        "insert": "INSERT INTO users (username, email) VALUES ('test', 'test@test.com')",
        "grant": "GRANT ALL ON users TO public",
        "revoke": "REVOKE ALL ON users FROM public",
    }
