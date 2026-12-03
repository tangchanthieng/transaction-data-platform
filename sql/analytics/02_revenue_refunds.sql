-- ============================================================
-- 02_revenue_refunds.sql
-- Purpose: Detailed refund analysis by currency and outcome
-- Source: gold.fact_transactions
-- ============================================================

-- 1. Refund performance by currency
SELECT
    c.currency_code,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE f.has_refund) AS refunded_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE f.has_refund)
        / NULLIF(COUNT(*), 0),
        2
    ) AS refund_rate_pct,
    ROUND(
        SUM(COALESCE(f.refunded_amount, 0)),
        2
    ) AS total_refunded_amount,
    ROUND(
        AVG(f.refunded_amount) FILTER (WHERE f.has_refund),
        2
    ) AS average_refund_amount,
    COUNT(*) FILTER (
        WHERE f.refund_exceeds_amount
    ) AS refund_exceeds_amount_count
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_currency AS c
    ON f.currency_key = c.currency_key
GROUP BY c.currency_code
ORDER BY c.currency_code;


-- 2. Refund analysis by transaction outcome and currency
SELECT
    c.currency_code,
    o.status,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE f.has_refund) AS refunded_transactions,
    ROUND(
        SUM(COALESCE(f.refunded_amount, 0)),
        2
    ) AS total_refunded_amount,
    COUNT(*) FILTER (
        WHERE f.refund_exceeds_amount
    ) AS refund_exceeds_amount_count
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_currency AS c
    ON f.currency_key = c.currency_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY
    c.currency_code,
    o.status
ORDER BY
    c.currency_code,
    o.status;


-- 3. Transactions where refunds exceed original amounts
SELECT
    c.currency_code,
    COUNT(*) AS flagged_transactions,
    ROUND(
        SUM(f.refunded_amount - f.amount),
        2
    ) AS total_excess_refund_amount,
    ROUND(
        AVG(f.refunded_amount - f.amount),
        2
    ) AS average_excess_refund_amount,
    MIN(f.refunded_amount - f.amount) AS minimum_excess,
    MAX(f.refunded_amount - f.amount) AS maximum_excess
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_currency AS c
    ON f.currency_key = c.currency_key
WHERE f.refund_exceeds_amount = TRUE
GROUP BY c.currency_code
ORDER BY c.currency_code;
