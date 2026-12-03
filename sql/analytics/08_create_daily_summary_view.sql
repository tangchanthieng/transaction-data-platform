CREATE OR REPLACE VIEW analytics.vw_daily_transaction_summary AS
SELECT
    created_date,
    calendar_year,
    calendar_quarter,
    calendar_month,
    month_name,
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
        SUM(amount) FILTER (WHERE status = 'success'),
        2
    ) AS successful_transaction_amount,

    COUNT(*) FILTER (
        WHERE has_refund = TRUE
    ) AS refunded_transactions,

    ROUND(
        SUM(COALESCE(refunded_amount, 0)),
        2
    ) AS total_refunded_amount,

    COUNT(*) FILTER (
        WHERE refund_exceeds_amount = TRUE
    ) AS excess_refund_transactions

FROM analytics.vw_transaction_detail
GROUP BY
    created_date,
    calendar_year,
    calendar_quarter,
    calendar_month,
    month_name,
    currency_code;
