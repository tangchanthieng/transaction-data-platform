# Transaction Data Platform

**Last updated:** 3 December 2026

## 1. Project Summary

The Transaction Data Platform is an end-to-end data engineering and analytics project that demonstrates how transaction data can be ingested, processed, transformed and presented through an analytical data warehouse and business intelligence dashboard.

The platform uses a batch-based ingestion approach, Google Sheets for intermediate data storage and ingestion control, PostgreSQL for the data warehouse, Apache Airflow for batch orchestration, and Apache Superset for analytics and visualisation.

The warehouse follows the Medallion Architecture:

- **Bronze:** Raw transaction data.
- **Silver:** Validated and standardised transaction data.
- **Gold:** Dimensional data models and analytics-ready fact data.

The original dataset contains 1,000,000 transaction records. It is divided into 50 batches of 20,000 records each.

**Current warehouse scope:** BATCH_01–03 have been loaded and validated in PostgreSQL, representing 60,000 transactions. The remaining batches have not yet been loaded into the warehouse.

## 2. Business Challenge

Transaction datasets can contain large volumes of records, inconsistent values, missing information and data-quality issues. Processing these datasets reliably requires controlled ingestion, validation, transformation and reconciliation.

This project addresses the challenge of building a repeatable transaction data pipeline that:

- Processes large datasets in manageable batches.
- Maintains traceability between source data and warehouse records.
- Supports idempotent loading to reduce duplicate records.
- Separates raw, transformed and analytics-ready data.
- Tracks batch processing and ETL execution.
- Provides business users with accessible transaction analytics.

## 3. Business Questions

The analytical layer and dashboard are designed to help investigate questions such as:

1. How do transaction volumes and outcomes change over time?
2. Which payment methods perform best?
3. What are the main transaction failure reasons?
4. How do refunds vary over time and across currencies?
5. Which countries contribute the most transaction activity?
6. How do customer ordering patterns differ?
7. Where are potential data-quality issues present?

## 4. Project Objectives

- Build a reproducible batch-processing workflow.
- Implement Google Sheets-based transaction ingestion.
- Develop a PostgreSQL Medallion data warehouse.
- Implement Bronze, Silver and Gold processing stages.
- Track ETL execution and batch-level processing status.
- Integrate Apache Airflow for manually triggered batch orchestration.
- Develop analytical SQL views.
- Build an interactive Apache Superset dashboard.
- Validate data quality and reconcile records across warehouse layers.

## 5. Architecture

### High-level architecture

```text
Original Transaction Dataset
          |
          v
   Python Data Profiling
          |
          v
   Split into 50 Batches
       (20,000 each)
          |
          v
       n8n Workflow
          |
          v
     Google Sheets
   - Transaction Data
   - Ingestion Control
          |
          v
  Google Sheets Extraction
     and Reconciliation
          |
          v
    PostgreSQL Warehouse
          |
          v
       Bronze Layer
          |
          v
       Silver Layer
          |
          v
        Gold Layer
          |
          v
     Analytics Views
          |
          v
    Apache Superset
          |
          v
 Transaction Analytics Dashboard

 Apache Airflow
     |
     +---- Manually triggers the selected batch ETL pipeline
```

### Medallion Architecture

| Layer | Schema | Responsibility |
|---|---|---|
| Bronze | `bronze` | Stores raw transaction records and load metadata. |
| Silver | `silver` | Stores transformed transactions and rejected records. |
| Gold | `gold` | Stores dimensional models and transaction facts. |
| Control | `control` | Tracks batch status and ETL execution. |
| Analytics | `analytics` | Provides analytical views for reporting. |

## 6. Technology Stack

| Tool | Usage |
|---|---|
| Python 3.12.7 | Data processing, validation and ETL |
| Pandas | Data manipulation and profiling |
| NumPy | Numerical operations |
| PostgreSQL 16 | Transaction data warehouse |
| SQL | Data modelling, transformation and analytics |
| n8n | Workflow-based batch ingestion |
| Google Sheets API | Intermediate data storage and ingestion control |
| Apache Airflow 2.10.5 | Manual batch ETL orchestration |
| Apache Superset 6.1.0 | Business intelligence and dashboards |
| Docker Desktop | Containerisation and service management |
| Git | Version control |
| Pytest | Python testing |

## 7. Repository Structure

