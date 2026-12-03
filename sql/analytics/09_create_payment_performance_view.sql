CREATE OR REPLACE VIEW analytics.vw_payment_performance AS
SELECT
    payment_method_name,
    psp_id,
    currency_code,

    COUNT(*) AS total_transactions,

    COUNT(*) FILTER (
        WHERE status = 'success'
    ) AS successful_transactions,

    COUNT(*) FILTER (
        WHERE status = 'fail'
    ) AS failed_transactions,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct,

    ROUND(
        AVG(processing_seconds),
        3
    ) AS avg_processing_seconds,

    ROUND(
        (
            PERCENTILE_CONT(0.50)
            WITHIN GROUP (ORDER BY processing_seconds)
        )::numeric,
        3
    ) AS median_processing_seconds,

    ROUND(
        (
            PERCENTILE_CONT(0.95)
            WITHIN GROUP (ORDER BY processing_seconds)
        )::numeric,
        3
    ) AS p95_processing_seconds

FROM analytics.vw_transaction_detail
GROUP BY
    payment_method_name,
    psp_id,
    currency_code;
