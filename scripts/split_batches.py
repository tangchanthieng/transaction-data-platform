import argparse
import csv
import hashlib
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "transactions.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "batch"

DEFAULT_BATCH_SIZE = 20_000
DEFAULT_EXPECTED_RECORDS = 1_000_000


def calculate_sha256(file_path: Path) -> str:
    """Calculate the SHA-256 checksum of a file."""
    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def split_csv(
    input_file: Path,
    output_dir: Path,
    batch_size: int,
    expected_records: int,
    overwrite: bool = False,
) -> None:

    if not input_file.exists():
        raise FileNotFoundError(f"Source CSV not found: {input_file}")

    if batch_size <= 0:
        raise ValueError("Batch size must be greater than zero.")

    if expected_records <= 0:
        raise ValueError("Expected record count must be greater than zero.")

    if expected_records % batch_size != 0:
        raise ValueError(
            "Expected record count must be divisible by batch size "
            "for this project configuration."
        )

    output_dir.mkdir(parents=True, exist_ok=True)

    total_batches = expected_records // batch_size
    manifest_path = output_dir / "batch_manifest.csv"

    final_batch_paths = [
        output_dir / f"batch_{i:02d}.csv"
        for i in range(1, total_batches + 1)
    ]

    existing_files = [
        path for path in [manifest_path, *final_batch_paths]
        if path.exists()
    ]

    if existing_files and not overwrite:
        raise FileExistsError(
            "Batch output files already exist. "
            "Use --overwrite to replace them."
        )

    temp_dir = Path(
        tempfile.mkdtemp(prefix="batch_generation_", dir=output_dir)
    )

    generated_batches = []
    manifest_rows = []
    total_records = 0

    try:
        with input_file.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as source:

            reader = csv.reader(source)

            try:
                header = next(reader)
            except StopIteration:
                raise ValueError("The source CSV is empty.")

            if not header:
                raise ValueError("The source CSV has no column headers.")

            if len(header) != len(set(header)):
                raise ValueError("The source CSV contains duplicate headers.")

            batch_number = 1
            records_in_batch = 0
            batch_path = temp_dir / f"batch_{batch_number:02d}.csv"

            output_file = batch_path.open(
                "w",
                encoding="utf-8",
                newline=""
            )

            writer = csv.writer(output_file)
            writer.writerow(header)

            try:
                for row in reader:

                    if total_records >= expected_records:
                        raise ValueError(
                            f"Source contains more than {expected_records:,} records."
                        )

                    if len(row) != len(header):
                        raise ValueError(
                            f"Invalid row width near CSV record "
                            f"{total_records + 2}: expected {len(header)} "
                            f"columns, received {len(row)}."
                        )

                    writer.writerow(row)

                    total_records += 1
                    records_in_batch += 1

                    if records_in_batch == batch_size:
                        output_file.close()

                        generated_batches.append(batch_path)

                        batch_number += 1
                        records_in_batch = 0

                        if batch_number <= total_batches:
                            batch_path = (
                                temp_dir / f"batch_{batch_number:02d}.csv"
                            )

                            output_file = batch_path.open(
                                "w",
                                encoding="utf-8",
                                newline=""
                            )

                            writer = csv.writer(output_file)
                            writer.writerow(header)

                if records_in_batch > 0:
                    output_file.close()
                    generated_batches.append(batch_path)

            finally:
                if not output_file.closed:
                    output_file.close()

        if total_records != expected_records:
            raise ValueError(
                f"Record count mismatch. Expected {expected_records:,}, "
                f"but found {total_records:,}."
            )

        if len(generated_batches) != total_batches:
            raise ValueError(
                f"Batch count mismatch. Expected {total_batches}, "
                f"but generated {len(generated_batches)}."
            )

        # Build manifest after all batch files have been generated.
        created_at = datetime.now(timezone.utc).isoformat()

        for index, temp_path in enumerate(generated_batches, start=1):
            filename = f"batch_{index:02d}.csv"

            manifest_rows.append({
                "batch_id": f"BATCH_{index:02d}",
                "filename": filename,
                "record_count": batch_size,
                "status": "pending",
                "checksum": calculate_sha256(temp_path),
                "created_at": created_at,
            })

        temp_manifest = temp_dir / "batch_manifest.csv"

        with temp_manifest.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as manifest_file:

            fieldnames = [
                "batch_id",
                "filename",
                "record_count",
                "status",
                "checksum",
                "created_at",
            ]

            writer = csv.DictWriter(
                manifest_file,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(manifest_rows)

        # Publish completed files to the output directory.
        for index, temp_path in enumerate(generated_batches, start=1):
            destination = output_dir / f"batch_{index:02d}.csv"
            os.replace(temp_path, destination)

        os.replace(temp_manifest, manifest_path)

        print("\nBATCH GENERATION COMPLETED")
        print("-" * 45)
        print(f"Source file       : {input_file}")
        print(f"Output directory  : {output_dir}")
        print(f"Total records     : {total_records:,}")
        print(f"Batch size        : {batch_size:,}")
        print(f"Total batches     : {len(generated_batches)}")
        print(f"Manifest          : {manifest_path}")

        print("\nGenerated batches:")
        for row in manifest_rows:
            print(
                f"{row['filename']} | "
                f"{row['record_count']:,} records | "
                f"{row['status']}"
            )

    finally:
        # Remove temporary files and directory.
        for path in temp_dir.iterdir():
            path.unlink()

        temp_dir.rmdir()


def main():
    parser = argparse.ArgumentParser(
        description="Split a large transaction CSV into smaller batches."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Source CSV file."
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output directory for batch files."
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help="Number of data records per batch."
    )

    parser.add_argument(
        "--expected-records",
        type=int,
        default=DEFAULT_EXPECTED_RECORDS,
        help="Expected number of source data records."
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing generated batch files and manifest."
    )

    args = parser.parse_args()

    split_csv(
        input_file=args.input,
        output_dir=args.output,
        batch_size=args.batch_size,
        expected_records=args.expected_records,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()