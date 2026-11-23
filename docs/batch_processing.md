# Batch Processing and Validation

## 1. Overview

This stage prepares the original transaction dataset for automated batch ingestion.

The source dataset contains 1,000,000 transaction records. Python is used to divide the dataset into 50 smaller CSV files, each containing 20,000 records.

The generated batches will subsequently be processed by n8n and loaded into Google Sheets before extraction into PostgreSQL.

## 2. Source Dataset

| Attribute | Value |
|---|---|
| Source file | `data/raw/transactions.csv` |
| Total records | 1,000,000 |
| Total columns | 18 |
| Unique order IDs | 1,000,000 |
| Batch size | 20,000 |
| Expected batches | 50 |

## 3. Batch Generation

**Script:** `scripts/split_batches.py`

The script performs the following operations:

1. Reads the original CSV dataset.
2. Validates the CSV structure.
3. Splits records into batches of 20,000.
4. Generates sequential filenames from `batch_01.csv` to `batch_50.csv`.
5. Preserves the original column names and order.
6. Calculates a SHA-256 checksum for each batch.
7. Generates a batch manifest.

### Output structure

```text
data/
├── raw/
│   └── transactions.csv
└── batch/
    ├── batch_01.csv
    ├── batch_02.csv
    ├── ...
    ├── batch_50.csv
    └── batch_manifest.csv
```

## 4. Batch Manifest

The manifest records the metadata of every generated batch.

| Field | Description |
|---|---|
| batch_id | Unique batch identifier |
| filename | Batch CSV filename |
| record_count | Number of transaction records |
| status | Initial processing status |
| checksum | SHA-256 file checksum |
| created_at | Batch generation timestamp |

All batches initially have the status `pending`.

The local manifest supports batch preparation and verification. PostgreSQL's `control` schema will later become the central ingestion tracking mechanism.

## 5. Batch Integrity Validation

**Script:** `scripts/validate_batches.py`

The validation script checks:

- Existence of all 50 expected batch files.
- Correct number of records in each batch.
- Consistency of CSV headers with the original dataset.
- Correct number of columns in each data row.
- Completeness and uniqueness of `order_id`.
- Consistency between manifest metadata and actual files.
- SHA-256 checksum integrity.

## 6. Validation Results

| Validation Metric | Expected | Actual |
|---|---:|---:|
| Total records | 1,000,000 | 1,000,000 |
| Total batch files | 50 | 50 |
| Records per batch | 20,000 | 20,000 |
| Unique order IDs | 1,000,000 | 1,000,000 |
| Missing order IDs | 0 | 0 |
| Duplicate order IDs | 0 | 0 |
| Checksum mismatches | 0 | 0 |

**Overall result: ALL BATCH VALIDATION CHECKS PASSED.**

## 7. Execution Commands

Generate batches:

```powershell
python scripts/split_batches.py
```

Validate batches:

```powershell
python scripts/validate_batches.py
```

Replace existing batches when necessary:

```powershell
python scripts/split_batches.py --overwrite
```

## 8. Next Stage

The next stage will implement automated batch ingestion using n8n.

The workflow will automatically identify the next pending batch, append its records to the existing Google Sheets dataset, and trigger the subsequent data extraction and ETL process.

The long-term ingestion tracking mechanism will be maintained in PostgreSQL.
