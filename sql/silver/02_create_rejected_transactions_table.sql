
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Silver
-- Script: 02_create_rejected_transactions_table.sql
-- Purpose: Store rejected transaction records
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE TABLE IF NOT EXISTS silver.transactions_rejected (

    -- Unique rejection record
    rejection_id        BIGINT GENERATED ALWAYS AS IDENTITY
                        PRIMARY KEY,

    -- Original transaction reference
    order_id            BIGINT NOT NULL,

    -- Source information
    batch_id            VARCHAR(10) NOT NULL,
    source_filename     TEXT NOT NULL,

    -- Validation information
    rejection_reason    TEXT NOT NULL,
    rejected_at         TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,

    -- Transformation attempt information
    transformation_run_id BIGINT,

    -- Reference to original Bronze record
    CONSTRAINT fk_rejected_bronze_order
        FOREIGN KEY (order_id)
        REFERENCES bronze.transactions_raw(order_id)

);

-- Indexes for investigation and monitoring
CREATE INDEX IF NOT EXISTS idx_rejected_transactions_order_id
    ON silver.transactions_rejected(order_id);

CREATE INDEX IF NOT EXISTS idx_rejected_transactions_batch_id
    ON silver.transactions_rejected(batch_id);

CREATE INDEX IF NOT EXISTS idx_rejected_transactions_rejected_at
    ON silver.transactions_rejected(rejected_at);

-- Table documentation
COMMENT ON TABLE silver.transactions_rejected IS
'Quarantine table containing transactions rejected during Silver data-quality validation.';

COMMENT ON COLUMN silver.transactions_rejected.rejection_reason IS
'Explanation of the data-quality rule or validation condition that failed.';

COMMENT ON COLUMN silver.transactions_rejected.transformation_run_id IS
'Identifier of the transformation execution that rejected the transaction.';