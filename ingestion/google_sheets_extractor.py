
import argparse
import csv
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

EXPECTED_RECORDS = 20_000
CHUNK_SIZE = 5_000

TRANSACTION_HEADERS = [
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
    "batch_id",
    "source_filename",
]

CONTROL_HEADERS = [
    "batch_id",
    "filename",
    "expected_records",
    "appended_records",
    "status",
    "started_at",
    "completed_at",
    "error_message",
]


def normalize(value):
    if value is None:
        return ""
    return str(value).strip()


def quote_sheet_name(name):
    return "'" + name.replace("'", "''") + "'"


def get_configuration():
    load_dotenv(PROJECT_ROOT / ".env")

    config = {
        "transactions_id": os.getenv(
            "GOOGLE_SHEETS_TRANSACTIONS_SPREADSHEET_ID"
        ),
        "transactions_sheet": os.getenv(
            "GOOGLE_SHEETS_TRANSACTIONS_WORKSHEET",
            "master_sheet"
        ),
        "control_id": os.getenv(
            "GOOGLE_SHEETS_CONTROL_SPREADSHEET_ID"
        ),
        "control_sheet": os.getenv(
            "GOOGLE_SHEETS_CONTROL_WORKSHEET",
            "Sheet1"
        ),
        "credentials_file": os.getenv(
            "GOOGLE_SERVICE_ACCOUNT_FILE"
        ),
    }

    missing = [
        key for key, value in config.items()
        if not value
    ]

    if missing:
        raise ValueError(
            f"Missing configuration in .env: {missing}"
        )

    credentials_path = Path(config["credentials_file"])

    if not credentials_path.is_absolute():
        credentials_path = PROJECT_ROOT / credentials_path

    if not credentials_path.exists():
        raise FileNotFoundError(
            f"Credentials file not found: {credentials_path}"
        )

    config["credentials_path"] = credentials_path

    return config


def create_sheets_service(credentials_path):
    credentials = (
        service_account.Credentials
        .from_service_account_file(
            str(credentials_path),
            scopes=SCOPES
        )
    )

    return build(
        "sheets",
        "v4",
        credentials=credentials,
        cache_discovery=False
    )


def read_control_batch(service, config, batch_id):
    sheet = quote_sheet_name(config["control_sheet"])
    range_name = f"{sheet}!A1:H"

    response = (
        service.spreadsheets()
        .values()
        .get(
            spreadsheetId=config["control_id"],
            range=range_name,
            valueRenderOption="FORMATTED_VALUE"
        )
        .execute()
    )

    rows = response.get("values", [])

    if not rows:
        raise ValueError("The ingestion_control sheet is empty.")

    headers = rows[0]

    if headers != CONTROL_HEADERS:
        raise ValueError(
            "Unexpected ingestion_control headers.\n"
            f"Expected: {CONTROL_HEADERS}\n"
            f"Found: {headers}"
        )

    matching_rows = [
        row for row in rows[1:]
        if len(row) > 0 and normalize(row[0]) == batch_id
    ]

    if len(matching_rows) != 1:
        raise ValueError(
            f"Expected exactly one control row for {batch_id}; "
            f"found {len(matching_rows)}."
        )

    row = matching_rows[0]
    row += [""] * (len(CONTROL_HEADERS) - len(row))

    control = dict(zip(CONTROL_HEADERS, row))

    if normalize(control["status"]).lower() != "completed":
        raise ValueError(
            f"{batch_id} is not completed. "
            f"Current status: {control['status']}"
        )

    if int(float(control["expected_records"])) != EXPECTED_RECORDS:
        raise ValueError(
            f"{batch_id} has an unexpected expected_records value."
        )

    if int(float(control["appended_records"])) != EXPECTED_RECORDS:
        raise ValueError(
            f"{batch_id} has an unexpected appended_records value."
        )

    expected_filename = (
        f"batch_{batch_id[-2:]}.csv"
    )

    if normalize(control["filename"]) != expected_filename:
        raise ValueError(
            f"Unexpected filename for {batch_id}: "
            f"{control['filename']}"
        )

    print(f"[PASS] Control status: {control['status']}")
    print(f"[PASS] Expected records: {EXPECTED_RECORDS:,}")
    print(f"[PASS] Appended records: {EXPECTED_RECORDS:,}")

    return control

