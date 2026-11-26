
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Control
-- Script: 02_create_etl_execution_log.sql
-- Purpose: Track ETL pipeline execution history
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE TABLE IF NOT EXISTS control.etl_execution_log (

    -- Unique execution identifier
    execution_id        BIGINT GENERATED ALWAYS AS IDENTITY
                        PRIMARY KEY,

    -- Airflow execution information
    dag_id              VARCHAR(250),
    dag_run_id          VARCHAR(250),

    -- Batch information
    batch_id            VARCHAR(10)
                        REFERENCES control.batch_tracking(batch_id),

    -- Pipeline information
    pipeline_name       VARCHAR(150) NOT NULL,
    execution_status    VARCHAR(20) NOT NULL DEFAULT 'running',

    -- Execution timestamps
    started_at          TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,
    completed_at        TIMESTAMPTZ,

    -- Execution duration in seconds
    duration_seconds    NUMERIC(12,3),

    -- Error information
    error_message       TEXT,

    -- Audit timestamp
    created_at          TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,

    -- Data integrity constraints
    CONSTRAINT chk_etl_execution_status
        CHECK (execution_status IN (
            'running',
            'success',
            'failed'
        )),

    CONSTRAINT chk_etl_duration
        CHECK (duration_seconds IS NULL OR duration_seconds >= 0)

);

-- Index for filtering executions by batch
CREATE INDEX IF NOT EXISTS idx_etl_execution_batch
    ON control.etl_execution_log(batch_id);

-- Index for filtering executions by status
CREATE INDEX IF NOT EXISTS idx_etl_execution_status
    ON control.etl_execution_log(execution_status);

-- Table documentation
COMMENT ON TABLE control.etl_execution_log IS
'Historical log of ETL pipeline executions, including Airflow run information.';

COMMENT ON COLUMN control.etl_execution_log.dag_run_id IS
'Airflow DAG run identifier associated with the pipeline execution.';

COMMENT ON COLUMN control.etl_execution_log.duration_seconds IS
'Total pipeline execution duration in seconds.';