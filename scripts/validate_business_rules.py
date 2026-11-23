from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_FILE = BASE_DIR / "data" / "raw" / "transactions.csv"

payment_type_table = pd.crosstab(
    index=[],
    columns=[]
)

# Accumulate cross-tabulations across chunks
order_type_counts = pd.DataFrame()
status_error_counts = pd.DataFrame()
currency_stats = []

for chunk in pd.read_csv(
    SOURCE_FILE,
    dtype=str,
    keep_default_na=False,
    chunksize=50_000,
    encoding="utf-8-sig"
):
    chunk["order_payment_type"] = (
        chunk["order_payment_type"].replace("", "(Missing)")
    )

    chunk["error_code"] = (
        chunk["error_code"].replace("", "(Missing)")
    )

    chunk["amount"] = pd.to_numeric(
        chunk["amount"], errors="coerce"
    )

    # First-time vs recurring payment type
    current = pd.crosstab(
        chunk["order_type"],
        chunk["order_payment_type"]
    )

    order_type_counts = (
        order_type_counts.add(current, fill_value=0)
        if not order_type_counts.empty else current
    )

    # Transaction status vs error code
    current_errors = pd.crosstab(
        chunk["status"],
        chunk["error_code"]
    )

    status_error_counts = (
        status_error_counts.add(current_errors, fill_value=0)
        if not status_error_counts.empty else current_errors
    )

    # Amount statistics by currency
    grouped = chunk.groupby("currency")["amount"].agg(
        ["count", "sum", "mean", "min", "max"]
    )

    currency_stats.append(grouped)


print("\nORDER TYPE VS PAYMENT TYPE")
print(order_type_counts.to_string())

print("\nSTATUS VS ERROR CODE")
print(status_error_counts.to_string())

# Combine currency aggregates
currency_df = pd.concat(currency_stats)

currency_summary = currency_df.groupby(level=0).agg({
    "count": "sum",
    "sum": "sum",
    "min": "min",
    "max": "max"
})

# Weighted average across chunks
currency_means = (
    currency_df["mean"] * currency_df["count"]
).groupby(level=0).sum()

currency_counts = currency_df["count"].groupby(level=0).sum()

currency_summary["mean"] = (
    currency_means / currency_counts
)

print("\nAMOUNT STATISTICS BY CURRENCY")
print(currency_summary.to_string())

# Export results
output_dir = BASE_DIR / "reports" / "profiling"

order_type_counts.to_csv(
    output_dir / "order_type_payment_type.csv"
)

status_error_counts.to_csv(
    output_dir / "status_error_code.csv"
)

currency_summary.to_csv(
    output_dir / "currency_statistics.csv"
)

print("\nValidation reports exported successfully.")