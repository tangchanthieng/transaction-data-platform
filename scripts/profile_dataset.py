
import json
from collections import Counter
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

SOURCE_FILE = BASE_DIR / "data" / "raw" / "transactions.csv"

OUTPUT_DIR = BASE_DIR / "reports" / "profiling"

CHUNK_SIZE = 50_000

EXPECTED_RECORDS = 1_000_000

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


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def clean_text(series):
    """Convert blank strings into missing values."""
    return series.astype("string").str.strip().replace("", pd.NA)


def parse_boolean(series):
    """Convert common boolean representations into True/False."""
    values = clean_text(series).str.lower()

    return values.map({
        "true": True,
        "false": False,
        "1": True,
        "0": False,
        "yes": True,
        "no": False,
    })


# ============================================================
# 3. INITIALISE PROFILING VARIABLES
# ============================================================

def profile_dataset():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(SOURCE_FILE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 65)
    print("TRANSACTION DATASET PROFILING")
    print("=" * 65)

    print(f"Source: {SOURCE_FILE}")
    print(f"Chunk size: {CHUNK_SIZE:,}")

    total_records = 0

    missing_counts = Counter()
    categorical_counts = {}
    
    seen_order_ids = set()
    duplicate_order_ids = 0
    null_order_ids = 0

    numeric_stats = {
        "amount": {
            "count": 0,
            "invalid": 0,
            "sum": 0.0,
            "min": None,
            "max": None,
        },
        "refunded_amount": {
            "count": 0,
            "invalid": 0,
            "sum": 0.0,
            "min": None,
            "max": None,
        },
    }

    negative_amounts = 0
    negative_refunds = 0

    invalid_timestamps = {
        "created_at": 0,
        "processed_at": 0,
    }

    invalid_processing_times = 0
    processing_time_count = 0
    processing_time_sum = 0.0
    processing_time_min = None
    processing_time_max = None

    refund_indicator_mismatches = 0

    success_count = 0
    failure_count = 0

    boolean_counts = {
        "has_refund": Counter(),
        "is_secured": Counter(),
    }

    categorical_columns = [
        "order_type",
        "ip_country",
        "currency",
        "payment_method",
        "order_payment_type",
        "bin_country",
        "psp_id",
        "status",
        "error_code",
    ]

    # ========================================================
    # 4. READ CSV IN CHUNKS
    # ========================================================

    reader = pd.read_csv(
        SOURCE_FILE,
        dtype=str,
        keep_default_na=False,
        chunksize=CHUNK_SIZE,
        encoding="utf-8-sig",
    )

    for chunk_number, chunk in enumerate(reader, start=1):

        print(f"\nProcessing chunk {chunk_number}...")

        total_records += len(chunk)

        # ----------------------------------------------------
        # 4.1 Missing values
        # ----------------------------------------------------

        for column in chunk.columns:

            values = clean_text(chunk[column])

            missing_counts[column] += int(values.isna().sum())

        # ----------------------------------------------------
        # 4.2 Order ID uniqueness
        # ----------------------------------------------------

        order_ids = clean_text(chunk["order_id"])

        null_order_ids += int(order_ids.isna().sum())

        for order_id in order_ids.dropna():

            if order_id in seen_order_ids:
                duplicate_order_ids += 1
            else:
                seen_order_ids.add(order_id)

        # ----------------------------------------------------
        # 4.3 Numeric analysis
        # ----------------------------------------------------

        numeric_columns = [
            "amount",
            "refunded_amount",
        ]

        for column in numeric_columns:

            raw_values = clean_text(chunk[column])

            numeric_values = pd.to_numeric(
                raw_values,
                errors="coerce"
            )

            stats = numeric_stats[column]

            stats["invalid"] += int(
                (raw_values.notna() & numeric_values.isna()).sum()
            )

            valid_values = numeric_values.dropna()

            if not valid_values.empty:

                stats["count"] += len(valid_values)

                stats["sum"] += float(valid_values.sum())

                current_min = float(valid_values.min())
                current_max = float(valid_values.max())

                if stats["min"] is None:
                    stats["min"] = current_min
                    stats["max"] = current_max
                else:
                    stats["min"] = min(stats["min"], current_min)
                    stats["max"] = max(stats["max"], current_max)

        negative_amounts += int(
            (
                pd.to_numeric(
                    chunk["amount"],
                    errors="coerce"
                ) < 0
            ).sum()
        )

        negative_refunds += int(
            (
                pd.to_numeric(
                    chunk["refunded_amount"],
                    errors="coerce"
                ) < 0
            ).sum()
        )

        # ----------------------------------------------------
        # 4.4 Transaction status
        # ----------------------------------------------------

        status = clean_text(chunk["status"]).str.lower()

        success_count += int((status == "success").sum())
        failure_count += int((status == "fail").sum())

        # ----------------------------------------------------
        # 4.5 Categorical distributions
        # ----------------------------------------------------

        for column in categorical_columns:

            values = clean_text(chunk[column]).fillna("(Missing)")

            if column not in categorical_counts:
                categorical_counts[column] = Counter()

            categorical_counts[column].update(
                values.value_counts().to_dict()
            )

        # ----------------------------------------------------
        # 4.6 Boolean analysis
        # ----------------------------------------------------

        for column in ["has_refund", "is_secured"]:

            parsed = parse_boolean(chunk[column])

            boolean_counts[column].update(
                parsed.map({
                    True: "True",
                    False: "False",
                }).fillna("Invalid/Unknown").value_counts().to_dict()
            )

        # ----------------------------------------------------
        # 4.7 Timestamp validation
        # ----------------------------------------------------

        created = pd.to_datetime(
            chunk["created_at"],
            errors="coerce"
        )

        processed = pd.to_datetime(
            chunk["processed_at"],
            errors="coerce"
        )

        invalid_timestamps["created_at"] += int(
            created.isna().sum()
        )

        invalid_timestamps["processed_at"] += int(
            processed.isna().sum()
        )

        durations = (
            processed - created
        ).dt.total_seconds()

        invalid_processing_times += int(
            (durations < 0).sum()
        )

        valid_durations = durations.dropna()

        if not valid_durations.empty:

            processing_time_count += len(valid_durations)

            processing_time_sum += float(
                valid_durations.sum()
            )

            current_min = float(valid_durations.min())
            current_max = float(valid_durations.max())

            if processing_time_min is None or processing_time_max is None:
                processing_time_min = current_min
                processing_time_max = current_max
            else:
                processing_time_min = min(
                    processing_time_min,
                    current_min
                )

                processing_time_max = max(
                    processing_time_max,
                    current_max
                )

        # ----------------------------------------------------
        # 4.8 Refund consistency
        # ----------------------------------------------------

        has_refund = parse_boolean(chunk["has_refund"])

        refunded_amount = pd.to_numeric(
            chunk["refunded_amount"],
            errors="coerce"
        )

        comparable = has_refund.notna() & refunded_amount.notna()

        mismatch = (
            (has_refund == True) & (refunded_amount <= 0)
        ) | (
            (has_refund == False) & (refunded_amount > 0)
        )

        refund_indicator_mismatches += int(
            (comparable & mismatch).sum()
        )

    # ========================================================
    # 5. CALCULATE SUMMARY STATISTICS
    # ========================================================

    amount_stats = {}

    for column, stats in numeric_stats.items():

        amount_stats[column] = {
            "valid_count": stats["count"],
            "invalid_count": stats["invalid"],
            "total": stats["sum"],
            "minimum": stats["min"],
            "maximum": stats["max"],
            "average": (
                stats["sum"] / stats["count"]
                if stats["count"] else None
            ),
        }

    transaction_value_by_currency = {}

    if "currency" in categorical_counts:
        # Note: currency totals require a separate aggregation.
        # They are calculated in the additional step below.
        pass

    summary = {
        "dataset": str(SOURCE_FILE),
        "total_records": total_records,
        "expected_records": EXPECTED_RECORDS,
        "record_count_matches": total_records == EXPECTED_RECORDS,
        "total_columns": len(EXPECTED_COLUMNS),
        "chunk_size": CHUNK_SIZE,

        "uniqueness": {
            "unique_order_ids": len(seen_order_ids),
            "null_order_ids": null_order_ids,
            "duplicate_order_ids": duplicate_order_ids,
        },

        "missing_values": dict(missing_counts),

        "numeric_statistics": amount_stats,

        "business_rules": {
            "negative_amounts": negative_amounts,
            "negative_refunds": negative_refunds,
            "invalid_created_at": invalid_timestamps["created_at"],
            "invalid_processed_at": invalid_timestamps["processed_at"],
            "negative_processing_times": invalid_processing_times,
            "refund_indicator_mismatches": refund_indicator_mismatches,
        },

        "processing_time_seconds": {
            "valid_count": processing_time_count,
            "average": (
                processing_time_sum / processing_time_count
                if processing_time_count else None
            ),
            "minimum": processing_time_min,
            "maximum": processing_time_max,
        },

        "transaction_status": {
            "success": success_count,
            "failure": failure_count,
            "other_or_missing": total_records - success_count - failure_count,
            "success_rate_percent": (
                success_count / total_records * 100
                if total_records else 0
            ),
            "failure_rate_percent": (
                failure_count / total_records * 100
                if total_records else 0
            ),
        },

        "boolean_distributions": {
            column: dict(counts)
            for column, counts in boolean_counts.items()
        },

        "categorical_distributions": {
            column: dict(counts.most_common(30))
            for column, counts in categorical_counts.items()
        },
    }

    # ========================================================
    # 6. EXPORT RESULTS
    # ========================================================

    output_file = OUTPUT_DIR / "profile_summary.json"

    with output_file.open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    missing_df = pd.DataFrame(
        [
            {
                "column": column,
                "missing_count": count,
                "missing_percentage": (
                    count / total_records * 100
                    if total_records else 0
                ),
            }
            for column, count in missing_counts.items()
        ]
    )

    missing_df.to_csv(
        OUTPUT_DIR / "missing_values.csv",
        index=False
    )

    categorical_rows = []

    for column, counts in categorical_counts.items():

        for value, count in counts.most_common():

            categorical_rows.append({
                "column": column,
                "value": value,
                "count": count,
                "percentage": (
                    count / total_records * 100
                    if total_records else 0
                ),
            })

    pd.DataFrame(categorical_rows).to_csv(
        OUTPUT_DIR / "categorical_distributions.csv",
        index=False
    )

    # ========================================================
    # 7. DISPLAY RESULTS
    # ========================================================

    print("\n" + "=" * 65)
    print("PROFILING COMPLETED")
    print("=" * 65)

    print(f"Total records: {total_records:,}")
    print(f"Unique order IDs: {len(seen_order_ids):,}")
    print(f"Duplicate order IDs: {duplicate_order_ids:,}")
    print(f"Missing order IDs: {null_order_ids:,}")

    print("\nTransaction status:")
    print(f"Success: {success_count:,}")
    print(f"Failure: {failure_count:,}")

    print("\nNumeric statistics:")
    print(json.dumps(amount_stats, indent=4))

    print("\nBusiness rule checks:")
    print(json.dumps(summary["business_rules"], indent=4))

    print("\nOutput files saved in:")
    print(OUTPUT_DIR)


if __name__ == "__main__":
    profile_dataset()