def extract_batch(service, config, batch_id):
    sheet = quote_sheet_name(config["transactions_sheet"])
    spreadsheet_id = config["transactions_id"]

    SCAN_CHUNK_SIZE = 10_000
    DATA_CHUNK_SIZE = 1_000

    extracted_rows = []
    seen_order_ids = set()

    # --------------------------------------------------
    # 1. Validate transaction spreadsheet headers
    # --------------------------------------------------

    header_response = (
        service.spreadsheets()
        .values()
        .get(
            spreadsheetId=spreadsheet_id,
            range=f"{sheet}!A1:T1",
            valueRenderOption="FORMATTED_VALUE"
        )
        .execute(num_retries=5)
    )

    header_rows = header_response.get("values", [])

    if not header_rows or header_rows[0] != TRANSACTION_HEADERS:
        raise ValueError(
            "Transaction spreadsheet headers do not match "
            "the expected 20-column structure."
        )

    # --------------------------------------------------
    # 2. Retrieve worksheet grid row count
    # --------------------------------------------------

    spreadsheet_metadata = (
        service.spreadsheets()
        .get(
            spreadsheetId=spreadsheet_id,
            fields="sheets.properties"
        )
        .execute(num_retries=5)
    )

    sheet_properties = next(
        (
            item["properties"]
            for item in spreadsheet_metadata["sheets"]
            if item["properties"]["title"]
            == config["transactions_sheet"]
        ),
        None
    )

    if sheet_properties is None:
        raise ValueError(
            "Transaction worksheet was not found."
        )

    grid_row_count = (
        sheet_properties["gridProperties"]["rowCount"]
    )

    print(f"Spreadsheet grid rows: {grid_row_count:,}")

    # --------------------------------------------------
    # 3. Scan column S only to locate the requested batch
    # --------------------------------------------------

    matching_row_numbers = []

    for start_row in range(
        2,
        grid_row_count + 1,
        SCAN_CHUNK_SIZE
    ):
        end_row = min(
            start_row + SCAN_CHUNK_SIZE - 1,
            grid_row_count
        )

        response = (
            service.spreadsheets()
            .values()
            .get(
                spreadsheetId=spreadsheet_id,
                range=f"{sheet}!S{start_row}:S{end_row}",
                valueRenderOption="UNFORMATTED_VALUE"
            )
            .execute(num_retries=5)
        )

        values = response.get("values", [])

        for index, row in enumerate(values):
            current_batch = (
                normalize(row[0]) if row else ""
            )

            if current_batch == batch_id:
                matching_row_numbers.append(
                    start_row + index
                )

        print(
            f"Scanned batch metadata rows "
            f"{start_row:,}–{end_row:,}; "
            f"found {len(matching_row_numbers):,} matches."
        )

    if len(matching_row_numbers) != EXPECTED_RECORDS:
        raise ValueError(
            f"{batch_id}: expected {EXPECTED_RECORDS:,} "
            f"matching rows in column S, found "
            f"{len(matching_row_numbers):,}."
        )

    print(
        f"[PASS] Located {len(matching_row_numbers):,} "
        f"rows for {batch_id}."
    )

    # --------------------------------------------------
    # 4. Group consecutive spreadsheet rows
    # --------------------------------------------------

    row_groups = []

    group_start = matching_row_numbers[0]
    previous_row = matching_row_numbers[0]

    for row_number in matching_row_numbers[1:]:
        if row_number == previous_row + 1:
            previous_row = row_number
        else:
            row_groups.append((group_start, previous_row))
            group_start = row_number
            previous_row = row_number

    row_groups.append((group_start, previous_row))

    # --------------------------------------------------
    # 5. Retrieve only matching transaction rows (A:T)
    # --------------------------------------------------

    for group_start, group_end in row_groups:
        for start_row in range(
            group_start,
            group_end + 1,
            DATA_CHUNK_SIZE
        ):
            end_row = min(
                start_row + DATA_CHUNK_SIZE - 1,
                group_end
            )

            range_name = (
                f"{sheet}!A{start_row}:T{end_row}"
            )

            response = (
                service.spreadsheets()
                .values()
                .get(
                    spreadsheetId=spreadsheet_id,
                    range=range_name,
                    valueRenderOption="UNFORMATTED_VALUE",
                    dateTimeRenderOption="FORMATTED_STRING"
                )
                .execute(num_retries=5)
            )

            rows = response.get("values", [])

            for row in rows:
                row = row + [""] * (20 - len(row))

                if len(row) != 20:
                    raise ValueError(
                        f"Unexpected column count at "
                        f"spreadsheet row {start_row}."
                    )

                current_batch = normalize(row[18])

                if current_batch != batch_id:
                    raise ValueError(
                        f"Unexpected batch_id in spreadsheet "
                        f"row {start_row}."
                    )

                order_id = normalize(row[1])

                if not order_id:
                    raise ValueError(
                        f"{batch_id} contains a blank order_id."
                    )

                if order_id in seen_order_ids:
                    raise ValueError(
                        f"{batch_id} contains duplicate "
                        f"order_id {order_id}."
                    )

                expected_filename = (
                    f"batch_{batch_id[-2:]}.csv"
                )

                if normalize(row[19]) != expected_filename:
                    raise ValueError(
                        f"Incorrect source_filename for "
                        f"order_id {order_id}."
                    )

                seen_order_ids.add(order_id)
                extracted_rows.append(row)

            print(
                f"Retrieved spreadsheet rows "
                f"{start_row:,}–{end_row:,}; "
                f"extracted {len(extracted_rows):,} records."
            )

    # --------------------------------------------------
    # 6. Final extraction checks
    # --------------------------------------------------

    if len(extracted_rows) != EXPECTED_RECORDS:
        raise ValueError(
            f"{batch_id}: expected {EXPECTED_RECORDS:,} "
            f"records, extracted {len(extracted_rows):,}."
        )

    print(
        f"[PASS] Unique order IDs: "
        f"{len(seen_order_ids):,}"
    )

    return extracted_rows

