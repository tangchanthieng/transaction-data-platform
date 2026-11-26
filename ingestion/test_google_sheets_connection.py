
import os
from pathlib import Path

import google.auth
from dotenv import load_dotenv
from googleapiclient.discovery import build


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def main():

    credentials_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")

    spreadsheets = {
        "transactions": {
            "id": os.getenv(
                "GOOGLE_SHEETS_TRANSACTIONS_SPREADSHEET_ID"
            ),
            "worksheet": os.getenv(
                "GOOGLE_SHEETS_TRANSACTIONS_WORKSHEET"
            ),
        },
        "ingestion_control": {
            "id": os.getenv(
                "GOOGLE_SHEETS_CONTROL_SPREADSHEET_ID"
            ),
            "worksheet": os.getenv(
                "GOOGLE_SHEETS_CONTROL_WORKSHEET"
            ),
        },
    }

    if not credentials_file:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_FILE is not set")

    credentials_path = PROJECT_ROOT / credentials_file

    if not credentials_path.is_file():
        raise FileNotFoundError(
            f"Credentials not found: {credentials_path}"
        )

    credentials, _ = google.auth.load_credentials_from_file(
        str(credentials_path),
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets.readonly"
        ],
    )

    service = build(
        "sheets",
        "v4",
        credentials=credentials,
        cache_discovery=False,
    )

    for name, config in spreadsheets.items():

        spreadsheet_id = config["id"]
        worksheet_name = config["worksheet"]

        if not spreadsheet_id or not worksheet_name:
            raise ValueError(
                f"Missing configuration for {name}"
            )

        response = service.spreadsheets().get(
            spreadsheetId=spreadsheet_id,
            fields="properties.title,sheets.properties.title",
        ).execute()

        title = response["properties"]["title"]

        worksheets = [
            sheet["properties"]["title"]
            for sheet in response.get("sheets", [])
        ]

        if worksheet_name not in worksheets:
            raise ValueError(
                f"Worksheet '{worksheet_name}' not found "
                f"in spreadsheet '{title}'. "
                f"Available worksheets: {worksheets}"
            )

        print(f"\n{name.upper()}")
        print(f"Spreadsheet: {title}")
        print(f"Worksheet: {worksheet_name}")
        print("Access: Successful")

    print("\nBoth spreadsheets and worksheets verified.")


if __name__ == "__main__":
    main()