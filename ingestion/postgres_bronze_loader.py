
import argparse
import csv
import os
import re
import sys

from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values


# ---------------------------------------------------------
# PROJECT CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

EXPECTED_RECORDS = 20_000

EXPECTED_HEADERS = [
    "created_at",
    "order_id",
    "processed_at",
    "order_type",
    "user_id",
    "ip_country",
    "currency",
    "amount",
    "payment_method",
    "order_payment_type",
    "bin_country",
    "bank_id",
    "psp_id",
    "has_refund",
    "refunded_amount",
    "is_secured",
    "status",
    "error_code",
    "batch_id",
    "source_filename",
]

INSERT_COLUMNS = ", ".join(EXPECTED_HEADERS)


# ---------------------------------------------------------
# ENVIRONMENT
# ---------------------------------------------------------

def get_database_config():
    load_dotenv(PROJECT_ROOT / ".env")

    required = [
        "WAREHOUSE_HOST",
        "WAREHOUSE_PORT",
        "WAREHOUSE_DATABASE",
        "WAREHOUSE_USER",
        "WAREHOUSE_PASSWORD",
    ]

    missing = [
        name for name in required
        if not os.getenv(name)
    ]

    if missing:
        raise RuntimeError(
            "Missing environment variables: "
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


# ---------------------------------------------------------
# DATA CONVERSION
# ---------------------------------------------------------

def nullable_text(value):
    if value is None or value == "":
        return None

    return value


def parse_integer(value, field_name):
    if value is None or value.strip() == "":
        return None

    try:
        return int(value.strip())
    except ValueError as error:
        raise ValueError(
            f"Invalid integer in {field_name}: {value!r}"
        ) from error


def parse_decimal(value, field_name):
    if value is None or value.strip() == "":
        return None

    try:
        result = Decimal(value.strip())
    except InvalidOperation as error:
        raise ValueError(
            f"Invalid decimal in {field_name}: {value!r}"
        ) from error

    if not result.is_finite():
        raise ValueError(
            f"Non-finite decimal in {field_name}: {value!r}"
        )

    if result != result.quantize(Decimal("0.01")):
        raise ValueError(
            f"More than two decimal places in {field_name}: {value!r}"
        )

    return result


def parse_timestamp(value, field_name):
    if value is None or value.strip() == "":
        return None

    try:
        result = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )
    except ValueError as error:
        raise ValueError(
            f"Invalid timestamp in {field_name}: {value!r}"
        ) from error

    if result.tzinfo is not None:
        raise ValueError(
            f"Timezone-aware value found in {field_name}: {value!r}. "
            "The Bronze column is TIMESTAMP without time zone."
        )

    return result


def parse_boolean(value, field_name):
    if value is None or value.strip() == "":
        return None

    normalized = value.strip().lower()

    if normalized in ("true", "1", "yes"):
        return True

    if normalized in ("false", "0", "no"):
        return False

    raise ValueError(
        f"Invalid boolean in {field_name}: {value!r}"
    )


# ---------------------------------------------------------
# CSV VALIDATION AND READING
# ---------------------------------------------------------

def read_and_validate_batch(batch_id):
    batch_number = batch_id[-2:]

    source_filename = f"batch_{batch_number}.csv"

    csv_path = (
        OUTPUT_DIR / f"transactions_{batch_id}.csv"
    )

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Extracted batch file not found: {csv_path}"
        )

    records = []
    order_ids = set()

    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames != EXPECTED_HEADERS:
            raise ValueError(
                "CSV header mismatch.\n"
                f"Expected: {EXPECTED_HEADERS}\n"
                f"Found: {reader.fieldnames}"
            )

        for line_number, row in enumerate(reader, start=2):

            if None in row:
                raise ValueError(
                    f"Unexpected extra columns at CSV line "
                    f"{line_number}."
                )

            order_id = parse_integer(
                row["order_id"],
                "order_id"
            )

            if order_id is None:
                raise ValueError(
                    f"Missing order_id at line {line_number}."
                )

            if order_id in order_ids:
                raise ValueError(
                    f"Duplicate order_id found: {order_id}"
                )

            order_ids.add(order_id)

            if row["batch_id"] != batch_id:
                raise ValueError(
                    f"Incorrect batch_id at line {line_number}: "
                    f"{row['batch_id']!r}"
                )

            if row["source_filename"] != source_filename:
                raise ValueError(
                    f"Incorrect source_filename at line "
                    f"{line_number}: {row['source_filename']!r}"
                )

            record = (
                parse_timestamp(row["created_at"], "created_at"),
                order_id,
                parse_timestamp(row["processed_at"], "processed_at"),
                nullable_text(row["order_type"]),
                parse_integer(row["user_id"], "user_id"),
                nullable_text(row["ip_country"]),
                nullable_text(row["currency"]),
                parse_decimal(row["amount"], "amount"),
                nullable_text(row["payment_method"]),
                nullable_text(row["order_payment_type"]),
                nullable_text(row["bin_country"]),
                parse_integer(row["bank_id"], "bank_id"),
                nullable_text(row["psp_id"]),
                parse_boolean(row["has_refund"], "has_refund"),
                nullable_text(row["refunded_amount"]),
                parse_boolean(row["is_secured"], "is_secured"),
                nullable_text(row["status"]),
                nullable_text(row["error_code"]),
                batch_id,
                source_filename,
            )

            records.append(record)

    if len(records) != EXPECTED_RECORDS:
        raise ValueError(
            f"Expected {EXPECTED_RECORDS:,} records, "
            f"found {len(records):,}."
        )

    if len(order_ids) != EXPECTED_RECORDS:
        raise ValueError(
            "Unique order_id validation failed."
        )

    return records, order_ids, source_filename


