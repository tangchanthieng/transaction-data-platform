
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Control
-- Script: 01_create_batch_tracking.sql
-- Purpose: Track the latest processing status of each batch
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE TABLE IF NOT EXISTS control.batch_tracking (

    -- One record per source batch
    batch_id            VARCHAR(10) PRIMARY KEY,

    -- Source batch information
    source_filename     TEXT NOT NULL,
    expected_records    BIGINT NOT NULL,

    -- Latest warehouse processing information
    records_loaded      BIGINT NOT NULL DEFAULT 0,
    status              VARCHAR(20) NOT NULL DEFAULT 'pending',

    -- Link to the latest ingestion attempt
    latest_load_id      BIGINT
                        REFERENCES bronze.load_metadata(load_id),

    -- Processing timestamps
    started_at          TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ,

    -- Error information
    error_message       TEXT,

    -- Audit timestamps
    created_at          TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,

    -- Data integrity constraints
    CONSTRAINT chk_batch_tracking_status
        CHECK (status IN (
            'pending',
            'running',
            'completed',
            'failed'
        )),

    CONSTRAINT chk_batch_expected_records
        CHECK (expected_records >= 0),

    CONSTRAINT chk_batch_records_loaded
        CHECK (records_loaded >= 0)

);

-- Index for filtering batches by processing status
CREATE INDEX IF NOT EXISTS idx_batch_tracking_status
    ON control.batch_tracking(status);

-- Table documentation
COMMENT ON TABLE control.batch_tracking IS
'Maintains the latest warehouse processing status for each source batch.';

COMMENT ON COLUMN control.batch_tracking.latest_load_id IS
'References the latest ingestion attempt recorded in bronze.load_metadata.';

COMMENT ON COLUMN control.batch_tracking.records_loaded IS
'Number of records currently loaded into the Bronze transaction table for this batch.';