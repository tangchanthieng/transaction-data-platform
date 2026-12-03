from datetime import timedelta

import pendulum

from airflow import DAG
from airflow.models.param import Param

from airflow.operators.python import (
    PythonOperator,
    get_current_context,
)

from etl.config import validate_batch_id
from etl.pipeline import run_batch_etl


def run_selected_batch(batch_id: str) -> None:
    validated_batch_id = validate_batch_id(batch_id)

    context = get_current_context()

    dag_id = context["dag"].dag_id
    dag_run_id = context["dag_run"].run_id

    print(f"Starting transaction ETL for {validated_batch_id}")
    print(f"Airflow DAG ID: {dag_id}")
    print(f"Airflow DAG Run ID: {dag_run_id}")

    run_batch_etl(
        batch_id=validated_batch_id,
        dag_id=dag_id,
        dag_run_id=dag_run_id,
    )

    print(f"Transaction ETL completed for {validated_batch_id}")


with DAG(
    dag_id="transaction_batch_etl",
    description="Manually orchestrated transaction ETL pipeline",
    start_date=pendulum.datetime(2026, 12, 1, tz="Australia/Melbourne"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "data-engineering",
        "retries": 0,
    },
    params={
        "batch_id": Param(
            "BATCH_01",
            type="string",
            enum=["BATCH_01", "BATCH_02", "BATCH_03"],
            description="Select the transaction batch to process",
        )
    },
    tags=["transactions", "etl", "medallion"],
) as dag:

    run_transaction_etl = PythonOperator(
        task_id="run_transaction_etl",
        python_callable=run_selected_batch,
        op_kwargs={
            "batch_id": "{{ params.batch_id }}"
        },
    )
