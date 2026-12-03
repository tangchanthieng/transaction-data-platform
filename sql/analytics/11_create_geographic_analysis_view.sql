CREATE OR REPLACE VIEW analytics.vw_geographic_analysis AS
SELECT
    created_date,
    calendar_year,
    calendar_month,
    month_name,
    currency_code,
    ip_country,
    bin_country,
    bank_id,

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

    COUNT(*) FILTER (
        WHERE ip_country = bin_country
    ) AS same_country_transactions,

    COUNT(*) FILTER (
        WHERE ip_country IS DISTINCT FROM bin_country
    ) AS country_mismatch_transactions

FROM analytics.vw_transaction_detail
GROUP BY
    created_date,
    calendar_year,
    calendar_month,
    month_name,
    currency_code,
    ip_country,
    bin_country,
    bank_id;
