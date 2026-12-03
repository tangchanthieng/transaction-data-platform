CREATE OR REPLACE VIEW analytics.vw_refund_analysis AS
SELECT
    created_date,
    calendar_year,
    calendar_quarter,
    calendar_month,
    month_name,
    currency_code,
    payment_method_name,
    psp_id,
    status,

    COUNT(*) FILTER (
        WHERE has_refund = TRUE
    ) AS refunded_transactions,

    ROUND(
        SUM(COALESCE(refunded_amount, 0)),
        2
    ) AS total_refunded_amount,

    ROUND(
        AVG(refunded_amount) FILTER (
            WHERE has_refund = TRUE
        ),
        2
    ) AS average_refund_amount,

    COUNT(*) FILTER (
        WHERE refund_exceeds_amount = TRUE
    ) AS excess_refund_transactions,

    ROUND(
        SUM(
            CASE
                WHEN refund_exceeds_amount = TRUE
                THEN refunded_amount - amount
                ELSE 0
            END
        ),
        2
    ) AS excess_refund_amount

FROM analytics.vw_transaction_detail
GROUP BY
    created_date,
    calendar_year,
    calendar_quarter,
    calendar_month,
    month_name,
    currency_code,
    payment_method_name,
    psp_id,
    status;
