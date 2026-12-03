-- ============================================================
-- 05_geographic_analysis.sql
-- Purpose: Geographic and bank-level transaction analysis
-- Source: gold.fact_transactions
-- ============================================================

-- 1. Transaction performance by IP country
SELECT
    ip.country_code AS ip_country,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_country AS ip
    ON f.ip_country_key = ip.country_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY ip.country_code
ORDER BY total_transactions DESC;


-- 2. Transaction performance by BIN country
SELECT
    bin.country_code AS bin_country,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_country AS bin
    ON f.bin_country_key = bin.country_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY bin.country_code
ORDER BY total_transactions DESC;


-- 3. IP country versus BIN country
SELECT
    ip.country_code AS ip_country,
    bin.country_code AS bin_country,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_country AS ip
    ON f.ip_country_key = ip.country_key
LEFT JOIN gold.dim_country AS bin
    ON f.bin_country_key = bin.country_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY
    ip.country_code,
    bin.country_code
ORDER BY total_transactions DESC
LIMIT 20;


-- 4. Bank performance
SELECT
    b.bank_id,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE o.status = 'success') AS successful_transactions,
    COUNT(*) FILTER (WHERE o.status = 'fail') AS failed_transactions,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE o.status = 'success')
        / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_pct
FROM gold.fact_transactions AS f
LEFT JOIN gold.dim_bank AS b
    ON f.bank_key = b.bank_key
LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key
GROUP BY b.bank_id
ORDER BY total_transactions DESC
LIMIT 20;
