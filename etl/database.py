
"""PostgreSQL connection management for the transaction ETL."""

import os
from contextlib import contextmanager

import psycopg2
from dotenv import load_dotenv

from etl.config import PROJECT_ROOT


def get_database_config() -> dict:
    """Load and validate PostgreSQL connection settings."""

    load_dotenv(PROJECT_ROOT / ".env")

    required = [
        "WAREHOUSE_HOST",
        "WAREHOUSE_PORT",
        "WAREHOUSE_DATABASE",
        "WAREHOUSE_USER",
        "WAREHOUSE_PASSWORD",
    ]

    missing = [
        key for key in required
        if not os.getenv(key)
    ]

    if missing:
        raise RuntimeError(
            "Missing database environment variables: "
            + ", ".join(missing)
        )

    return {
        "host": os.getenv("WAREHOUSE_HOST"),
        "port": int(os.environ["WAREHOUSE_PORT"]),
        "dbname": os.getenv("WAREHOUSE_DATABASE"),
        "user": os.getenv("WAREHOUSE_USER"),
        "password": os.getenv("WAREHOUSE_PASSWORD"),
        "connect_timeout": 10,
    }



@contextmanager
def get_connection():
    """Provide a PostgreSQL connection with transaction management."""

    connection = psycopg2.connect(**get_database_config())

    try:
        with connection:
            yield connection
    finally:
        connection.close()


def test_connection() -> None:
    """Verify the warehouse connection and database identity."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    current_database(),
                    current_user,
                    version();
            """)

            database, user, version = cursor.fetchone()

            print("[PASS] PostgreSQL connection established.")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"Version: {version.split(',')[0]}")


if __name__ == "__main__":
    test_connection()