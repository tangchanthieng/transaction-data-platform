-- ============================================================
-- 06_customer_order_analysis.sql
-- Purpose: Customer and order behaviour analysis
-- Source: gold.fact_transactions
-- ============================================================

-- 1. Performance by order type
SELECT
    od.order_type,
    COUNT(*) AS total_transactions,
    COUNT(DISTINCT f.user_id) AS distinct_users,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct,
    ROUND(
        AVG(f.amount),
        2
    ) AS average_transaction_amount
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_order AS od
    ON f.order_key = od.order_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY od.order_type
ORDER BY total_transactions DESC;


-- 2. Performance by order payment type
SELECT
    od.order_type,
    od.order_payment_type,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_order AS od
    ON f.order_key = od.order_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY
    od.order_type,
    od.order_payment_type
ORDER BY
    od.order_type,
    total_transactions DESC;


-- 3. User transaction activity distribution
WITH user_activity AS (
    SELECT
        user_id,
        COUNT(*) AS transaction_count
    FROM gold.fact_transactions
    WHERE user_id IS NOT NULL
    GROUP BY user_id
)
SELECT
    COUNT(*) AS distinct_users,
    COUNT(*) FILTER (
        WHERE transaction_count = 1
    ) AS users_with_one_transaction,
    COUNT(*) FILTER (
        WHERE transaction_count > 1
    ) AS users_with_multiple_transactions,
    ROUND(
        AVG(transaction_count),
        2
    ) AS average_transactions_per_user,
    MAX(transaction_count) AS maximum_transactions_per_user
FROM user_activity;


-- 4. Transaction count by user activity group
WITH user_activity AS (
    SELECT
        user_id,
        COUNT(*) AS transaction_count
    FROM gold.fact_transactions
    WHERE user_id IS NOT NULL
    GROUP BY user_id
)
SELECT
    CASE
        WHEN transaction_count = 1 THEN '1 transaction'
        WHEN transaction_count BETWEEN 2 AND 5 THEN '2-5 transactions'
        WHEN transaction_count BETWEEN 6 AND 10 THEN '6-10 transactions'
        ELSE 'More than 10 transactions'
    END AS user_activity_group,
    COUNT(*) AS distinct_users,
    SUM(transaction_count) AS total_transactions
FROM user_activity
GROUP BY 1
ORDER BY MIN(transaction_count);


-- 5. Processing time by order type
SELECT
    od.order_type,
    COUNT(*) AS total_transactions,
    ROUND(AVG(f.processing_seconds), 3) AS average_processing_seconds,
    ROUND(
        PERCENTILE_CONT(0.50)
        WITHIN GROUP (ORDER BY f.processing_seconds)::numeric,
        3
    ) AS median_processing_seconds,
    ROUND(
        PERCENTILE_CONT(0.95)
        WITHIN GROUP (ORDER BY f.processing_seconds)::numeric,
        3
    ) AS p95_processing_seconds
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_order AS od
    ON f.order_key = od.order_key
GROUP BY od.order_type
ORDER BY total_transactions DESC;