```text
transaction-data-platform/
│
├── airflow/
│   ├── dags/
│   │   └── transaction_batch_etl.py
│   ├── config/
│   ├── logs/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── requirements.txt
│
├── credentials/
│
├── data/
│   ├── raw/
│   ├── batch/
│   └── processed/
│
├── docs/
│   ├── batch_processing.md
│   ├── data_quality_report.md
│   └── data_warehouse_design.md
│
├── etl/
│   ├── config.py
│   ├── database.py
│   ├── execution_tracker.py
│   ├── gold_loader.py
│   └── pipeline.py
│
├── ingestion/
│   ├── backfill_batch_metadata.py
│   ├── google_sheets_extractor.py
│   └── postgres_bronze_loader.py
│
├── reports/
│   └── profiling/
│
├── scripts/
│   ├── inspect_dataset.py
│   ├── profile_dataset.py
│   ├── profile_numeric_columns.py
│   ├── split_batches.py
│   ├── validate_batches.py
│   └── validate_business_rules.py
│
├── sql/
│   ├── analytics/
│   ├── bronze/
│   ├── control/
│   ├── database/
│   ├── gold/
│   ├── schemas/
│   └── silver/
│
├── superset/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── superset_config.py
│
├── tests/
│   ├── test_warehouse_connection.py
│   └── validate_extracted_batch.py
│
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── LICENSE
└── README.md
```

**Note:** Local datasets, credentials, environment files and generated runtime files are not intended to be committed to the repository.

## 8. Scope

### In Scope

- Transaction dataset profiling and validation.
- Splitting the source dataset into manageable batches.
- Google Sheets-based batch ingestion and control.
- PostgreSQL warehouse implementation.
- Bronze, Silver and Gold data processing.
- ETL execution tracking and batch metadata.
- Manual Airflow orchestration.
- Analytical SQL views.
- Apache Superset dashboard development.
- Data-quality analysis and reconciliation.

### Current Implementation Limitations

- Only BATCH_01–03 have been loaded into the PostgreSQL warehouse.
- The dashboard currently represents 60,000 transactions, not the complete 1,000,000-record source dataset.
- Airflow orchestration is manually triggered; the DAG does not automatically select and process all remaining batches.
- The Airflow DAG currently restricts its batch parameter to BATCH_01, BATCH_02 and BATCH_03.
- Full automated scheduling and processing of all 50 batches have not been established.

## 9. Key Findings and Data Quality

### Dataset Overview

| Metric | Value |
|---|---:|
| Original transaction records | 1,000,000 |
| Original columns | 18 |
| Total batches | 50 |
| Records per batch | 20,000 |
| Batches loaded into PostgreSQL | 3 |
| Bronze records | 60,000 |
| Silver records | 60,000 |
| Rejected Silver records | 0 |
| Gold fact records | 60,000 |

### Warehouse Validation

The first three batches have been reconciled across the warehouse layers.

- 60,000 Bronze records.
- 60,000 Silver records.
- 60,000 Gold fact records.
- 60,000 distinct transaction IDs in the Gold fact table.
- No rejected records in the current Silver load.
- No missing batch or source filename metadata in the current Bronze records.

### Refund Data Quality

The current three batches contain 162 transactions flagged for excess refunds:

| Batch | Flagged transactions |
|---|---:|
| BATCH_01 | 52 |
| BATCH_02 | 54 |
| BATCH_03 | 56 |
| **Total** | **162** |

These records are retained and flagged for data-quality investigation rather than automatically rejected.

An excess refund is a data-quality indicator and should not be interpreted as evidence of fraudulent activity.

### Analytical Considerations

- The dataset contains multiple currencies. Monetary values should not be aggregated across currencies without appropriate currency conversion.
- Currency filters should be used when interpreting financial metrics.
- Transaction failures should be analysed using the available status and error-code information.
- Data-quality indicators should be interpreted separately from business or fraud classifications.

## 10. Apache Superset Dashboard

**Dashboard:** Transaction Analytics Dashboard

The dashboard is built using PostgreSQL analytical views and currently covers the 60,000 transactions loaded from BATCH_01–03.

### Dashboard Sections

| Section | Chart placements |
|---|---:|
| Executive Overview | 5 |
| Transaction Trends | 3 |
| Payment Performance | 4 |
| Failure Analysis | 7 |
| Refund Analysis | 7 |
| Geographic Analysis | 7 |
| Customer & Order Behaviour | 7 |
| **Total** | **40** |

The daily refund trend is reused in the dashboard rather than duplicated.

### Dashboard Features

- Executive KPI overview.
- Daily transaction trends.
- Payment performance analysis.
- Transaction failure analysis.
- Refund analysis.
- Geographic transaction analysis.
- Customer and order behaviour.
- Date and currency dashboard filters.

## 11. How to Run the Project

### 11.1 Prerequisites

Install the following:

- Windows 10 or Windows 11.
- Python 3.12.
- Docker Desktop.
- Git.
- Google Cloud service account with appropriate Google Sheets API access.

The project has been developed and tested using Windows, Python 3.12.7 and Docker Desktop.

### 11.2 Clone the Repository

```powershell
git clone <https://github.com/tangchanthieng/transaction-data-platform>

cd transaction-data-platform
```

Replace the placeholder with the actual repository URL.

### 11.3 Create a Python Virtual Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

Install the Python dependencies:

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### 11.4 Configure Environment Variables

