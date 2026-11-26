
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Silver
-- Script: 01_create_transactions_table.sql
-- Purpose: Create cleaned transaction storage table
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE TABLE IF NOT EXISTS silver.transactions (

    -- Source transaction fields
    order_id            BIGINT PRIMARY KEY,
    created_at          TIMESTAMP,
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
    refunded_amount     NUMERIC(18,2),
    is_secured          BOOLEAN,
    status              VARCHAR(30),
    error_code          VARCHAR(50),

    -- Data lineage
    batch_id            VARCHAR(10) NOT NULL,
    source_filename     TEXT NOT NULL,
    bronze_loaded_at    TIMESTAMPTZ,

    -- Transformation audit
    transformed_at      TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,

    -- Referential integrity
    CONSTRAINT fk_silver_bronze_order
        FOREIGN KEY (order_id)
        REFERENCES bronze.transactions_raw(order_id)

);

-- Indexes for common analytical filters
CREATE INDEX IF NOT EXISTS idx_silver_transactions_created_at
    ON silver.transactions(created_at);

CREATE INDEX IF NOT EXISTS idx_silver_transactions_user_id
    ON silver.transactions(user_id);

CREATE INDEX IF NOT EXISTS idx_silver_transactions_batch_id
    ON silver.transactions(batch_id);

CREATE INDEX IF NOT EXISTS idx_silver_transactions_status
    ON silver.transactions(status);

-- Table documentation
COMMENT ON TABLE silver.transactions IS
'Cleaned, standardised and validated transaction records.';

COMMENT ON COLUMN silver.transactions.refunded_amount IS
'Standardised refunded amount rounded to two decimal places.';

COMMENT ON COLUMN silver.transactions.transformed_at IS
'Timestamp when the transaction was last transformed into Silver.';