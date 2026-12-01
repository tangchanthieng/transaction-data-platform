
"""Shared configuration and validation for the transaction ETL."""

import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

EXPECTED_RECORDS_PER_BATCH = 20_000

ALLOWED_BATCHES = {
    "BATCH_01",
    "BATCH_02",
    "BATCH_03",
}


def validate_batch_id(batch_id: str) -> str:
    """Validate and normalise an allowed batch identifier."""

    normalised = batch_id.strip().upper()

    if not re.fullmatch(r"BATCH_\d{2}", normalised):
        raise ValueError(
            f"Invalid batch ID: {batch_id!r}. "
            "Expected format: BATCH_01."
        )

    if normalised not in ALLOWED_BATCHES:
        raise ValueError(
            f"{normalised} is outside the current development scope. "
            f"Allowed batches: {sorted(ALLOWED_BATCHES)}"
        )

    return normalised


def get_processed_batch_path(batch_id: str) -> Path:
    """Return the extracted CSV path for an allowed batch."""

    batch_id = validate_batch_id(batch_id)

    return PROCESSED_DIR / f"transactions_{batch_id}.csv"