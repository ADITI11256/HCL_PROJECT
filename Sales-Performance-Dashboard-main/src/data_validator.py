"""Data validation and quarantine engine handling nulls, duplicates, invalid dates, and negative sales."""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any
import numpy as np
import pandas as pd

from src.config_loader import load_settings


DATE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"),
    (re.compile(r"^\d{4}/\d{2}/\d{2}$"), "%Y/%m/%d"),
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
    (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%m-%d-%Y"),
    (re.compile(r"^\d{2}-[A-Za-z]{3}-\d{4}$"), "%d-%b-%Y"),
]

CRITICAL_REQUIRED_COLS = [
    "transaction_id",
    "line_number",
    "order_date",
    "product_id",
    "unit_price",
    "quantity",
]

IMPUTABLE_COLS = [
    "customer_id",
    "customer_segment",
    "region",
    "discount_pct",
    "payment_method",
]


def parse_mixed_date(
    date_str: Any,
    min_date: pd.Timestamp,
    max_date: pd.Timestamp,
) -> pd.Timestamp | None:
    """Parse supported mixed date formats and enforce calendar/range validity."""
    if pd.isna(date_str):
        return None
    text = str(date_str).strip()
    if not text:
        return None

    for pattern, fmt in DATE_PATTERNS:
        if pattern.match(text):
            try:
                parsed = datetime.strptime(text, fmt)
                ts = pd.Timestamp(parsed.date())
                if min_date <= ts <= max_date:
                    return ts
                return None
            except ValueError:
                return None
    return None


def _normalize_channel(val: Any) -> Any:
    if pd.isna(val):
        return pd.NA
    s = str(val).strip().lower()
    if s in {"e-commerce", "ecommerce", "e commerce", "online"}:
        return "E-Commerce"
    if s in {"retail store", "retail", "store", "in-store"}:
        return "Retail Store"
    return str(val).strip().title()


def _normalize_status(val: Any) -> Any:
    if pd.isna(val):
        return pd.NA
    s = str(val).strip().lower()
    if s in {"completed", "complete"}:
        return "Completed"
    if s in {"returned", "return", "refunded", "refund"}:
        return "Returned"
    if s in {"cancelled", "canceled", "cancel"}:
        return "Cancelled"
    return str(val).strip().title()


