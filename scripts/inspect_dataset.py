
import csv
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parents[1]

SOURCE_FILE = BASE_DIR / "data" / "raw" / "transactions.csv"


def inspect_dataset():
    
    if not SOURCE_FILE.exists(): # check if the source file exists
        raise FileNotFoundError(SOURCE_FILE)

    with SOURCE_FILE.open("r", encoding="utf-8-sig", newline="") as file: # open the source file
        reader = csv.DictReader(file)
        columns = reader.fieldnames

        if columns is None:
            raise ValueError("CSV file has no header row")

        print(f"\nNumber of columns: {len(columns)}")
        print("\nColumn names:")

        for column in columns:
            print(f"- {column}")

        row_count = 0
        sample_rows = []

        for row in reader:
            row_count += 1

            if len(sample_rows) < 5: # collect the first five rows for inspection
                sample_rows.append(row)

    print(f"\nTotal records: {row_count}")

    print("\nFirst five records:")

    for row in sample_rows:
        print(row)

    print("\nExpected records: 1,000,000")
    print(f"Record count check: {row_count == 1_000_000}")


if __name__ == "__main__":
    inspect_dataset()