# ---------------------------------------------------------
# CREATE LOAD TRACKING RECORD
# ---------------------------------------------------------

def create_load_record(
    connection,
    batch_id,
    source_filename
):
    with connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                INSERT INTO bronze.load_metadata (
                    batch_id,
                    source_filename,
                    expected_records,
                    records_received,
                    records_inserted,
                    records_rejected,
                    status
                )
                VALUES (%s, %s, %s, %s, 0, 0, 'running')
                RETURNING load_id;
            """, (
                batch_id,
                source_filename,
                EXPECTED_RECORDS,
                EXPECTED_RECORDS,
            ))

            load_id = cursor.fetchone()[0]

            cursor.execute("""
                INSERT INTO control.batch_tracking (
                    batch_id,
                    source_filename,
                    expected_records,
                    status,
                    latest_load_id,
                    started_at,
                    completed_at,
                    error_message
                )
                VALUES (
                    %s, %s, %s, 'running',
                    %s, CURRENT_TIMESTAMP, NULL, NULL
                )
                ON CONFLICT (batch_id)
                DO UPDATE SET
                    source_filename = EXCLUDED.source_filename,
                    expected_records = EXCLUDED.expected_records,
                    status = 'running',
                    latest_load_id = EXCLUDED.latest_load_id,
                    started_at = CURRENT_TIMESTAMP,
                    completed_at = NULL,
                    error_message = NULL,
                    updated_at = CURRENT_TIMESTAMP;
            """, (
                batch_id,
                source_filename,
                EXPECTED_RECORDS,
                load_id,
            ))

    return load_id


# ---------------------------------------------------------
# LOAD BRONZE TRANSACTIONS
# ---------------------------------------------------------

def load_bronze_transactions(
    connection,
    records,
    order_ids,
    batch_id,
    source_filename,
    load_id
):
    with connection:
        with connection.cursor() as cursor:

            # Detect order IDs already assigned to another batch.
            cursor.execute("""
                SELECT order_id, batch_id, source_filename
                FROM bronze.transactions_raw
                WHERE order_id = ANY(%s)
                  AND (
                      batch_id <> %s
                      OR source_filename <> %s
                  )
                LIMIT 10;
            """, (
                list(order_ids),
                batch_id,
                source_filename,
            ))

            conflicts = cursor.fetchall()

            if conflicts:
                raise ValueError(
                    "Existing order_id conflicts detected. "
                    f"Examples: {conflicts}"
                )

            # Count records already loaded for this batch.
            cursor.execute("""
                SELECT COUNT(*)
                FROM bronze.transactions_raw
                WHERE order_id = ANY(%s)
                  AND batch_id = %s
                  AND source_filename = %s;
            """, (
                list(order_ids),
                batch_id,
                source_filename,
            ))

            existing_count = cursor.fetchone()[0]

            # Insert new rows and refresh existing rows only
            # when their batch metadata matches.
            update_columns = [
                column for column in EXPECTED_HEADERS
                if column != "order_id"
            ]

            update_clause = ", ".join(
                f"{column} = EXCLUDED.{column}"
                for column in update_columns
            )

            insert_sql = f"""
                INSERT INTO bronze.transactions_raw (
                    {INSERT_COLUMNS}
                )
                VALUES %s
                ON CONFLICT (order_id)
                DO UPDATE SET
                    {update_clause}
                WHERE
                    bronze.transactions_raw.batch_id =
                        EXCLUDED.batch_id
                    AND bronze.transactions_raw.source_filename =
                        EXCLUDED.source_filename;
            """

            execute_values(
                cursor,
                insert_sql,
                records,
                page_size=1000,
            )

            # Verify all incoming IDs exist under this batch.
            cursor.execute("""
                SELECT COUNT(*)
                FROM bronze.transactions_raw
                WHERE order_id = ANY(%s)
                  AND batch_id = %s
                  AND source_filename = %s;
            """, (
                list(order_ids),
                batch_id,
                source_filename,
            ))

            verified_count = cursor.fetchone()[0]

            if verified_count != EXPECTED_RECORDS:
                raise RuntimeError(
                    "Bronze verification failed. "
                    f"Expected {EXPECTED_RECORDS:,}, "
                    f"found {verified_count:,}."
                )

            records_inserted = (
                EXPECTED_RECORDS - existing_count
            )

            # Mark the load as completed in the SAME transaction.
            cursor.execute("""
                UPDATE bronze.load_metadata
                SET
                    records_received = %s,
                    records_inserted = %s,
                    records_rejected = 0,
                    status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = NULL
                WHERE load_id = %s
                  AND status = 'running';
            """, (
                EXPECTED_RECORDS,
                records_inserted,
                load_id,
            ))

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Could not mark load_metadata as completed. "
                    f"Load ID: {load_id}"
                )

            # Update batch tracking in the SAME transaction.
            cursor.execute("""
                UPDATE control.batch_tracking
                SET
                    records_loaded = %s,
                    status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE batch_id = %s
                  AND latest_load_id = %s
                  AND status = 'running';
            """, (
                EXPECTED_RECORDS,
                batch_id,
                load_id,
            ))

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Could not mark batch_tracking as completed. "
                    f"Batch: {batch_id}, Load ID: {load_id}"
                )

    return records_inserted

# ---------------------------------------------------------
# COMPLETE LOAD TRACKING
# ---------------------------------------------------------

def mark_load_completed(
    connection,
    load_id,
    batch_id,
    records_inserted
):
    with connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                UPDATE bronze.load_metadata
                SET
                    records_received = %s,
                    records_inserted = %s,
                    records_rejected = 0,
                    status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = NULL
                WHERE load_id = %s;
            """, (
                EXPECTED_RECORDS,
                records_inserted,
                load_id,
            ))

            cursor.execute("""
                UPDATE control.batch_tracking
                SET
                    records_loaded = %s,
                    status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE batch_id = %s;
            """, (
                EXPECTED_RECORDS,
                batch_id,
            ))


