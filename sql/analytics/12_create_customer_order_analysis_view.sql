CREATE OR REPLACE VIEW analytics.vw_customer_order_analysis AS
SELECT
    created_date,
    calendar_year,
    calendar_month,
    month_name,
    currency_code,
    order_type,
    order_payment_type,

    COUNT(*) AS total_transactions,

    COUNT(DISTINCT user_id) AS distinct_users,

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
        AVG(amount),
        2
    ) AS average_transaction_amount,

    ROUND(
        AVG(processing_seconds),
        3
    ) AS avg_processing_seconds,

    ROUND(
        (PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY processing_seconds
        ))::numeric,
        3
    ) AS median_processing_seconds,

    ROUND(
        (PERCENTILE_CONT(0.95) WITHIN GROUP (
            ORDER BY processing_seconds
        ))::numeric,
        3
    ) AS p95_processing_seconds

FROM analytics.vw_transaction_detail
GROUP BY
    created_date,
    calendar_year,
    calendar_month,
    month_name,
    currency_code,
    order_type,
    order_payment_type;
