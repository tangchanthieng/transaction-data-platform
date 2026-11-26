
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Bronze
-- Script: 02_create_load_metadata_table.sql
-- Purpose: Track Bronze batch ingestion attempts
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE TABLE IF NOT EXISTS bronze.load_metadata (

    -- Unique identifier for each ingestion attempt
    load_id             BIGINT GENERATED ALWAYS AS IDENTITY
                        PRIMARY KEY,

    -- Source batch information
    batch_id            VARCHAR(10) NOT NULL,
    source_filename     TEXT NOT NULL,

    -- Record counts
    expected_records    BIGINT NOT NULL,
    records_received    BIGINT NOT NULL DEFAULT 0,
    records_inserted    BIGINT NOT NULL DEFAULT 0,
    records_rejected    BIGINT NOT NULL DEFAULT 0,

    -- Execution status
    status              VARCHAR(20) NOT NULL
                        DEFAULT 'running',

    -- Execution timestamps
    started_at          TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,
    completed_at        TIMESTAMPTZ,

    -- Error information
    error_message       TEXT,

    -- Data integrity constraints
    CONSTRAINT chk_load_status
        CHECK (status IN (
            'running',
            'completed',
            'failed'
        )),

    CONSTRAINT chk_expected_records
        CHECK (expected_records >= 0),

    CONSTRAINT chk_records_received
        CHECK (records_received >= 0),

    CONSTRAINT chk_records_inserted
        CHECK (records_inserted >= 0),

    CONSTRAINT chk_records_rejected
        CHECK (records_rejected >= 0)

);

-- Table documentation
COMMENT ON TABLE bronze.load_metadata IS
'Historical record of batch ingestion attempts into the Bronze layer.';

COMMENT ON COLUMN bronze.load_metadata.load_id IS
'Unique identifier for each ingestion attempt.';

COMMENT ON COLUMN bronze.load_metadata.batch_id IS
'Identifier of the source batch being processed.';

COMMENT ON COLUMN bronze.load_metadata.status IS
'Ingestion attempt status: running, completed, or failed.';