def reconcile_with_source(batch_id, extracted_rows):
    """
    Restore exact source strings for fields that Google Sheets
    may convert when storing numeric-looking values.
    """

    batch_number = batch_id[-2:]

    source_path = (
        PROJECT_ROOT
        / "data"
        / "batch"
        / f"batch_{batch_number}.csv"
    )

    if not source_path.exists():
        raise FileNotFoundError(
            f"Original source batch not found: {source_path}"
        )

    # Read the original CSV as strings.
    with source_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)

        required_columns = {
            "order_id",
            "created_at",
            "processed_at",
            "amount",
            "refunded_amount",
            "error_code",
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                "Original source CSV is missing required columns."
            )

        source_by_id = {}

        for source_row in reader:
            order_id = normalize(source_row["order_id"])

            if not order_id:
                raise ValueError(
                    "Original source CSV contains a blank order_id."
                )

            if order_id in source_by_id:
                raise ValueError(
                    f"Duplicate order_id in source CSV: {order_id}"
                )

            source_by_id[order_id] = source_row

    if len(source_by_id) != EXPECTED_RECORDS:
        raise ValueError(
            f"Expected {EXPECTED_RECORDS:,} source records, "
            f"found {len(source_by_id):,}."
        )

    extracted_by_id = {}

    for row in extracted_rows:
        order_id = normalize(row[1])

        if not order_id:
            raise ValueError(
                "Extracted data contains a blank order_id."
            )

        if order_id in extracted_by_id:
            raise ValueError(
                f"Duplicate extracted order_id: {order_id}"
            )

        extracted_by_id[order_id] = row

    source_ids = set(source_by_id)
    extracted_ids = set(extracted_by_id)

    missing_ids = source_ids - extracted_ids
    unexpected_ids = extracted_ids - source_ids

    if missing_ids or unexpected_ids:
        raise ValueError(
            "Source reconciliation failed. "
            f"Missing IDs: {len(missing_ids):,}; "
            f"unexpected IDs: {len(unexpected_ids):,}."
        )

    # Restore exact source representations.
    #
    # Column positions in the 20-column extracted CSV:
    # created_at       = column A = index 0
    # amount           = column H = index 7
    # processed_at     = column C = index 2
    # refunded_amount  = column O = index 14
    # error_code       = column R = index 17

    fields_to_restore = {
        "created_at": 0,
        "amount": 7,
        "processed_at": 2,
        "refunded_amount": 14,
        "error_code": 17,
}

    for order_id, extracted_row in extracted_by_id.items():
        source_row = source_by_id[order_id]

        for field_name, column_index in fields_to_restore.items():
            extracted_row[column_index] = source_row[field_name]

    print("\nSOURCE RECONCILIATION")
    print("[PASS] Source and extracted order IDs match.")
    print("[PASS] created_at and processed_at restored.")
    print("[PASS] amount, refunded_amount and error_code restored.")

    return extracted_rows

def save_csv(batch_id, rows, overwrite=False):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = (
        OUTPUT_DIR / f"transactions_{batch_id}.csv"
    )

    if output_path.exists() and not overwrite:
        raise FileExistsError(
            f"{output_path} already exists. "
            "Use --overwrite to replace it."
        )

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(TRANSACTION_HEADERS)
        writer.writerows(rows)

    print("\nEXTRACTION COMPLETED")
    print(f"Batch: {batch_id}")
    print(f"Records: {len(rows):,}")
    print(f"Output: {output_path}")

    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Extract one completed batch from Google Sheets."
    )

    parser.add_argument(
        "--batch-id",
        required=True,
        help="Batch to extract, e.g. BATCH_01"
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing extracted CSV."
    )

    args = parser.parse_args()

    batch_id = args.batch_id.upper().strip()

    if not re.fullmatch(r"BATCH_\d{2}", batch_id):
        raise ValueError(
            "Invalid batch ID. Example: BATCH_01"
        )

    config = get_configuration()

    service = create_sheets_service(
        config["credentials_path"]
    )

    print(f"Starting extraction for {batch_id}\n")

    read_control_batch(service, config, batch_id)

    rows = extract_batch(
    service,
    config,
    batch_id
)

    rows = reconcile_with_source(
    batch_id,
    rows
)

    save_csv(
    batch_id,
    rows,
    overwrite=args.overwrite
)


if __name__ == "__main__":
    main()