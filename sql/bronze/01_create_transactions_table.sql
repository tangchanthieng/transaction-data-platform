
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Bronze
-- Script: 01_create_transactions_table.sql
-- Purpose: Create raw transaction storage table
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE TABLE IF NOT EXISTS bronze.transactions_raw (

    -- Source transaction fields
    created_at          TIMESTAMP,
    order_id            BIGINT PRIMARY KEY,
    processed_at        TIMESTAMP,
    order_type          VARCHAR(50),
    user_id             BIGINT,
    ip_country          VARCHAR(3),
    currency            VARCHAR(3),
    amount              NUMERIC(18,2),
    payment_method      VARCHAR(50),
    order_payment_type  VARCHAR(50),
    bin_country         VARCHAR(3),
    bank_id             INTEGER,
    psp_id              VARCHAR(50),
    has_refund          BOOLEAN,
    refunded_amount     TEXT,
    is_secured          BOOLEAN,
    status              VARCHAR(30),
    error_code          VARCHAR(50),

    -- Ingestion metadata
    batch_id            VARCHAR(10) NOT NULL,
    source_filename     TEXT NOT NULL,
    loaded_at           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

);

-- Table documentation
COMMENT ON TABLE bronze.transactions_raw IS
'Raw transaction records ingested from source CSV batches.';

COMMENT ON COLUMN bronze.transactions_raw.refunded_amount IS
'Original source value preserved as TEXT to retain floating-point representation artefacts.';

COMMENT ON COLUMN bronze.transactions_raw.batch_id IS
'Identifier of the source batch used for ingestion.';

COMMENT ON COLUMN bronze.transactions_raw.source_filename IS
'Original CSV filename associated with the transaction.';

COMMENT ON COLUMN bronze.transactions_raw.loaded_at IS
'Timestamp when the record was loaded into the Bronze layer.';