Create the root `.env` file using `.env.example` as a starting point.

```powershell
Copy-Item .env.example .env
```

Configure the required database and n8n settings.

The root environment configuration includes:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `N8N_ENCRYPTION_KEY`

Additional configuration is required for the Airflow and Superset services.

Airflow uses Google Sheets and warehouse environment variables, including:

- `GOOGLE_SHEETS_TRANSACTIONS_SPREADSHEET_ID`
- `GOOGLE_SHEETS_TRANSACTIONS_WORKSHEET`
- `GOOGLE_SHEETS_CONTROL_SPREADSHEET_ID`
- `GOOGLE_SHEETS_CONTROL_WORKSHEET`
- `GOOGLE_SERVICE_ACCOUNT_FILE`
- `WAREHOUSE_HOST`
- `WAREHOUSE_PORT`
- `WAREHOUSE_DATABASE`
- `WAREHOUSE_USER`
- `WAREHOUSE_PASSWORD`

The Google service account JSON file must be placed in the expected credentials directory.

Configure Superset's environment separately in `superset/.env`.

**Security:** Never commit `.env` files, service account JSON files, passwords, encryption keys or other credentials to Git.

### 11.5 Start PostgreSQL and n8n

From the repository root:

```powershell
docker compose up -d
```

Check service status:

```powershell
docker compose ps
```

Access n8n:

```text
http://localhost:5678
```

PostgreSQL is exposed locally on port `5432`.

### 11.6 Create the PostgreSQL Warehouse

Create the `transaction_warehouse` database and configure the schemas and warehouse objects.

The SQL scripts are organised under `sql/`.

Follow the execution sequence documented in `sql/README.md`:

1. Create the warehouse database.
2. Create the schemas.
3. Create Bronze tables.
4. Create Control tables.
5. Create Silver tables and transformation procedures.
6. Create Gold dimensions and fact tables.
7. Create analytics views.

The schemas include:

```text
bronze
control
silver
gold
analytics
```

### 11.7 Prepare and Validate Transaction Batches

Use the Python scripts in `scripts/` to inspect, profile, split and validate the source dataset.

The relevant scripts include:

```text
scripts/inspect_dataset.py
scripts/profile_dataset.py
scripts/profile_numeric_columns.py
scripts/split_batches.py
scripts/validate_batches.py
scripts/validate_business_rules.py
```

Run the scripts from the repository root using the Python interpreter in the virtual environment.

### 11.8 Run the ETL Pipeline

The ETL pipeline supports processing one selected batch.

Check the command options:

```powershell
python -m etl.pipeline --help
```

Run a selected batch:

```powershell
python -m etl.pipeline --batch-id BATCH_01
```

The pipeline executes the following stages:

1. Extract the selected batch from Google Sheets.
2. Reconcile extracted data with the source batch.
3. Load transaction records into Bronze.
4. Transform transactions into Silver.
5. Load Gold dimensions.
6. Load Gold fact transactions.
7. Record ETL execution status.

The pipeline expects a completed Google Sheets batch and the required credentials and database configuration.

### 11.9 Start Apache Airflow

From the repository root:

```powershell
docker compose -f airflow/docker-compose.yml up -d --build
```

Access the Airflow interface:

```text
http://localhost:8080
```

The DAG is named:

```text
transaction_batch_etl
```

It supports manual batch selection through its DAG parameter.

The current DAG configuration permits BATCH_01, BATCH_02 and BATCH_03.

### 11.10 Start Apache Superset

From the repository root:

```powershell
docker compose -f superset/docker-compose.yml up -d --build
```

Access Superset:

```text
http://localhost:8088
```

Configure the PostgreSQL connection and register the analytical datasets as required.

The current dashboard is named:

```text
Transaction Analytics Dashboard
```

### 11.11 Check Running Services

Check all running containers:

```powershell
docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
```

Expected services:

| Container | Service |
|---|---|
| `transaction_n8n_postgres` | PostgreSQL |
| `transaction_n8n` | n8n |
| `transaction_airflow` | Apache Airflow |
| `transaction_superset` | Apache Superset |

## 12. Documentation

Additional project documentation is available in the `docs/` directory:

- `batch_processing.md` — batch-processing design and workflow.
- `data_quality_report.md` — data-quality findings.
- `data_warehouse_design.md` — warehouse architecture and modelling.

SQL implementation details and execution order are documented in:

- `sql/README.md`

## 13. Future Improvements

Potential next development stages include:

- Extend warehouse processing to all 50 batches.
- Implement reliable selection of the next available batch.
- Improve automated batch scheduling and orchestration.
- Expand automated data-quality and reconciliation tests.
- Improve pipeline recovery and retry handling.
- Extend dashboard coverage as additional batches are loaded.
- Add operational monitoring for pipeline execution.

## 14. License

See the [LICENSE](LICENSE) file for licensing information.