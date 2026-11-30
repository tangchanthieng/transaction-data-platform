
import os
import sys

import psycopg2
from dotenv import load_dotenv


def main():
    load_dotenv()

    required_vars = [
        "WAREHOUSE_HOST",
        "WAREHOUSE_PORT",
        "WAREHOUSE_DATABASE",
        "WAREHOUSE_USER",
        "WAREHOUSE_PASSWORD",
    ]

    missing = [
        name for name in required_vars
        if not os.getenv(name)
    ]

    if missing:
        raise RuntimeError(
            f"Missing environment variables: {', '.join(missing)}"
        )

    connection = None

    try:
        connection = psycopg2.connect(
            host=os.getenv("WAREHOUSE_HOST"),
            port=int(os.environ["WAREHOUSE_PORT"]),
            dbname=os.getenv("WAREHOUSE_DATABASE"),
            user=os.getenv("WAREHOUSE_USER"),
            password=os.getenv("WAREHOUSE_PASSWORD"),
            connect_timeout=10,
        )

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    current_database(),
                    current_user,
                    version();
            """)

            row = cursor.fetchone()
            if row is None:
                raise RuntimeError("Database status query returned no result.")

            database, user, version = row

            print("[PASS] PostgreSQL connection successful.")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"Server: {version.split(',')[0]}")

            cursor.execute("""
                SELECT schema_name
                FROM information_schema.schemata
                WHERE schema_name IN (
                    'bronze',
                    'silver',
                    'gold',
                    'control'
                )
                ORDER BY schema_name;
            """)

            schemas = [row[0] for row in cursor.fetchall()]

            expected = {"bronze", "silver", "gold", "control"}

            print("\nSCHEMA VERIFICATION")

            for schema in sorted(expected):
                if schema in schemas:
                    print(f"[PASS] {schema}")
                else:
                    print(f"[FAIL] {schema}")

            if set(schemas) != expected:
                raise RuntimeError(
                    "One or more required schemas are missing."
                )

        print("\nALL CONNECTION CHECKS PASSED.")

    except Exception as error:
        print(f"[FAIL] {type(error).__name__}: {error}")
        sys.exit(1)

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()