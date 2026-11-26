
import csv
import argparse
from pathlib import Path
from collections import defaultdict

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ORIGINAL_COLUMNS = [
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


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def normalize(value):
    if value is None:
        return ""
    return str(value).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--batch-id",
        required=True,
        help="Example: BATCH_01"
    )
    args = parser.parse_args()

    batch_id = args.batch_id.upper().strip()

    batch_number = batch_id[-2:]

    source_path = (
        PROJECT_ROOT / "data" / "batch"
        / f"batch_{batch_number}.csv"
    )

    extracted_path = (
        PROJECT_ROOT / "data" / "processed"
        / f"transactions_{batch_id}.csv"
    )

    source_rows = read_csv(source_path)
    extracted_rows = read_csv(extracted_path)

    print(f"Batch: {batch_id}")
    print(f"Source records: {len(source_rows):,}")
    print(f"Extracted records: {len(extracted_rows):,}")

    source_by_id = {
        normalize(row["order_id"]): row
        for row in source_rows
    }

    extracted_by_id = {
        normalize(row["order_id"]): row
        for row in extracted_rows
    }

    source_ids = set(source_by_id)
    extracted_ids = set(extracted_by_id)

    print(f"Missing IDs: {len(source_ids - extracted_ids):,}")
    print(f"Unexpected IDs: {len(extracted_ids - source_ids):,}")

    mismatches = defaultdict(list)

    for order_id in sorted(source_ids & extracted_ids):
        source = source_by_id[order_id]
        extracted = extracted_by_id[order_id]

        for column in ORIGINAL_COLUMNS:
            source_value = normalize(source.get(column))
            extracted_value = normalize(extracted.get(column))

            if source_value != extracted_value:
                mismatches[column].append(
                    (order_id, source_value, extracted_value)
                )

    print("\nFIELD-BY-FIELD COMPARISON")
    print("-" * 60)

    for column in ORIGINAL_COLUMNS:
        count = len(mismatches[column])
        print(f"{column}: {count:,} mismatches")

        for order_id, source_value, extracted_value in (
            mismatches[column][:3]
        ):
            print(f"  order_id: {order_id}")
            print(f"  source:   {source_value!r}")
            print(f"  extracted:{extracted_value!r}")

    metadata_errors = sum(
        normalize(row.get("batch_id")) != batch_id
        or normalize(row.get("source_filename"))
        != f"batch_{batch_number}.csv"
        for row in extracted_rows
    )

    print(f"\nMetadata errors: {metadata_errors:,}")

    if (
        len(source_rows) == len(extracted_rows)
        and len(source_ids) == len(source_rows)
        and len(extracted_ids) == len(extracted_rows)
        and source_ids == extracted_ids
        and not any(mismatches.values())
        and metadata_errors == 0
    ):
        print("\nALL FIELD-LEVEL VALIDATION CHECKS PASSED")
    else:
        print("\nVALIDATION NEEDS INVESTIGATION")


if __name__ == "__main__":
    main()