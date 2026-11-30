
-- ============================================================
-- Silver transformation procedure
-- Purpose: Validate and transform one Bronze batch into Silver.
-- Execution tracking is managed by Airflow.
-- Refund excess is retained and flagged, not rejected.
-- ============================================================

CREATE OR REPLACE PROCEDURE silver.transform_transactions_batch(
    IN p_batch_id VARCHAR(10),
    IN p_execution_id BIGINT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bronze_count BIGINT;
    v_valid_count BIGINT;
    v_rejected_count BIGINT;
    v_silver_affected BIGINT;
    v_rejections_inserted BIGINT;
BEGIN

    -- 1. Validate procedure parameters.

    IF p_batch_id IS NULL OR BTRIM(p_batch_id) = '' THEN
        RAISE EXCEPTION 'Batch ID cannot be empty.';
    END IF;

    IF p_execution_id IS NULL THEN
        RAISE EXCEPTION 'Execution ID cannot be NULL.';
    END IF;

    -- 2. Confirm that Airflow created a running execution
    --    record for this exact batch.

    PERFORM 1
    FROM control.etl_execution_log
    WHERE execution_id = p_execution_id
      AND batch_id = p_batch_id
      AND execution_status = 'running';

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'No running ETL execution found for batch % and execution ID %.',
            p_batch_id,
            p_execution_id;
    END IF;

    -- 3. Confirm that the requested Bronze batch exists.

    SELECT COUNT(*)
    INTO v_bronze_count
    FROM bronze.transactions_raw
    WHERE batch_id = p_batch_id;

    IF v_bronze_count = 0 THEN
        RAISE EXCEPTION
            'No Bronze records found for batch %.',
            p_batch_id;
    END IF;

    -- 4. Create a temporary validation dataset.

    DROP TABLE IF EXISTS pg_temp.silver_batch_validation;

    CREATE TEMP TABLE silver_batch_validation
    ON COMMIT DROP
    AS
    WITH parsed AS (
        SELECT
            b.*,

            CASE
                WHEN NULLIF(BTRIM(b.refunded_amount), '') IS NULL
                    THEN NULL

                WHEN BTRIM(b.refunded_amount)
                    ~ '^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)$'
                    THEN BTRIM(b.refunded_amount)::NUMERIC

                ELSE NULL
            END AS parsed_refunded_amount

        FROM bronze.transactions_raw b
        WHERE b.batch_id = p_batch_id
    ),

    validated AS (
        SELECT
            p.*,

            ARRAY_REMOVE(
                ARRAY[
                    CASE
                        WHEN p.order_id IS NULL
                        THEN 'missing_order_id'
                    END,

                    CASE
                        WHEN p.created_at IS NULL
                        THEN 'missing_created_at'
                    END,

                    CASE
                        WHEN p.processed_at IS NULL
                        THEN 'missing_processed_at'
                    END,

                    CASE
                        WHEN p.processed_at < p.created_at
                        THEN 'processed_at_precedes_created_at'
                    END,

                    CASE
                        WHEN p.amount IS NULL
                        THEN 'missing_amount'
                    END,

                    CASE
                        WHEN p.amount < 0
                        THEN 'negative_amount'
                    END,

                    CASE
                        WHEN NULLIF(BTRIM(p.refunded_amount), '') IS NOT NULL
                         AND p.refunded_amount !~
                            '^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)$'
                        THEN 'invalid_refunded_amount'
                    END,

                    CASE
                        WHEN p.parsed_refunded_amount < 0
                        THEN 'negative_refunded_amount'
                    END,

                    CASE
                        WHEN p.has_refund IS NULL
                        THEN 'missing_refund_indicator'
                    END,

                    CASE
                        WHEN p.has_refund IS TRUE
                         AND COALESCE(p.parsed_refunded_amount, 0) <= 0
                        THEN 'refund_indicator_amount_mismatch'
                    END,

                    CASE
                        WHEN p.has_refund IS FALSE
                         AND COALESCE(p.parsed_refunded_amount, 0) > 0
                        THEN 'refund_indicator_amount_mismatch'
                    END,

                    CASE
                        WHEN p.currency IS NULL
                          OR LENGTH(BTRIM(p.currency)) <> 3
                        THEN 'invalid_currency_code_length'
                    END,

                    CASE
                        WHEN NULLIF(BTRIM(p.status), '') IS NULL
                        THEN 'missing_status'
                    END
                ],
                NULL
            ) AS validation_errors

        FROM parsed p
    )

    SELECT
        v.*,
        ARRAY_TO_STRING(v.validation_errors, '; ')
            AS rejection_reason
    FROM validated v;

    -- 5. Count valid and rejected records.

    SELECT
        COUNT(*) FILTER (
            WHERE CARDINALITY(validation_errors) = 0
        ),
        COUNT(*) FILTER (
            WHERE CARDINALITY(validation_errors) > 0
        )
    INTO
        v_valid_count,
        v_rejected_count
    FROM silver_batch_validation;

    -- 6. Insert valid records into Silver.
    --    Refund excess is retained and flagged.
    --    ON CONFLICT makes retries safe for existing order IDs.

    INSERT INTO silver.transactions (
        order_id,
        created_at,
        processed_at,
        order_type,
        user_id,
        ip_country,
        currency,
        amount,
        payment_method,
        order_payment_type,
        bin_country,
        bank_id,
        psp_id,
        has_refund,
        refunded_amount,
        refund_exceeds_amount,
        is_secured,
        status,
        error_code,
        batch_id,
        source_filename,
        bronze_loaded_at,
        transformed_at
    )
    SELECT
        order_id,
        created_at,
        processed_at,
        NULLIF(BTRIM(order_type), ''),
        user_id,
        UPPER(NULLIF(BTRIM(ip_country), '')),
        UPPER(NULLIF(BTRIM(currency), '')),
        amount,
        LOWER(NULLIF(BTRIM(payment_method), '')),
        NULLIF(BTRIM(order_payment_type), ''),
        UPPER(NULLIF(BTRIM(bin_country), '')),
        bank_id,
        LOWER(NULLIF(BTRIM(psp_id), '')),
        has_refund,
        ROUND(parsed_refunded_amount, 2),
        COALESCE(parsed_refunded_amount > amount, FALSE),
        is_secured,
        LOWER(NULLIF(BTRIM(status), '')),
        NULLIF(BTRIM(error_code), ''),
        batch_id,
        source_filename,
        loaded_at,
        CURRENT_TIMESTAMP
    FROM silver_batch_validation
    WHERE CARDINALITY(validation_errors) = 0

    ON CONFLICT (order_id)
    DO UPDATE SET
        created_at = EXCLUDED.created_at,
        processed_at = EXCLUDED.processed_at,
        order_type = EXCLUDED.order_type,
        user_id = EXCLUDED.user_id,
        ip_country = EXCLUDED.ip_country,
        currency = EXCLUDED.currency,
        amount = EXCLUDED.amount,
        payment_method = EXCLUDED.payment_method,
        order_payment_type = EXCLUDED.order_payment_type,
        bin_country = EXCLUDED.bin_country,
        bank_id = EXCLUDED.bank_id,
        psp_id = EXCLUDED.psp_id,
        has_refund = EXCLUDED.has_refund,
        refunded_amount = EXCLUDED.refunded_amount,
        refund_exceeds_amount = EXCLUDED.refund_exceeds_amount,
        is_secured = EXCLUDED.is_secured,
        status = EXCLUDED.status,
        error_code = EXCLUDED.error_code,
        batch_id = EXCLUDED.batch_id,
        source_filename = EXCLUDED.source_filename,
        bronze_loaded_at = EXCLUDED.bronze_loaded_at,
        transformed_at = CURRENT_TIMESTAMP;

    GET DIAGNOSTICS v_silver_affected = ROW_COUNT;

    -- 7. Insert rejected records.
    --    One rejection per order ID per transformation execution.
    --    Existing rejection history is retained.

    INSERT INTO silver.transactions_rejected (
        order_id,
        batch_id,
        source_filename,
        rejection_reason,
        transformation_run_id
    )
    SELECT
        v.order_id,
        v.batch_id,
        v.source_filename,
        v.rejection_reason,
        p_execution_id
    FROM silver_batch_validation v
    WHERE CARDINALITY(v.validation_errors) > 0
      AND NOT EXISTS (
          SELECT 1
          FROM silver.transactions_rejected r
          WHERE r.order_id = v.order_id
            AND r.transformation_run_id = p_execution_id
      );

    GET DIAGNOSTICS v_rejections_inserted = ROW_COUNT;

    -- 8. Report transformation results in PostgreSQL logs.

    RAISE NOTICE
        'Batch: %, Execution ID: %, Bronze records: %, Valid records: %, Rejected records: %, Silver affected: %, New rejection records: %',
        p_batch_id,
        p_execution_id,
        v_bronze_count,
        v_valid_count,
        v_rejected_count,
        v_silver_affected,
        v_rejections_inserted;

END;
$$;