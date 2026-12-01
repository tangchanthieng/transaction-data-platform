
"""Manage ETL execution records in the warehouse control schema."""

# from datetime import datetime, timezone

from etl.database import get_connection


def start_execution(
    batch_id: str,
    pipeline_name: str = "transaction_etl",
    dag_id: str | None = None,
    dag_run_id: str | None = None,
) -> int:
    """Create a running execution record and return its ID."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO control.etl_execution_log (
                    dag_id,
                    dag_run_id,
                    batch_id,
                    pipeline_name,
                    execution_status,
                    started_at
                )
                VALUES (%s, %s, %s, %s, 'running', CURRENT_TIMESTAMP)
                RETURNING execution_id;
                """,
                (
                    dag_id,
                    dag_run_id,
                    batch_id,
                    pipeline_name,
                ),
            )

            execution_id = cursor.fetchone()[0]

    print(
        f"[PASS] ETL execution started. "
        f"Execution ID: {execution_id}"
    )

    return execution_id


def finish_execution(
    execution_id: int,
    status: str,
    error_message: str | None = None,
) -> None:
    """Finish an execution and calculate its duration."""

    if status not in {"success", "failed"}:
        raise ValueError(
            "Execution status must be 'success' or 'failed'."
        )

    if status == "success" and error_message:
        raise ValueError(
            "A successful execution cannot have an error message."
        )

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE control.etl_execution_log
                SET
                    execution_status = %s,
                    completed_at = CURRENT_TIMESTAMP,
                    duration_seconds = ROUND(
                        EXTRACT(
                            EPOCH FROM (
                                CURRENT_TIMESTAMP - started_at
                            )
                        )::NUMERIC,
                        3
                    ),
                    error_message = %s
                WHERE execution_id = %s
                  AND execution_status = 'running';
                """,
                (
                    status,
                    error_message,
                    execution_id,
                ),
            )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Could not finish execution. "
                    f"Execution ID {execution_id} may not exist "
                    "or may no longer be running."
                )

    print(
        f"[PASS] ETL execution {execution_id} "
        f"marked as {status}."
    )