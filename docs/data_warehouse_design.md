# Transaction Data Warehouse – Design and Architecture

## 1. Overview

The transaction data warehouse is built using PostgreSQL and follows the Medallion Architecture.

The warehouse separates raw source ingestion, data cleansing and analytics-ready modelling into four schemas:

- **Bronze:** Stores transaction records extracted from Google Sheets.
- **Silver:** Stores validated and standardised transaction records.
- **Gold:** Provides dimensional models for reporting and analytics.
- **Control:** Tracks batch ingestion and ETL execution.

The warehouse database is `transaction_warehouse`.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Database | PostgreSQL 16 |
| Database name | transaction_warehouse |
| Database user | transaction_user |
| Data ingestion | n8n and Google Sheets API |
| ETL language | Python |
| Orchestration | Apache Airflow (planned) |
| Analytics | SQL and Apache Superset (planned) |

Database credentials are maintained outside SQL scripts and source control.

## 3. Medallion Architecture

### 3.1 Bronze Layer

**Schema:** `bronze`

Purpose:
- Preserve transaction records extracted from Google Sheets.
- Retain source-level values and ingestion metadata.
- Support traceability and repeatable loading.
- Provide a foundation for downstream transformations.

Tables:

| Table | Description |
|---|---|
| transactions_raw | Raw transaction records with batch and source-file metadata |
| load_metadata | Records each Bronze loading attempt and its outcome |

Key design decisions:
- `order_id` is the primary key.
- `batch_id` identifies the source batch.
- `source_filename` records the originating file.
- `refunded_amount` is stored as TEXT to preserve the original source representation.
- `loaded_at` records when a record was initially inserted.

### 3.2 Silver Layer

**Schema:** `silver`

Purpose:
- Validate transaction records.
- Standardise data types.
- Apply data quality and business rules.
- Retain records that fail transformation validation for investigation.

Tables:

| Table | Description |
|---|---|
| transactions | Cleaned and standardised transaction records |
| transactions_rejected | Records rejected during transformation, with rejection reasons |

Key design decisions:
- `order_id` remains the primary business key.
- Monetary values use `NUMERIC(18,2)`.
- `refunded_amount` is converted from Bronze TEXT to a numeric value.
- `processing_seconds` is calculated in the Gold fact table.
- `refund_exceeds_amount` identifies transactions where the refunded amount exceeds the original transaction amount.

The refund-excess flag is retained rather than automatically rejecting these records. Source profiling identified such cases, so they are preserved for analytical investigation.

Stored procedure:

`silver.transform_transactions_batch(p_batch_id, p_execution_id)`

This procedure validates and transforms a specified batch from Bronze into Silver. It supports repeat execution through conflict handling and rejection-record controls.

### 3.3 Gold Layer

**Schema:** `gold`

Purpose:
- Provide an analytics-ready dimensional model.
- Support reporting and dashboard development.
- Simplify aggregation and filtering across transaction attributes.

The Gold layer uses a star schema consisting of eight dimension tables and one fact table.

#### Dimension tables

| Dimension | Purpose |
|---|---|
| dim_date | Calendar attributes for transaction dates |
| dim_currency | Transaction currency |
| dim_country | Country attributes, used for IP and BIN country |
| dim_payment_method | Payment method classification |
| dim_order | Order type and recurring payment classification |
| dim_bank | Bank identifier |
| dim_psp | Payment service provider |
| dim_transaction_outcome | Transaction status and error code |

#### Fact table

`gold.fact_transactions`

**Grain:** One row per transaction, identified by `order_id`.

Measures and indicators:

| Column | Description |
|---|---|
| amount | Original transaction amount |
| refunded_amount | Refunded amount |
| processing_seconds | Elapsed processing time in seconds |
| has_refund | Refund indicator |
| is_secured | Security indicator |
| refund_exceeds_amount | Indicates refunded amount exceeds transaction amount |

Additional attributes include:
- `order_id`
- `user_id`
- `created_at`
- `processed_at`
- `batch_id`
- `source_filename`
- `bronze_loaded_at`
- `transformed_at`
- `gold_loaded_at`

#### Dimension relationships

The fact table contains foreign keys to all eight dimensions.

Two dimensions are role-playing dimensions:

- `dim_date` is referenced through `created_date_key` and `processed_date_key`.
- `dim_country` is referenced through `ip_country_key` and `bin_country_key`.

This allows the same dimension structure to support different analytical perspectives.

#### Unknown and not-applicable members

Dimension tables contain an initial unknown member with key `0`.

Unknown and not-applicable values have different meanings:

- **Unknown:** The dimension value cannot be identified or resolved.
- **Not applicable:** The attribute does not apply to the transaction.

Expected examples to be handled during Gold loading:

| Source condition | Gold representation |
|---|---|
| First-time order with NULL order_payment_type | NOT_APPLICABLE |
| Successful transaction with NULL error_code | NOT_APPLICABLE |
| Unresolvable dimension value | Unknown member, key 0 |

The required not-applicable dimension combinations will be populated during the Gold ETL implementation.

