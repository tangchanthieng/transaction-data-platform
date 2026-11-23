import argparse
import csv
import hashlib
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_SOURCE = PROJECT_ROOT / "data" / "raw" / "transactions.csv"
DEFAULT_BATCH_DIR = PROJECT_ROOT / "data" / "batch"

EXPECTED_RECORDS = 1_000_000
EXPECTED_BATCH_SIZE = 20_000
EXPECTED_BATCH_COUNT = 50
ID_COLUMN = "order_id"


def calculate_sha256(file_path: Path) -> str:
    """Calculate SHA-256 checksum for a file."""
    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def read_csv_header(file_path: Path) -> list[str]:
    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.reader(file)

        try:
            return next(reader)
        except StopIteration:
            raise ValueError(f"CSV file is empty: {file_path}")


def load_manifest(manifest_path: Path) -> dict:
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Manifest not found: {manifest_path}"
        )

    manifest = {}

    with manifest_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        required_columns = {
            "batch_id",
            "filename",
            "record_count",
            "status",
            "checksum",
            "created_at",
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                "Manifest is missing required columns."
            )

        for row in reader:
            filename = row["filename"]

            if filename in manifest:
                raise ValueError(
                    f"Duplicate manifest entry: {filename}"
                )

            manifest[filename] = row

    return manifest


def validate_batches(
    source_file: Path,
    batch_dir: Path,
) -> None:

    print("\nSTARTING BATCH VALIDATION")
    print("=" * 55)

    if not source_file.exists():
        raise FileNotFoundError(
            f"Source file not found: {source_file}"
        )

    if not batch_dir.exists():
        raise FileNotFoundError(
            f"Batch directory not found: {batch_dir}"
        )

    # Obtain the expected header from the original source.
    expected_header = read_csv_header(source_file)

    if ID_COLUMN not in expected_header:
        raise ValueError(
            f"Required column '{ID_COLUMN}' not found."
        )

    id_index = expected_header.index(ID_COLUMN)

    # Load batch manifest.
    manifest_path = batch_dir / "batch_manifest.csv"
    manifest = load_manifest(manifest_path)

    expected_filenames = {
        f"batch_{i:02d}.csv"
        for i in range(1, EXPECTED_BATCH_COUNT + 1)
    }

    actual_filenames = {
        path.name
        for path in batch_dir.glob("batch_[0-9][0-9].csv")
    }

    missing_files = expected_filenames - actual_filenames
    unexpected_files = actual_filenames - expected_filenames

    if missing_files:
        raise ValueError(
            f"Missing batch files: {sorted(missing_files)}"
        )

    if unexpected_files:
        raise ValueError(
            f"Unexpected batch files: {sorted(unexpected_files)}"
        )

    if set(manifest) != expected_filenames:
        raise ValueError(
            "Manifest filenames do not match the expected 50 batches."
        )

    print("[PASS] All 50 expected batch files exist.")
    print("[PASS] Manifest contains all 50 expected batches.")

    total_records = 0
    all_order_ids = set()
    duplicate_ids = set()
    missing_ids = 0
    failed_checksums = []
    failed_batch_counts = []
    failed_headers = []
    failed_row_widths = []

    # Validate each batch.
    for batch_number in range(1, EXPECTED_BATCH_COUNT + 1):

        filename = f"batch_{batch_number:02d}.csv"
        batch_path = batch_dir / filename
        manifest_row = manifest[filename]

        if manifest_row["batch_id"] != f"BATCH_{batch_number:02d}":
            raise ValueError(
                f"Incorrect batch_id in manifest for {filename}."
            )

        if manifest_row["status"] != "pending":
            raise ValueError(
                f"Unexpected initial status for {filename}: "
                f"{manifest_row['status']}"
            )

        # Verify checksum.
        actual_checksum = calculate_sha256(batch_path)
        expected_checksum = manifest_row["checksum"]

        if actual_checksum != expected_checksum:
            failed_checksums.append(filename)

        batch_count = 0

        with batch_path.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:

            reader = csv.reader(file)

            try:
                batch_header = next(reader)
            except StopIteration:
                raise ValueError(f"Empty batch file: {filename}")

            if batch_header != expected_header:
                failed_headers.append(filename)

            for row in reader:

                batch_count += 1
                total_records += 1

                if len(row) != len(expected_header):
                    failed_row_widths.append(
                        f"{filename}, row {batch_count + 1}"
                    )
                    continue

                order_id = row[id_index].strip()

                if not order_id:
                    missing_ids += 1
                    continue

                if order_id in all_order_ids:
                    duplicate_ids.add(order_id)
                else:
                    all_order_ids.add(order_id)

        if batch_count != EXPECTED_BATCH_SIZE:
            failed_batch_counts.append(
                f"{filename}: {batch_count:,} records"
            )

        if int(manifest_row["record_count"]) != batch_count:
            failed_batch_counts.append(
                f"{filename}: manifest says "
                f"{manifest_row['record_count']}, "
                f"actual is {batch_count}"
            )

        print(
            f"[CHECKED] {filename}: "
            f"{batch_count:,} records"
        )

    # Final validation results.
    print("\nVALIDATION SUMMARY")
    print("=" * 55)

    checks = {
        "Total records": total_records == EXPECTED_RECORDS,
        "Total unique order IDs": (
            len(all_order_ids) == EXPECTED_RECORDS
        ),
        "Missing order IDs": missing_ids == 0,
        "Duplicate order IDs": len(duplicate_ids) == 0,
        "Batch record counts": len(failed_batch_counts) == 0,
        "Column headers": len(failed_headers) == 0,
        "Row column counts": len(failed_row_widths) == 0,
        "SHA-256 checksums": len(failed_checksums) == 0,
    }

    for check_name, passed in checks.items():
        result = "PASS" if passed else "FAIL"
        print(f"[{result}] {check_name}")

    print(f"\nTotal records processed : {total_records:,}")
    print(f"Unique order IDs        : {len(all_order_ids):,}")
    print(f"Missing order IDs       : {missing_ids:,}")
    print(f"Duplicate order IDs     : {len(duplicate_ids):,}")

    if failed_checksums:
        print("\nChecksum failures:", failed_checksums)

    if failed_batch_counts:
        print("\nBatch count failures:", failed_batch_counts)

    if failed_headers:
        print("\nHeader failures:", failed_headers)

    if failed_row_widths:
        print("\nRow width failures:", failed_row_widths[:10])

    if duplicate_ids:
        print("\nDuplicate order IDs:", list(duplicate_ids)[:10])

    if not all(checks.values()):
        raise SystemExit(
            "\nVALIDATION FAILED. Investigate the reported issues."
        )

    print("\nALL BATCH VALIDATION CHECKS PASSED.")


def main():
    parser = argparse.ArgumentParser(
        description="Validate generated transaction CSV batches."
    )

    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help="Original source CSV."
    )

    parser.add_argument(
        "--batch-dir",
        type=Path,
        default=DEFAULT_BATCH_DIR,
        help="Directory containing generated batches."
    )

    args = parser.parse_args()

    validate_batches(
        source_file=args.source,
        batch_dir=args.batch_dir,
    )


if __name__ == "__main__":
    main()