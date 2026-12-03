CREATE OR REPLACE VIEW analytics.vw_failure_analysis AS
WITH failure_summary AS (
    SELECT
        created_date,
        calendar_year,
        calendar_month,
        month_name,
        currency_code,
        payment_method_name,
        psp_id,
        error_code,

        COUNT(*) AS failed_transactions

    FROM analytics.vw_transaction_detail
    WHERE status = 'fail'
    GROUP BY
        created_date,
        calendar_year,
        calendar_month,
        month_name,
        currency_code,
        payment_method_name,
        psp_id,
        error_code
),
failure_totals AS (
    SELECT
        *,
        SUM(failed_transactions) OVER (
            PARTITION BY created_date, currency_code
        ) AS daily_currency_failures
    FROM failure_summary
)
SELECT
    created_date,
    calendar_year,
    calendar_month,
    month_name,
    currency_code,
    payment_method_name,
    psp_id,
    error_code,
    failed_transactions,
    daily_currency_failures,

    ROUND(
        100.0 * failed_transactions
        / NULLIF(daily_currency_failures, 0),
        2
    ) AS share_of_daily_currency_failures_pct

FROM failure_totals;