def validate_transactions(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Validate raw transactions and split into valid_df, quarantine_df, and audit metrics."""
    settings = load_settings()
    val_cfg = settings["validation"]
    min_date = pd.Timestamp(val_cfg["min_valid_date"])
    max_date = pd.Timestamp(val_cfg["max_valid_date"])

    df = raw_df.copy()
    raw_row_count = len(df)
    quarantine_frames: list[pd.DataFrame] = []

    def _quarantine(mask: pd.Series, issue_type: str, reason: str) -> None:
        nonlocal df
        if not mask.any():
            return
        bad = df.loc[mask].copy()
        bad["dq_issue_type"] = issue_type
        bad["dq_reason"] = reason
        quarantine_frames.append(bad)
        df = df.loc[~mask].copy()

    # 1. Exact duplicate rows
    exact_dupe_mask = df.duplicated(keep="first")
    exact_dupe_count = int(exact_dupe_mask.sum())
    _quarantine(exact_dupe_mask, "EXACT_DUPLICATE_ROW", "Identical full-row duplicate dropped")

    # 2. Missing critical fields
    crit_null_mask = df[CRITICAL_REQUIRED_COLS].isna().any(axis=1)
    crit_null_count = int(crit_null_mask.sum())
    _quarantine(
        crit_null_mask,
        "MISSING_CRITICAL_FIELD",
        "Missing one or more required fields: transaction_id, line_number, order_date, product_id, unit_price, quantity",
    )

    # 3. Duplicate composite transaction keys (transaction_id + line_number)
    key_dupe_mask = df.duplicated(subset=["transaction_id", "line_number"], keep="first")
    key_dupe_count = int(key_dupe_mask.sum())
    _quarantine(
        key_dupe_mask,
        "DUPLICATE_TRANSACTION_LINE",
        "Duplicate (transaction_id, line_number) key retained first valid entry only",
    )

    # 4. Date format and calendar bounds validation
    parsed_dates = df["order_date"].apply(lambda x: parse_mixed_date(x, min_date, max_date))
    invalid_date_mask = parsed_dates.isna()
    invalid_date_count = int(invalid_date_mask.sum())
    df["parsed_order_date"] = parsed_dates
    _quarantine(
        invalid_date_mask,
        "INVALID_DATE_FORMAT",
        "Unparseable date string, non-existent calendar date, or out-of-range date",
    )

    # 5. Numeric parsing checks
    for num_col in ["line_number", "unit_cost", "unit_price", "quantity", "raw_sales_amount"]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
    df["discount_pct_num"] = pd.to_numeric(df["discount_pct"], errors="coerce")

    bad_numeric_mask = df[["line_number", "unit_cost", "unit_price", "quantity", "raw_sales_amount"]].isna().any(axis=1)
    bad_numeric_count = int(bad_numeric_mask.sum())
    _quarantine(bad_numeric_mask, "INVALID_NUMERIC_VALUE", "Non-numeric value in numeric price/quantity/amount column")

    # Normalize status & channel before negative sales investigation
    df["order_status_norm"] = df["order_status"].apply(_normalize_status)
    df["sales_channel_norm"] = df["sales_channel"].apply(_normalize_channel)

    # 6. Cancelled orders exclusion (business rule: not recognized as revenue)
    cancelled_mask = df["order_status_norm"] == "Cancelled"
    cancelled_count = int(cancelled_mask.sum())
    _quarantine(cancelled_mask, "CANCELLED_ORDER_EXCLUDED", "Cancelled order excluded from revenue fact table")

    # 7. Negative sales investigation
    neg_or_zero_price_mask = (df["unit_price"] <= 0) | (df["quantity"] == 0)
    neg_price_count = int(neg_or_zero_price_mask.sum())
    _quarantine(
        neg_or_zero_price_mask,
        "NEGATIVE_OR_ZERO_PRICE_OR_QTY",
        "Corrupted unit_price <= 0 or quantity == 0",
    )

    pos_qty_neg_amt_mask = (df["quantity"] > 0) & (df["raw_sales_amount"] < 0)
    pos_qty_neg_amt_count = int(pos_qty_neg_amt_mask.sum())
    _quarantine(
        pos_qty_neg_amt_mask,
        "POSITIVE_QTY_NEGATIVE_SALES_ANOMALY",
        "Positive quantity paired with unexplained negative sales amount",
    )

    neg_qty_non_return_mask = (df["quantity"] < 0) & (df["order_status_norm"] != "Returned")
    neg_qty_non_return_count = int(neg_qty_non_return_mask.sum())
    _quarantine(
        neg_qty_non_return_mask,
        "NEGATIVE_QTY_NON_RETURN_ANOMALY",
        "Negative quantity on a transaction not marked as Returned",
    )

    # Count imputable nulls that will be fixed in data_cleaner
    null_fixed_counts = {col: int(df[col].isna().sum()) for col in IMPUTABLE_COLS}
    total_imputable_nulls = sum(null_fixed_counts.values())

    # Valid negative returns retained intentionally
    valid_return_mask = (df["quantity"] < 0) & (df["order_status_norm"] == "Returned")
    negative_return_count = int(valid_return_mask.sum())
    df["is_return"] = np.where(valid_return_mask, "Y", "N")

    quarantine_df = (
        pd.concat(quarantine_frames, ignore_index=True)
        if quarantine_frames
        else pd.DataFrame(columns=list(raw_df.columns) + ["dq_issue_type", "dq_reason"])
    )

    negative_anomaly_count = neg_price_count + pos_qty_neg_amt_count + neg_qty_non_return_count
    duplicate_removed_count = exact_dupe_count + key_dupe_count

    audit_metrics: dict[str, Any] = {
        "raw_row_count": raw_row_count,
        "clean_row_count": len(df),
        "quarantine_row_count": len(quarantine_df),
        "exact_duplicate_count": exact_dupe_count,
        "key_duplicate_count": key_dupe_count,
        "duplicate_removed_count": duplicate_removed_count,
        "critical_null_quarantined": crit_null_count,
        "null_fixed_breakdown": null_fixed_counts,
        "null_fixed_count": total_imputable_nulls,
        "invalid_date_count": invalid_date_count,
        "invalid_numeric_count": bad_numeric_count,
        "cancelled_excluded_count": cancelled_count,
        "negative_price_or_zero_qty_count": neg_price_count,
        "positive_qty_negative_sales_count": pos_qty_neg_amt_count,
        "negative_qty_non_return_count": neg_qty_non_return_count,
        "negative_anomaly_count": negative_anomaly_count,
        "negative_return_count": negative_return_count,
    }

    return df.reset_index(drop=True), quarantine_df.reset_index(drop=True), audit_metrics

