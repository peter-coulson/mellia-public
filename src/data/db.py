"""
Database Connection Layer

Provides PostgreSQL connection pool with proper configuration.
Supports environment-based connection string and schema initialization.
"""

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Any

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor


# Connection pool (initialized lazily)
_connection_pool: pool.ThreadedConnectionPool | None = None


def get_connection_string() -> str:
    """Get PostgreSQL connection string from environment."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL environment variable is required")
    return url


def _get_pool() -> pool.ThreadedConnectionPool:
    """Get or create the connection pool."""
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = pool.ThreadedConnectionPool(
            minconn=2,
            maxconn=20,  # Increased for concurrent operations
            dsn=get_connection_string(),
        )
    return _connection_pool


def get_direct_connection() -> psycopg2.extensions.connection:
    """
    Get a direct connection (not from pool) for long-running operations.

    Use this for operations like dictionary loading that hold connections
    for extended periods. Caller is responsible for closing the connection.
    """
    return psycopg2.connect(get_connection_string())


def get_connection() -> psycopg2.extensions.connection:
    """
    Get a connection from the pool.

    Returns:
        PostgreSQL connection with RealDictCursor as default.
    """
    return _get_pool().getconn()


def return_connection(conn: psycopg2.extensions.connection) -> None:
    """Return a connection to the pool."""
    if _connection_pool is not None:
        _connection_pool.putconn(conn)


@contextmanager
def get_db() -> Generator[psycopg2.extensions.connection, None, None]:
    """
    Context manager for database connections.

    Usage:
        with get_db() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM users")

    Yields:
        PostgreSQL connection from pool
    """
    conn = get_connection()
    try:
        yield conn
    finally:
        return_connection(conn)


def get_schema_sql() -> str:
    """Load PostgreSQL schema from file."""
    schema_path = Path(__file__).parent / "schema.sql"
    return schema_path.read_text()


def init_db() -> None:
    """
    Initialize database with schema.

    Creates all tables from schema_pg.sql. Safe to call if tables exist -
    uses IF NOT EXISTS patterns.
    """
    schema = get_schema_sql()
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(schema)
        conn.commit()
    finally:
        return_connection(conn)


def ensure_db_exists() -> bool:
    """
    Ensure database schema is initialized.

    Returns:
        True if schema was created, False if tables already existed.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Check if users table exists
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'users'
                )
            """)
            exists = cur.fetchone()[0]

        if exists:
            return False

        init_db()
        return True
    finally:
        return_connection(conn)


# FastAPI dependency - test connection override
_test_db_connection: psycopg2.extensions.connection | None = None


def get_db_dependency() -> Generator[psycopg2.extensions.connection, None, None]:
    """
    FastAPI dependency for database connections.

    Gets a connection from the pool for each request.
    Override this in tests by using set_db_for_testing().

    Yields:
        PostgreSQL connection that will be returned to pool after request.
    """
    # In test mode, return the test connection without returning to pool
    if _test_db_connection is not None:
        yield _test_db_connection
        return

    # Production: get connection from pool
    conn = get_connection()
    try:
        yield conn
    finally:
        return_connection(conn)


def set_db_for_testing(conn: psycopg2.extensions.connection | None) -> None:
    """
    Set database connection for testing.

    Args:
        conn: Connection to use, or None to reset to default behavior.
    """
    global _test_db_connection
    _test_db_connection = conn


def close_pool() -> None:
    """Close all connections in the pool. Call on application shutdown."""
    global _connection_pool
    if _connection_pool is not None:
        _connection_pool.closeall()
        _connection_pool = None
