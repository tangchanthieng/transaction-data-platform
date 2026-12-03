-- ============================================================
-- 07_create_dashboard_views.sql
-- Purpose: Create dashboard-ready views for Apache Superset
-- Source: Gold dimensional model
-- ============================================================

-- 1. Create analytics schema
CREATE SCHEMA IF NOT EXISTS analytics;


-- 2. Detailed transaction view
-- Grain: One row per transaction
CREATE OR REPLACE VIEW analytics.vw_transaction_detail AS
SELECT
    f.order_id,
    f.user_id,

    -- Transaction dates
    f.created_at,
    cd.full_date AS created_date,
    cd.calendar_year,
    cd.calendar_quarter,
    cd.calendar_month,
    cd.month_name,
    cd.day_name,
    cd.is_weekend,

    f.processed_at,
    pd.full_date AS processed_date,

    -- Transaction dimensions
    c.currency_code,
    ip.country_code AS ip_country,
    bin.country_code AS bin_country,
    pm.payment_method_name,
    od.order_type,
    od.order_payment_type,
    b.bank_id,
    p.psp_id,
    o.status,
    o.error_code,

    -- Transaction measures
    f.amount,
    f.refunded_amount,
    f.processing_seconds,

    -- Transaction flags
    f.has_refund,
    f.is_secured,
    f.refund_exceeds_amount,

    -- Pipeline metadata
    f.batch_id,
    f.source_filename,
    f.gold_loaded_at

FROM gold.fact_transactions AS f

LEFT JOIN gold.dim_date AS cd
    ON f.created_date_key = cd.date_key

LEFT JOIN gold.dim_date AS pd
    ON f.processed_date_key = pd.date_key

LEFT JOIN gold.dim_currency AS c
    ON f.currency_key = c.currency_key

LEFT JOIN gold.dim_country AS ip
    ON f.ip_country_key = ip.country_key

LEFT JOIN gold.dim_country AS bin
    ON f.bin_country_key = bin.country_key

LEFT JOIN gold.dim_payment_method AS pm
    ON f.payment_method_key = pm.payment_method_key

LEFT JOIN gold.dim_order AS od
    ON f.order_key = od.order_key

LEFT JOIN gold.dim_bank AS b
    ON f.bank_key = b.bank_key

LEFT JOIN gold.dim_psp AS p
    ON f.psp_key = p.psp_key

LEFT JOIN gold.dim_transaction_outcome AS o
    ON f.outcome_key = o.outcome_key;
