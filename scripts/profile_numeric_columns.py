
import pandas as pd
from decimal import Decimal

file_path = "data/raw/transactions.csv"

# Read all values as strings to preserve their original representation
df = pd.read_csv(
    file_path,
    dtype=str,
    keep_default_na=False
)

for column in ["amount", "refunded_amount"]:
    values = [
        Decimal(value.strip())
        for value in df[column]
        if value.strip()
    ]

    decimal_places = []
    for value in values:
        exponent = value.as_tuple().exponent
        decimal_places.append(max(0, -exponent) if isinstance(exponent, int) else 0)

    print(f"\nColumn: {column}")
    print(f"Minimum: {min(values)}")
    print(f"Maximum: {max(values)}")
    print(f"Maximum decimal places: {max(decimal_places)}")

    # Show original CSV values containing more than 2 decimal places
    unusual_values = [
        str(value)
        for value, places in zip(values, decimal_places)
        if places > 2
    ]

    print(f"Values with more than 2 decimal places: {len(unusual_values)}")
    print("Examples:", unusual_values[:10])