
"""Load dimension data into the Gold warehouse layer."""

from etl.config import (
    EXPECTED_RECORDS_PER_BATCH,
    validate_batch_id,
)

from etl.database import get_connection


def load_dim_date(cursor):
    """Load distinct transaction dates into dim_date."""

    cursor.execute("""
        INSERT INTO gold.dim_date (
            date_key,
            full_date,
            calendar_year,
            calendar_quarter,
            calendar_month,
            month_name,
            day_of_month,
            day_of_week,
            day_name,
            week_of_year,
            is_weekend
        )
        SELECT DISTINCT
            TO_CHAR(d.transaction_date, 'YYYYMMDD')::INTEGER,
            d.transaction_date,
            EXTRACT(YEAR FROM d.transaction_date)::SMALLINT,
            EXTRACT(QUARTER FROM d.transaction_date)::SMALLINT,
            EXTRACT(MONTH FROM d.transaction_date)::SMALLINT,
            TO_CHAR(d.transaction_date, 'FMMonth'),
            EXTRACT(DAY FROM d.transaction_date)::SMALLINT,
            EXTRACT(ISODOW FROM d.transaction_date)::SMALLINT,
            TO_CHAR(d.transaction_date, 'FMDay'),
            EXTRACT(WEEK FROM d.transaction_date)::SMALLINT,
            EXTRACT(ISODOW FROM d.transaction_date) IN (6, 7)
        FROM (
            SELECT created_at::DATE AS transaction_date
            FROM silver.transactions
            WHERE created_at IS NOT NULL

            UNION

            SELECT processed_at::DATE
            FROM silver.transactions
            WHERE processed_at IS NOT NULL
        ) d
        ON CONFLICT (date_key) DO NOTHING;
    """)

    return cursor.rowcount


def load_dim_currency(cursor):
    """Load distinct currency codes."""

    cursor.execute("""
        INSERT INTO gold.dim_currency (currency_code)
        SELECT DISTINCT currency
        FROM silver.transactions
        WHERE currency IS NOT NULL
          AND BTRIM(currency) <> ''
        ON CONFLICT (currency_code) DO NOTHING;
    """)

    return cursor.rowcount


def load_dim_country(cursor):
    """Load distinct IP and BIN country codes."""

    cursor.execute("""
        INSERT INTO gold.dim_country (country_code)
        SELECT country_code
        FROM (
            SELECT ip_country AS country_code
            FROM silver.transactions

            UNION

            SELECT bin_country AS country_code
            FROM silver.transactions
        ) countries
        WHERE country_code IS NOT NULL
          AND BTRIM(country_code) <> ''
        ON CONFLICT (country_code) DO NOTHING;
    """)

    return cursor.rowcount


def load_dim_payment_method(cursor):
    """Load distinct payment methods."""

    cursor.execute("""
        INSERT INTO gold.dim_payment_method (payment_method_name)
        SELECT DISTINCT payment_method
        FROM silver.transactions
        WHERE payment_method IS NOT NULL
          AND BTRIM(payment_method) <> ''
        ON CONFLICT (payment_method_name) DO NOTHING;
    """)

    return cursor.rowcount


def load_dim_order(cursor):
    """Load distinct order type and payment type combinations."""

    cursor.execute("""
        INSERT INTO gold.dim_order (
            order_type,
            order_payment_type
        )
        SELECT DISTINCT
            order_type,
            COALESCE(
                NULLIF(BTRIM(order_payment_type), ''),
                'NOT_APPLICABLE'
            )
        FROM silver.transactions
        WHERE order_type IS NOT NULL
          AND BTRIM(order_type) <> ''
        ON CONFLICT (order_type, order_payment_type) DO NOTHING;
    """)

    inserted = cursor.rowcount

    cursor.execute("""
        INSERT INTO gold.dim_order (
            order_type,
            order_payment_type
        )
        VALUES ('first', 'NOT_APPLICABLE')
        ON CONFLICT (order_type, order_payment_type) DO NOTHING;
    """)

    inserted += cursor.rowcount

    return inserted


def load_dim_bank(cursor):
    """Load distinct bank identifiers."""

    cursor.execute("""
        INSERT INTO gold.dim_bank (bank_id)
        SELECT DISTINCT bank_id
        FROM silver.transactions
        WHERE bank_id IS NOT NULL
        ON CONFLICT (bank_id) DO NOTHING;
    """)

    return cursor.rowcount


