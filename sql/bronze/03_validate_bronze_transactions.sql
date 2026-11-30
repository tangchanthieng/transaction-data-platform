
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Layer: Bronze
-- Script: 03_validate_bronze_transactions.sql
-- Purpose: Validate Bronze transaction data quality
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

-- 1. Overall record integrity
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_ids,
    COUNT(*) FILTER (
        WHERE batch_id IS NULL
    ) AS missing_batch_ids,
    COUNT(*) FILTER (
        WHERE source_filename IS NULL
    ) AS missing_filenames
FROM bronze.transactions_raw;


-- 2. Batch-level record counts
SELECT
    batch_id,
    source_filename,
    COUNT(*) AS total_records,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    MIN(loaded_at) AS first_loaded_at,
    MAX(loaded_at) AS last_loaded_at
FROM bronze.transactions_raw
GROUP BY batch_id, source_filename
ORDER BY batch_id;


-- 3. Required transaction fields
SELECT
    COUNT(*) FILTER (
        WHERE created_at IS NULL
    ) AS missing_created_at,

    COUNT(*) FILTER (
        WHERE processed_at IS NULL
    ) AS missing_processed_at,

    COUNT(*) FILTER (
        WHERE amount IS NULL
    ) AS missing_amount,

    COUNT(*) FILTER (
        WHERE currency IS NULL OR BTRIM(currency) = ''
    ) AS missing_currency,

    COUNT(*) FILTER (
        WHERE has_refund IS NULL
    ) AS missing_refund_indicator,

    COUNT(*) FILTER (
        WHERE status IS NULL OR BTRIM(status) = ''
    ) AS missing_status
FROM bronze.transactions_raw;


-- 4. Timestamp integrity
SELECT
    COUNT(*) FILTER (
        WHERE processed_at < created_at
    ) AS negative_processing_duration,

    MIN(processed_at - created_at) AS minimum_processing_duration,
    MAX(processed_at - created_at) AS maximum_processing_duration,
    ROUND(
        AVG(EXTRACT(EPOCH FROM (processed_at - created_at)))::NUMERIC,
        3
    ) AS average_processing_seconds
FROM bronze.transactions_raw
WHERE created_at IS NOT NULL
  AND processed_at IS NOT NULL;


-- 5. Numeric integrity
SELECT
    COUNT(*) FILTER (
        WHERE amount < 0
    ) AS negative_amounts,

    COUNT(*) FILTER (
        WHERE refunded_amount IS NOT NULL
          AND BTRIM(refunded_amount) <> ''
          AND BTRIM(refunded_amount) !~ '^[0-9]+(\.[0-9]+)?$'
    ) AS invalid_refunded_amounts,

    COUNT(*) FILTER (
        WHERE refunded_amount IS NOT NULL
          AND BTRIM(refunded_amount) ~ '^[0-9]+(\.[0-9]+)?$'
          AND BTRIM(refunded_amount)::NUMERIC < 0
    ) AS negative_refunded_amounts,

    COUNT(*) FILTER (
        WHERE refunded_amount IS NOT NULL
          AND BTRIM(refunded_amount) ~ '^[0-9]+(\.[0-9]+)?$'
          AND BTRIM(refunded_amount)::NUMERIC > amount
    ) AS refunds_exceeding_amount
FROM bronze.transactions_raw;


-- 6. Refund indicator consistency
SELECT
    COUNT(*) FILTER (
        WHERE has_refund = TRUE
          AND (
              refunded_amount IS NULL
              OR BTRIM(refunded_amount) = ''
              OR (
                  BTRIM(refunded_amount) ~ '^[0-9]+(\.[0-9]+)?$'
                  AND BTRIM(refunded_amount)::NUMERIC = 0
              )
          )
    ) AS refund_true_without_positive_amount,

    COUNT(*) FILTER (
        WHERE has_refund = FALSE
          AND refunded_amount IS NOT NULL
          AND BTRIM(refunded_amount) ~ '^[0-9]+(\.[0-9]+)?$'
          AND BTRIM(refunded_amount)::NUMERIC > 0
    ) AS refund_false_with_positive_amount
FROM bronze.transactions_raw;


-- 7. Transaction status and error-code consistency
SELECT
    COUNT(*) FILTER (
        WHERE status = 'success'
          AND error_code IS NOT NULL
          AND BTRIM(error_code) <> ''
    ) AS successful_transactions_with_error_code,

    COUNT(*) FILTER (
        WHERE status = 'fail'
          AND (
              error_code IS NULL
              OR BTRIM(error_code) = ''
          )
    ) AS failed_transactions_without_error_code,

    COUNT(*) FILTER (
        WHERE status NOT IN ('success', 'fail')
           OR status IS NULL
    ) AS unexpected_status_values
FROM bronze.transactions_raw;


-- 8. Currency and country code integrity
SELECT
    COUNT(*) FILTER (
        WHERE currency IS NULL
           OR BTRIM(currency) = ''
           OR LENGTH(BTRIM(currency)) <> 3
    ) AS invalid_currency_codes,

    COUNT(*) FILTER (
        WHERE ip_country IS NULL
           OR BTRIM(ip_country) = ''
           OR LENGTH(BTRIM(ip_country)) <> 3
    ) AS invalid_ip_country_codes,

    COUNT(*) FILTER (
        WHERE bin_country IS NULL
           OR BTRIM(bin_country) = ''
           OR LENGTH(BTRIM(bin_country)) <> 3
    ) AS invalid_bin_country_codes
FROM bronze.transactions_raw;


-- 9. Load metadata reconciliation
SELECT
    lm.load_id,
    lm.batch_id,
    lm.expected_records,
    lm.records_received,
    lm.records_inserted,
    lm.records_rejected,
    lm.status,
    COUNT(br.order_id) AS current_bronze_records
FROM bronze.load_metadata lm
LEFT JOIN bronze.transactions_raw br
    ON br.batch_id = lm.batch_id
   AND br.source_filename = lm.source_filename
GROUP BY
    lm.load_id,
    lm.batch_id,
    lm.expected_records,
    lm.records_received,
    lm.records_inserted,
    lm.records_rejected,
    lm.status
ORDER BY lm.load_id;