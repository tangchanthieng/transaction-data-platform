-- ============================================================
-- 01_transaction_overview.sql
-- Purpose: High-level transaction overview by currency
-- Source: gold.fact_transactions
-- ============================================================

-- 1. Overall transaction volume and outcome
SELECT
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'fail')
        / NULLIF(COUNT(*), 0),
        2
    ) AS failure_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key;


-- 2. Transaction amounts and refunds by currency
SELECT
    c.currency_code,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    ROUND(
        SUM(f.amount) FILTER (WHERE o.status = 'success'),
        2
    ) AS successful_transaction_amount,
    ROUND(
        AVG(f.amount) FILTER (WHERE o.status = 'success'),
        2
    ) AS average_successful_transaction_amount,
    ROUND(
        SUM(COALESCE(f.refunded_amount, 0)),
        2
    ) AS total_refunded_amount,
    COUNT(*) FILTER (WHERE f.has_refund) AS refunded_transactions,
    COUNT(*) FILTER (WHERE f.refund_exceeds_amount) AS refund_exceeds_amount_count
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_currency AS c
    ON f.currency_key = c.currency_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY c.currency_code
ORDER BY c.currency_code;