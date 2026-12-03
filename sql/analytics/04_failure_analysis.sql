-- ============================================================
-- 04_failure_analysis.sql
-- Purpose: Transaction failure and error-code analysis
-- Source: gold.fact_transactions
-- ============================================================

-- 1. Overall transaction outcome distribution
SELECT
    o.status,
    COUNT(*) AS total_transactions,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY o.status
ORDER BY total_transactions DESC;


-- 2. Failure distribution by error code
SELECT
    o.error_code,
    COUNT(*) AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) /
        NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_of_failures
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
WHERE o.status = 'fail'
GROUP BY o.error_code
ORDER BY failed_transactions DESC;


-- 3. Failure rates by payment method
SELECT
    pm.payment_method_name,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'fail')
        / NULLIF(COUNT(*), 0),
        2
    ) AS failure_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_payment_method AS pm
    ON f.payment_method_key = pm.payment_method_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY pm.payment_method_name
ORDER BY failure_rate_pct DESC;


-- 4. Failure rates by PSP
SELECT
    p.psp_id,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'fail')
        / NULLIF(COUNT(*), 0),
        2
    ) AS failure_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_psp AS p
    ON f.psp_key = p.psp_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY p.psp_id
ORDER BY failure_rate_pct DESC;


-- 5. PSP failure distribution by error code
SELECT
    p.psp_id,
    o.error_code,
    COUNT(*) AS failed_transactions
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_psp AS p
    ON f.psp_key = p.psp_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
WHERE o.status = 'fail'
GROUP BY
    p.psp_id,
    o.error_code
ORDER BY
    p.psp_id,
    failed_transactions DESC;
