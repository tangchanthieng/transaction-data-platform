import csv
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parents[1]

# Actual source dataset
SOURCE_FILE = BASE_DIR / "data" / "raw" / "transactions.csv"

# Expected dataset columns
EXPECTED_COLUMNS = [
    "created_at",
    "order_id",
    "processed_at",
    "order_type",
    "user_id",
    "ip_country",
    "currency",
    "amount",
    "payment_method",
    "order_payment_type",
    "bin_country",
    "bank_id",
    "psp_id",
    "has_refund",
    "refunded_amount",
    "is_secured",
    "status",
    "error_code",
]


def inspect_dataset():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {SOURCE_FILE}"
        )

    row_count = 0
    sample_rows = []

    with SOURCE_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        actual_columns = reader.fieldnames

        if actual_columns is None:
            raise ValueError("CSV file is empty or has no header.")

        print("=" * 65)
        print("TRANSACTION DATASET INSPECTION")
        print("=" * 65)

        print(f"\nSource file: {SOURCE_FILE}")
        print(f"Number of columns: {len(actual_columns)}")

        print("\nActual column names:")

        for column in actual_columns:
            print(f"- {column}")

        print("\nColumn validation:")

        missing_columns = set(EXPECTED_COLUMNS) - set(actual_columns)
        unexpected_columns = set(actual_columns) - set(EXPECTED_COLUMNS)

        print("Expected columns match:",
              actual_columns == EXPECTED_COLUMNS)

        print("Missing columns:", sorted(missing_columns))
        print("Unexpected columns:", sorted(unexpected_columns))

        print("\nReading records...")

        for row in reader:

            row_count += 1

            if len(sample_rows) < 5:
                sample_rows.append(row)

    print("\n" + "=" * 65)
    print("DATASET SUMMARY")
    print("=" * 65)

    print(f"Total records: {row_count:,}")
    print(f"Total columns: {len(actual_columns)}")

    print("\nExpected record count: 1,000,000")
    print("Record count validation:",
          row_count == 1_000_000)

    print("\nFirst five records:")

    for index, row in enumerate(sample_rows, start=1):
        print(f"\nRecord {index}:")
        for column, value in row.items():
            print(f"  {column}: {value}")

    print("\nInspection completed.")


if __name__ == "__main__":
    inspect_dataset()