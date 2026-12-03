-- ============================================================
-- 03_payment_performance.sql
-- Purpose: Payment method and PSP performance analysis
-- Source: gold.fact_transactions
-- ============================================================

-- 1. Performance by payment method
SELECT
    pm.payment_method_name,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct,
    ROUND(
        AVG(f.processing_seconds),
        3
    ) AS average_processing_seconds
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_payment_method AS pm
    ON f.payment_method_key = pm.payment_method_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY pm.payment_method_name
ORDER BY total_transactions DESC;


-- 2. Performance by PSP
SELECT
    p.psp_id,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct,
    ROUND(
        AVG(f.processing_seconds),
        3
    ) AS average_processing_seconds
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_psp AS p
    ON f.psp_key = p.psp_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY p.psp_id
ORDER BY total_transactions DESC;


-- 3. Payment method and PSP combined performance
SELECT
    pm.payment_method_name,
    p.psp_id,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct,
    ROUND(
        AVG(f.processing_seconds),
        3
    ) AS average_processing_seconds
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_payment_method AS pm
    ON f.payment_method_key = pm.payment_method_key
LEFT JOIN gold.dim_psp AS p
    ON f.psp_key = p.psp_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY
    pm.payment_method_name,
    p.psp_id
ORDER BY
    pm.payment_method_name,
    total_transactions DESC;
