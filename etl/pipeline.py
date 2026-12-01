
"""Orchestrate one transaction batch through Bronze, Silver and Gold."""

import argparse
import sys

import psycopg2

from etl.config import (
    EXPECTED_RECORDS_PER_BATCH,
    validate_batch_id,
)
from etl.database import get_connection, get_database_config
from etl.execution_tracker import (
    start_execution,
    finish_execution,
)
from etl.gold_loader import (
    load_dimensions,
    load_fact_transactions,
)

from ingestion import google_sheets_extractor as extractor
from ingestion import postgres_bronze_loader as bronze


def extract_batch_from_sheets(batch_id: str):
    """Extract and reconcile one completed Google Sheets batch."""

    config = extractor.get_configuration()

    service = extractor.create_sheets_service(
        config["credentials_path"]
    )

    extractor.read_control_batch(
        service,
        config,
        batch_id,
    )

    rows = extractor.extract_batch(
        service,
        config,
        batch_id,
    )

    rows = extractor.reconcile_with_source(
        batch_id,
        rows,
    )

    if len(rows) != EXPECTED_RECORDS_PER_BATCH:
        raise ValueError(
            f"Expected {EXPECTED_RECORDS_PER_BATCH:,} extracted rows, "
            f"received {len(rows):,}."
        )

    output_path = extractor.save_csv(
        batch_id,
        rows,
        overwrite=True,
    )

    print(f"[PASS] Extraction completed: {output_path}")

    return output_path


def load_bronze(batch_id: str):
    """Validate and load one extracted batch into Bronze."""

    records, order_ids, source_filename = (
        bronze.read_and_validate_batch(batch_id)
    )

    print(f"[PASS] Bronze input records: {len(records):,}")
    print(f"[PASS] Unique order IDs: {len(order_ids):,}")

    if len(records) != EXPECTED_RECORDS_PER_BATCH:
        raise ValueError(
            "Bronze input record count does not match expectation."
        )

    connection = psycopg2.connect(
        **get_database_config()
    )

    load_id = None
    bronze_completed = False

    try:
        load_id = bronze.create_load_record(
            connection,
            batch_id,
            source_filename,
        )

        print(f"[PASS] Bronze load ID: {load_id}")

        records_inserted = bronze.load_bronze_transactions(
            connection,
            records,
            order_ids,
            batch_id,
            source_filename,
            load_id,
        )

        bronze_completed = True

        print("[PASS] Bronze load completed.")
        print(f"New records inserted: {records_inserted:,}")
        print(
            "Existing records refreshed: "
            f"{len(records) - records_inserted:,}"
        )

        return load_id

    except Exception as error:

        if load_id is not None and not bronze_completed:
            try:
                bronze.mark_load_failed(
                    connection,
                    load_id,
                    batch_id,
                    error,
                )
                print("[PASS] Bronze failure recorded.")

            except Exception as tracking_error:
                print(
                    "[FAIL] Could not record Bronze failure: "
                    f"{tracking_error}"
                )

        raise

    finally:
        connection.close()


def transform_silver(batch_id: str, execution_id: int):
    """Run the Silver transformation procedure."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CALL silver.transform_transactions_batch(
                    %s,
                    %s
                );
                """,
                (batch_id, execution_id),
            )

    print("[PASS] Silver transformation completed.")


def run_batch_etl(
    batch_id: str,
    dag_id: str | None = None,
    dag_run_id: str | None = None,
):
    """Execute the complete ETL workflow for one batch."""

    batch_id = validate_batch_id(batch_id)

    print("=" * 60)
    print(f"TRANSACTION ETL PIPELINE: {batch_id}")
    print("=" * 60)

    execution_id = start_execution(
        batch_id=batch_id,
        pipeline_name="transaction_etl",
        dag_id=dag_id,
        dag_run_id=dag_run_id,
    )

    try:
        # Stage 1: Extract and reconcile.
        print("\n=== STAGE 1: EXTRACTION ===")
        extract_batch_from_sheets(batch_id)

        # Stage 2: Bronze.
        print("\n=== STAGE 2: BRONZE ===")
        load_bronze(batch_id)

        # Stage 3: Silver.
        print("\n=== STAGE 3: SILVER ===")
        transform_silver(batch_id, execution_id)

        # Stage 4: Gold dimensions.
        print("\n=== STAGE 4: GOLD DIMENSIONS ===")
        load_dimensions()

        # Stage 5: Gold facts.
        print("\n=== STAGE 5: GOLD FACTS ===")
        load_fact_transactions(batch_id)

        # Mark success only after every stage succeeds.
        finish_execution(
            execution_id,
            "success",
        )

        print("\n" + "=" * 60)
        print(f"[PASS] PIPELINE COMPLETED: {batch_id}")
        print(f"Execution ID: {execution_id}")
        print("=" * 60)

        return execution_id

    except Exception as error:

        error_message = (
            f"{type(error).__name__}: {error}"
        )[:10000]

        print("\n" + "=" * 60)
        print(f"[FAIL] PIPELINE FAILED: {batch_id}")
        print(error_message)
        print("=" * 60)

        try:
            finish_execution(
                execution_id,
                "failed",
                error_message=error_message,
            )
            print("[PASS] Failed execution recorded.")

        except Exception as tracking_error:
            print(
                "[FAIL] Could not update execution tracker: "
                f"{tracking_error}"
            )

        raise


def main():
    parser = argparse.ArgumentParser(
        description="Run the complete transaction ETL pipeline."
    )

    parser.add_argument(
        "--batch-id",
        required=True,
        help="Batch ID, e.g. BATCH_01",
    )

    args = parser.parse_args()

    try:
        run_batch_etl(args.batch_id)

    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()