### 3.4 Control Layer

**Schema:** `control`

Purpose:
- Maintain batch processing status.
- Record ETL execution history.
- Support monitoring, retries and operational traceability.

Tables:

| Table | Description |
|---|---|
| batch_tracking | Tracks expected and loaded records for each batch |
| etl_execution_log | Records individual ETL executions and their outcomes |

These tables provide operational metadata independently of the transaction fact data.

## 4. Key Design Decisions

### 4.1 Business Key

`order_id` is the unique transaction identifier across the source dataset.

It is retained as the primary key in the Bronze, Silver and Gold transaction tables.

### 4.2 Surrogate Keys

Gold dimensions use surrogate integer keys.

The fact table references these keys rather than repeating descriptive dimension attributes.

The natural transaction identifier `order_id` remains the fact table's primary key.

### 4.3 Date Dimension

The date dimension uses an integer key in `YYYYMMDD` format.

The source Silver data covers:

| Attribute | Value |
|---|---|
| Earliest transaction date | 2025-01-01 |
| Latest transaction date | 2025-12-31 |
| Calendar dates required | 365 |
| Unknown date key | 0 |

The calendar date records will be populated during the Gold ETL implementation.

The `day_of_week` attribute will use ISO numbering: Monday = 1 and Sunday = 7.

### 4.4 Currency Handling

The dataset contains seven currencies:

- USD
- CAD
- EUR
- UAH
- GBP
- PLN
- MXN

Transaction amounts remain in their original currencies.

**Amounts from different currencies must not be summed directly.** Currency conversion requires an explicitly defined exchange-rate source and conversion methodology.

### 4.5 Refund Handling

Refunded amounts are stored separately from transaction amounts.

The `refund_exceeds_amount` indicator preserves transactions where the refunded amount exceeds the original transaction amount.

These records are retained for analysis rather than automatically treated as invalid.

### 4.6 User Identifier

`user_id` remains a descriptive attribute in the fact table.

A separate user dimension is not currently required because the source dataset does not provide additional user attributes and user identifiers have high cardinality.

## 5. Data Quality and Integrity

The warehouse uses several controls to maintain data integrity:

- Primary keys prevent duplicate transaction identifiers.
- Foreign keys enforce relationships between fact and dimension tables.
- Check constraints enforce non-negative monetary and processing values.
- Unique constraints prevent duplicate dimension business values.
- Batch metadata supports source traceability.
- Silver validation rules identify records that do not meet transformation requirements.

Bronze validation is performed using:

`sql/bronze/03_validate_bronze_transactions.sql`

## 6. Current Implementation Status

The following implementation status reflects the development checkpoint at 60,000 Bronze and Silver records.

| Component | Current status |
|---|---|
| PostgreSQL database | Created |
| Bronze schema and tables | Created |
| Silver schema and tables | Created |
| Gold schema | Created |
| Control schema and tables | Created |
| Bronze loading | Tested for BATCH_01–03 |
| Bronze data quality validation | Passed |
| Silver transformation procedure | Created and tested |
| Silver idempotency test | Passed for BATCH_01 |
| Silver reconciliation | Passed for BATCH_01–03 |
| Gold dimension tables | Created |
| Gold fact table | Created |
| Gold constraints and indexes | Created and verified |
| Gold dimension population | Pending |
| Gold fact loading | Pending |

### Current data counts

| Layer | Records |
|---|---:|
| Bronze transactions | 60,000 |
| Silver transactions | 60,000 |
| Silver rejected transactions | 0 |
| Gold fact transactions | 0 |

Only BATCH_01, BATCH_02 and BATCH_03 have been loaded into PostgreSQL at this checkpoint.

The remaining source batches have not been loaded into the warehouse.

## 7. SQL Directory Structure

```text
sql/
├── database/
│   └── 01_create_database.sql
├── schemas/
│   └── 02_create_schemas.sql
├── bronze/
│   ├── 01_create_transactions_table.sql
│   ├── 02_create_load_metadata_table.sql
│   └── 03_validate_bronze_transactions.sql
├── silver/
│   ├── 01_create_transactions_table.sql
│   ├── 02_create_rejected_transactions_table.sql
│   ├── 03_add_rejection_execution_fk.sql
│   └── 03_transform_transactions.sql
├── gold/
│   ├── 01_create_dimensions.sql
│   └── 02_create_fact_transactions.sql
└── control/
    ├── 01_create_batch_tracking.sql
    └── 02_create_etl_execution_log.sql
```

## 8. Next Development Stages

The remaining development work will proceed in the following order:

1. Complete Phase 4 warehouse design documentation and acceptance validation.
2. Implement Phase 5 Python ETL for Bronze, Silver and Gold.
3. Populate the date and other dimension tables.
4. Load the Gold fact table with idempotent processing.
5. Implement Phase 6 Airflow orchestration.
6. Develop Phase 7 Gold analytical SQL queries and views.
7. Build Phase 8 Apache Superset dashboards.
8. Complete Phase 9 end-to-end testing, reliability checks and project documentation.