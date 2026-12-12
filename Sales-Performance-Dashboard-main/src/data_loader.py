"""Raw CSV ingestion module with schema verification and whitespace normalization."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.config_loader import load_settings


EXPECTED_RAW_COLUMNS = [
    "transaction_id",
    "line_number",
    "order_date",
    "product_id",
    "product_name",
    "category",
    "sub_category",
    "unit_cost",
    "unit_price",
    "quantity",
    "discount_pct",
    "raw_sales_amount",
    "customer_id",
    "customer_segment",
    "region_code",
    "region",
    "state_province",
    "country",
    "sales_channel",
    "payment_method",
    "order_status",
]


def load_raw_transactions(csv_path: Path | None = None) -> pd.DataFrame:
    """Load raw transactions as strings/object first so parsing rules stay explicit."""
    settings = load_settings()
    source = csv_path or settings["resolved_paths"]["raw_data"]
    if not source.exists():
        raise FileNotFoundError(f"Raw transactions file not found: {source}")

    df = pd.read_csv(source, dtype=str, keep_default_na=True)
    df.columns = [c.strip().lower() for c in df.columns]

    missing_cols = [c for c in EXPECTED_RAW_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Raw CSV is missing required columns: {missing_cols}")

    # Trim leading/trailing whitespace on string columns while preserving NaNs
    for col in df.columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)
        df[col] = df[col].replace({"": pd.NA, "NA": pd.NA, "null": pd.NA, "None": pd.NA})

    return df