def load_dim_psp(cursor):
    """Load distinct payment service providers."""

    cursor.execute("""
        INSERT INTO gold.dim_psp (psp_id)
        SELECT DISTINCT psp_id
        FROM silver.transactions
        WHERE psp_id IS NOT NULL
          AND BTRIM(psp_id) <> ''
        ON CONFLICT (psp_id) DO NOTHING;
    """)

    return cursor.rowcount


def load_dim_transaction_outcome(cursor):
    """Load distinct transaction status and error code combinations."""

    cursor.execute("""
        INSERT INTO gold.dim_transaction_outcome (
            status,
            error_code
        )
        SELECT DISTINCT
            status,
            COALESCE(
                NULLIF(BTRIM(error_code), ''),
                'NOT_APPLICABLE'
            )
        FROM silver.transactions
        WHERE status IS NOT NULL
          AND BTRIM(status) <> ''
        ON CONFLICT (status, error_code) DO NOTHING;
    """)

    inserted = cursor.rowcount

    cursor.execute("""
        INSERT INTO gold.dim_transaction_outcome (
            status,
            error_code
        )
        VALUES ('success', 'NOT_APPLICABLE')
        ON CONFLICT (status, error_code) DO NOTHING;
    """)

    inserted += cursor.rowcount

    return inserted


def load_dimensions():
    """Load all Gold dimensions in one database transaction."""

    loaders = [
        ("dim_date", load_dim_date),
        ("dim_currency", load_dim_currency),
        ("dim_country", load_dim_country),
        ("dim_payment_method", load_dim_payment_method),
        ("dim_order", load_dim_order),
        ("dim_bank", load_dim_bank),
        ("dim_psp", load_dim_psp),
        ("dim_transaction_outcome", load_dim_transaction_outcome),
    ]

    results = {}

    with get_connection() as connection:
        with connection.cursor() as cursor:
            for dimension_name, loader in loaders:
                inserted = loader(cursor)
                results[dimension_name] = inserted

    print("[PASS] Gold dimension loading completed.")

    for dimension_name, inserted in results.items():
        print(f"{dimension_name}: {inserted} rows inserted")

    return results



