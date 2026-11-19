import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

SOURCE_FILE = BASE_DIR / "data" / "raw" / "transactions.csv"

CHUNK_SIZE = 50_000

total_records = 0

for chunk in pd.read_csv(SOURCE_FILE, chunksize=CHUNK_SIZE):

    total_records += len(chunk)

    print(f"Processed: {total_records:,}")

print(f"\nTotal records: {total_records:,}")