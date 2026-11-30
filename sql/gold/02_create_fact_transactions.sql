
BEGIN;

CREATE TABLE IF NOT EXISTS gold.fact_transactions (
    -- Transaction identifier: one row per order
    order_id BIGINT PRIMARY KEY,

    -- Date dimension keys (role-playing date dimension)
    created_date_key INTEGER NOT NULL DEFAULT 0,
    processed_date_key INTEGER NOT NULL DEFAULT 0,

    -- Dimension foreign keys
    currency_key INTEGER NOT NULL DEFAULT 0,
    ip_country_key INTEGER NOT NULL DEFAULT 0,
    bin_country_key INTEGER NOT NULL DEFAULT 0,
    payment_method_key INTEGER NOT NULL DEFAULT 0,
    order_key INTEGER NOT NULL DEFAULT 0,
    bank_key INTEGER NOT NULL DEFAULT 0,
    psp_key INTEGER NOT NULL DEFAULT 0,
    outcome_key INTEGER NOT NULL DEFAULT 0,

    -- Degenerate identifiers
    user_id BIGINT,

    -- Original transaction timestamps
    created_at TIMESTAMP NOT NULL,
    processed_at TIMESTAMP NOT NULL,

    -- Numeric measures
    amount NUMERIC(18,2) NOT NULL,
    refunded_amount NUMERIC(18,2),
    processing_seconds NUMERIC(12,3) NOT NULL,

    -- Transaction indicators
    has_refund BOOLEAN NOT NULL,
    is_secured BOOLEAN NOT NULL,
    refund_exceeds_amount BOOLEAN NOT NULL DEFAULT FALSE,

    -- Data lineage
    batch_id VARCHAR(10) NOT NULL,
    source_filename TEXT NOT NULL,
    bronze_loaded_at TIMESTAMPTZ,
    transformed_at TIMESTAMPTZ,

    -- Gold loading timestamp
    gold_loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Referential integrity
    CONSTRAINT fk_fact_silver_transaction
        FOREIGN KEY (order_id)
        REFERENCES silver.transactions(order_id),

    CONSTRAINT fk_fact_created_date
        FOREIGN KEY (created_date_key)
        REFERENCES gold.dim_date(date_key),

    CONSTRAINT fk_fact_processed_date
        FOREIGN KEY (processed_date_key)
        REFERENCES gold.dim_date(date_key),

    CONSTRAINT fk_fact_currency
        FOREIGN KEY (currency_key)
        REFERENCES gold.dim_currency(currency_key),

    CONSTRAINT fk_fact_ip_country
        FOREIGN KEY (ip_country_key)
        REFERENCES gold.dim_country(country_key),

    CONSTRAINT fk_fact_bin_country
        FOREIGN KEY (bin_country_key)
        REFERENCES gold.dim_country(country_key),

    CONSTRAINT fk_fact_payment_method
        FOREIGN KEY (payment_method_key)
        REFERENCES gold.dim_payment_method(payment_method_key),

    CONSTRAINT fk_fact_order
        FOREIGN KEY (order_key)
        REFERENCES gold.dim_order(order_key),

    CONSTRAINT fk_fact_bank
        FOREIGN KEY (bank_key)
        REFERENCES gold.dim_bank(bank_key),

    CONSTRAINT fk_fact_psp
        FOREIGN KEY (psp_key)
        REFERENCES gold.dim_psp(psp_key),

    CONSTRAINT fk_fact_outcome
        FOREIGN KEY (outcome_key)
        REFERENCES gold.dim_transaction_outcome(outcome_key),

    -- Measure validation
    CONSTRAINT chk_fact_amount_nonnegative
        CHECK (amount >= 0),

    CONSTRAINT chk_fact_refunded_amount_nonnegative
        CHECK (refunded_amount IS NULL OR refunded_amount >= 0),

    CONSTRAINT chk_fact_processing_seconds_nonnegative
        CHECK (processing_seconds >= 0)
);

-- Indexes for common analytical joins and filters
CREATE INDEX IF NOT EXISTS idx_fact_created_date
    ON gold.fact_transactions(created_date_key);

CREATE INDEX IF NOT EXISTS idx_fact_processed_date
    ON gold.fact_transactions(processed_date_key);

CREATE INDEX IF NOT EXISTS idx_fact_currency
    ON gold.fact_transactions(currency_key);

CREATE INDEX IF NOT EXISTS idx_fact_ip_country
    ON gold.fact_transactions(ip_country_key);

CREATE INDEX IF NOT EXISTS idx_fact_bin_country
    ON gold.fact_transactions(bin_country_key);

CREATE INDEX IF NOT EXISTS idx_fact_payment_method
    ON gold.fact_transactions(payment_method_key);

CREATE INDEX IF NOT EXISTS idx_fact_order
    ON gold.fact_transactions(order_key);

CREATE INDEX IF NOT EXISTS idx_fact_bank
    ON gold.fact_transactions(bank_key);

CREATE INDEX IF NOT EXISTS idx_fact_psp
    ON gold.fact_transactions(psp_key);

CREATE INDEX IF NOT EXISTS idx_fact_outcome
    ON gold.fact_transactions(outcome_key);

CREATE INDEX IF NOT EXISTS idx_fact_user_id
    ON gold.fact_transactions(user_id);

CREATE INDEX IF NOT EXISTS idx_fact_batch_id
    ON gold.fact_transactions(batch_id);

COMMENT ON TABLE gold.fact_transactions IS
'Gold transaction fact table. Grain: one row per order_id.';

COMMENT ON COLUMN gold.fact_transactions.processing_seconds IS
'Elapsed seconds between transaction creation and processing.';

COMMENT ON COLUMN gold.fact_transactions.ip_country_key IS
'Country dimension key representing the transaction IP country.';

COMMENT ON COLUMN gold.fact_transactions.bin_country_key IS
'Country dimension key representing the card BIN country.';

COMMIT;