def load_fact_transactions_batch(cursor, batch_id: str) -> int:
    """Load or refresh Gold fact records for one batch."""

    batch_id = validate_batch_id(batch_id)

    cursor.execute("""
        SELECT COUNT(*)
        FROM silver.transactions
        WHERE batch_id = %s;
    """, (batch_id,))

    source_count = cursor.fetchone()[0]

    if source_count != EXPECTED_RECORDS_PER_BATCH:
        raise RuntimeError(
            f"{batch_id} contains {source_count:,} Silver records; "
            f"expected {EXPECTED_RECORDS_PER_BATCH:,}."
        )

    cursor.execute("""
        SELECT COUNT(*)
        FROM gold.fact_transactions f
        JOIN silver.transactions s
          ON s.order_id = f.order_id
        WHERE s.batch_id = %s
          AND f.batch_id <> s.batch_id;
    """, (batch_id,))

    conflicting_records = cursor.fetchone()[0]

    if conflicting_records:
        raise RuntimeError(
            f"{batch_id} has {conflicting_records} existing "
            "fact records assigned to another batch."
        )

    cursor.execute("""
        INSERT INTO gold.fact_transactions (
            created_date_key,
            processed_date_key,
            currency_key,
            ip_country_key,
            bin_country_key,
            payment_method_key,
            order_key,
            bank_key,
            psp_key,
            outcome_key,
            order_id,
            user_id,
            created_at,
            processed_at,
            amount,
            refunded_amount,
            processing_seconds,
            has_refund,
            is_secured,
            refund_exceeds_amount,
            batch_id,
            source_filename,
            bronze_loaded_at,
            transformed_at
        )
        SELECT
            COALESCE(d_created.date_key, 0),
            COALESCE(d_processed.date_key, 0),
            COALESCE(d_currency.currency_key, 0),
            COALESCE(d_ip_country.country_key, 0),
            COALESCE(d_bin_country.country_key, 0),
            COALESCE(d_payment.payment_method_key, 0),
            COALESCE(d_order.order_key, 0),
            COALESCE(d_bank.bank_key, 0),
            COALESCE(d_psp.psp_key, 0),
            COALESCE(d_outcome.outcome_key, 0),
            s.order_id,
            s.user_id,
            s.created_at,
            s.processed_at,
            s.amount,
            s.refunded_amount,
            EXTRACT(
                EPOCH FROM (s.processed_at - s.created_at)
            )::NUMERIC(12,3),
            s.has_refund,
            s.is_secured,
            s.refund_exceeds_amount,
            s.batch_id,
            s.source_filename,
            s.bronze_loaded_at,
            s.transformed_at
        FROM silver.transactions s
        LEFT JOIN gold.dim_date d_created
          ON d_created.full_date = s.created_at::DATE
        LEFT JOIN gold.dim_date d_processed
          ON d_processed.full_date = s.processed_at::DATE
        LEFT JOIN gold.dim_currency d_currency
          ON d_currency.currency_code = s.currency
        LEFT JOIN gold.dim_country d_ip_country
          ON d_ip_country.country_code = s.ip_country
        LEFT JOIN gold.dim_country d_bin_country
          ON d_bin_country.country_code = s.bin_country
        LEFT JOIN gold.dim_payment_method d_payment
          ON d_payment.payment_method_name = s.payment_method
        LEFT JOIN gold.dim_order d_order
          ON d_order.order_type = s.order_type
         AND d_order.order_payment_type = COALESCE(
                NULLIF(BTRIM(s.order_payment_type), ''),
                'NOT_APPLICABLE'
            )
        LEFT JOIN gold.dim_bank d_bank
          ON d_bank.bank_id = s.bank_id
        LEFT JOIN gold.dim_psp d_psp
          ON d_psp.psp_id = s.psp_id
        LEFT JOIN gold.dim_transaction_outcome d_outcome
          ON d_outcome.status = s.status
         AND d_outcome.error_code = COALESCE(
                NULLIF(BTRIM(s.error_code), ''),
                'NOT_APPLICABLE'
            )
        WHERE s.batch_id = %s
        ON CONFLICT (order_id)
        DO UPDATE SET
            created_date_key = EXCLUDED.created_date_key,
            processed_date_key = EXCLUDED.processed_date_key,
            currency_key = EXCLUDED.currency_key,
            ip_country_key = EXCLUDED.ip_country_key,
            bin_country_key = EXCLUDED.bin_country_key,
            payment_method_key = EXCLUDED.payment_method_key,
            order_key = EXCLUDED.order_key,
            bank_key = EXCLUDED.bank_key,
            psp_key = EXCLUDED.psp_key,
            outcome_key = EXCLUDED.outcome_key,
            user_id = EXCLUDED.user_id,
            created_at = EXCLUDED.created_at,
            processed_at = EXCLUDED.processed_at,
            amount = EXCLUDED.amount,
            refunded_amount = EXCLUDED.refunded_amount,
            processing_seconds = EXCLUDED.processing_seconds,
            has_refund = EXCLUDED.has_refund,
            is_secured = EXCLUDED.is_secured,
            refund_exceeds_amount = EXCLUDED.refund_exceeds_amount,
            batch_id = EXCLUDED.batch_id,
            source_filename = EXCLUDED.source_filename,
            bronze_loaded_at = EXCLUDED.bronze_loaded_at,
            transformed_at = EXCLUDED.transformed_at,
            gold_loaded_at = CURRENT_TIMESTAMP;
    """, (batch_id,))

    affected_rows = cursor.rowcount

    cursor.execute("""
        SELECT COUNT(*)
        FROM gold.fact_transactions
        WHERE batch_id = %s;
    """, (batch_id,))

    fact_count = cursor.fetchone()[0]

    if fact_count != EXPECTED_RECORDS_PER_BATCH:
        raise RuntimeError(
            f"{batch_id} has {fact_count:,} Gold fact records "
            f"after loading; expected {EXPECTED_RECORDS_PER_BATCH:,}."
        )

    return affected_rows


def load_fact_transactions(batch_id: str) -> int:
    """Load Gold facts using a managed database transaction."""

    batch_id = validate_batch_id(batch_id)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            affected_rows = load_fact_transactions_batch(
                cursor,
                batch_id,
            )

    print(
        f"[PASS] {batch_id}: {affected_rows:,} fact records "
        "inserted or refreshed."
    )

    return affected_rows