# ---------------------------------------------------------
# HANDLE FAILED LOAD
# ---------------------------------------------------------

def mark_load_failed(
    connection,
    load_id,
    batch_id,
    error_message
):
    if load_id is None:
        return

    message = str(error_message)[:10000]

    with connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                UPDATE bronze.load_metadata
                SET
                    records_received = %s,
                    records_inserted = 0,
                    status = 'failed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = %s
                WHERE load_id = %s;
            """, (
                EXPECTED_RECORDS,
                message,
                load_id,
            ))

            cursor.execute("""
                UPDATE control.batch_tracking
                SET
                    status = 'failed',
                    error_message = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE batch_id = %s;
            """, (
                message,
                batch_id,
            ))


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Load an extracted transaction batch into Bronze."
    )

    parser.add_argument(
        "--batch-id",
        required=True,
        help="Batch identifier, e.g. BATCH_01"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate the CSV without writing to PostgreSQL."
    )

    args = parser.parse_args()

    batch_id = args.batch_id.upper()

    if not re.fullmatch(r"BATCH_\d{2}", batch_id):
        parser.error(
            "Invalid batch ID. Expected format: BATCH_01"
        )

    print(f"Starting Bronze load for {batch_id}")

    connection = None
    load_id = None

    try:
        records, order_ids, source_filename = (
            read_and_validate_batch(batch_id)
        )

        print("\nINPUT VALIDATION")
        print(f"[PASS] Records: {len(records):,}")
        print(f"[PASS] Unique order IDs: {len(order_ids):,}")
        print(f"[PASS] Batch ID: {batch_id}")
        print(f"[PASS] Source filename: {source_filename}")
        print("[PASS] CSV headers and data types validated.")

        if args.dry_run:
            print("\nDRY RUN COMPLETED.")
            print("No database records were inserted.")
            return

        connection = psycopg2.connect(
            **get_database_config()
        )

        print("\n[PASS] PostgreSQL connection established.")

        load_id = create_load_record(
            connection,
            batch_id,
            source_filename,
        )

        print(f"[PASS] Load tracking record created: {load_id}")

        records_inserted = load_bronze_transactions(
            connection,
            records,
            order_ids,
            batch_id,
            source_filename,
            load_id,
        )

        print("\nBRONZE LOAD COMPLETED")
        print(f"Batch: {batch_id}")
        print(f"Records received: {len(records):,}")
        print(f"New records inserted: {records_inserted:,}")
        print(
            f"Existing records refreshed: "
            f"{len(records) - records_inserted:,}"
        )
        print(f"Load ID: {load_id}")

    except Exception as error:

        print(
            f"\n[FAIL] {type(error).__name__}: {error}"
        )

        if connection is not None and load_id is not None:
            try:
                mark_load_failed(
                    connection,
                    load_id,
                    batch_id,
                    error,
                )
                print("[PASS] Failed load recorded in tracking tables.")

            except Exception as tracking_error:
                print(
                    "[FAIL] Could not update failure tracking: "
                    f"{tracking_error}"
                )

        sys.exit(1)

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()