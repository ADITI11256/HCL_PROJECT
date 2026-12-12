"""Complete Python data preparation, validation, and cleaning pipeline for Kaggle E-Commerce Data.

Dataset Source:
    Kaggle: https://www.kaggle.com/datasets/carrie1/ecommerce-data
    Original UCI Source: https://doi.org/10.24432/C5BW33 (CC BY 4.0)
    Author: Daqing Chen (2015), Online Retail Dataset, UCI Machine Learning Repository.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_PATH = PROJECT_ROOT / "data" / "raw" / "data.csv"
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_sales.csv"
DEFAULT_QUARANTINE_PATH = PROJECT_ROOT / "data" / "processed" / "quarantined_records.csv"
DEFAULT_DQ_REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.csv"

EXPECTED_COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
]

NON_MERCHANDISE_CODES = {
    "POST",
    "DOT",
    "M",
    "BANK CHARGES",
    "AMAZONFEE",
    "CRUK",
    "S",
    "D",
    "B",
    "PADS",
    "C2",
}

COUNTRY_NORMALIZATION = {
    "EIRE": "Ireland",
    "RSA": "South Africa",
    "USA": "United States",
    "Channel Islands": "United Kingdom (Channel Islands)",
    "Unspecified": "Unknown",
}

COUNTRY_TO_REGION = {
    "United Kingdom": "United Kingdom",
    "United Kingdom (Channel Islands)": "United Kingdom",
    "Ireland": "Western Europe",
    "France": "Western Europe",
    "Germany": "Western Europe",
    "Netherlands": "Western Europe",
    "Belgium": "Western Europe",
    "Switzerland": "Western Europe",
    "Austria": "Western Europe",
    "Luxembourg": "Western Europe",
    "Norway": "Northern Europe",
    "Sweden": "Northern Europe",
    "Denmark": "Northern Europe",
    "Finland": "Northern Europe",
    "Iceland": "Northern Europe",
    "Lithuania": "Northern Europe",
    "Spain": "Southern Europe",
    "Portugal": "Southern Europe",
    "Italy": "Southern Europe",
    "Greece": "Southern Europe",
    "Malta": "Southern Europe",
    "Cyprus": "Southern Europe",
    "Poland": "Eastern & Central Europe",
    "Czech Republic": "Eastern & Central Europe",
    "European Community": "Western Europe",
    "United States": "Americas",
    "Canada": "Americas",
    "Brazil": "Americas",
    "Australia": "Asia-Pacific",
    "Japan": "Asia-Pacific",
    "Singapore": "Asia-Pacific",
    "Hong Kong": "Asia-Pacific",
    "Israel": "Middle East & Africa",
    "United Arab Emirates": "Middle East & Africa",
    "Saudi Arabia": "Middle East & Africa",
    "Bahrain": "Middle East & Africa",
    "Lebanon": "Middle East & Africa",
    "South Africa": "Middle East & Africa",
    "Unknown": "Unknown",
}

SUPPORTED_DATE_FORMATS = [
    "%m/%d/%Y %H:%M",
    "%m/%d/%Y %H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%m-%d-%Y %H:%M",
    "%m-%d-%Y",
    "%d-%b-%Y %H:%M",
    "%d-%b-%Y",
]


def load_raw_csv(raw_path: Path = DEFAULT_RAW_PATH) -> pd.DataFrame:
    """Requirement 1: Load the original raw CSV read-only with encoding fallback."""
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw Kaggle CSV not found at: {raw_path}\n"
            "Download 'data.csv' from https://www.kaggle.com/datasets/carrie1/ecommerce-data "
            "and place it at data/raw/data.csv (see data/raw/DATASET_INSTRUCTIONS.md)."
        )

    last_err: Exception | None = None
    for enc in ("ISO-8859-1", "utf-8", "cp1252"):
        try:
            df = pd.read_csv(raw_path, encoding=enc, dtype={"InvoiceNo": str, "StockCode": str, "CustomerID": str})
            missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
            if missing:
                raise ValueError(f"CSV is missing expected Kaggle columns: {missing}")
            return df
        except UnicodeDecodeError as exc:
            last_err = exc
    raise UnicodeDecodeError("utf-8", b"", 0, 1, f"Unable to decode {raw_path}: {last_err}")


def profile_raw_dataset(raw_df: pd.DataFrame) -> dict[str, Any]:
    """Requirements 2 & 3: Capture shape, columns, dtypes, and missing/null summary."""
    null_counts = raw_df.isna().sum().to_dict()
    null_pcts = {k: round((v / len(raw_df) * 100.0), 4) if len(raw_df) else 0.0 for k, v in null_counts.items()}
    return {
        "shape": raw_df.shape,
        "columns": list(raw_df.columns),
        "dtypes": {col: str(dtype) for col, dtype in raw_df.dtypes.items()},
        "null_counts": null_counts,
        "null_pcts": null_pcts,
    }


def _parse_single_timestamp(val: Any) -> pd.Timestamp | None:
    """Parse InvoiceDate string across supported date/timestamp formats."""
    if pd.isna(val):
        return None
    text = str(val).strip()
    if not text:
        return None
    for fmt in SUPPORTED_DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt)
            ts = pd.Timestamp(parsed)
            if pd.Timestamp("2009-01-01") <= ts <= pd.Timestamp("2026-12-31"):
                return ts
            return None
        except ValueError:
            continue
    return None


def parse_invoice_dates(series: pd.Series) -> pd.Series:
    """Requirement 6: Vectorized-first date parser with explicit format fallback."""
    # Fast vectorized pass for the primary Kaggle format (%m/%d/%Y %H:%M)
    parsed = pd.to_datetime(series.astype(str).str.strip(), format="%m/%d/%Y %H:%M", errors="coerce")
    fallback_mask = parsed.isna() & series.notna()
    if fallback_mask.any():
        parsed.loc[fallback_mask] = series.loc[fallback_mask].apply(_parse_single_timestamp)
    parsed = pd.to_datetime(parsed, errors="coerce")
    out_of_range = parsed.notna() & ((parsed < pd.Timestamp("2009-01-01")) | (parsed > pd.Timestamp("2026-12-31")))
    parsed.loc[out_of_range] = pd.NaT
    return parsed


def clean_kaggle_retail_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Execute Requirements 3–10: null analysis, duplicates, negatives, dates, outliers, cleaning & DQ report."""
    df = raw_df.copy()
    raw_count = len(df)
    quarantine_chunks: list[pd.DataFrame] = []
    dq_rows: list[dict[str, Any]] = []
    step_counter = 0

    def _log_dq(stage: str, metric: str, count: int, action: str, doc: str) -> None:
        nonlocal step_counter
        step_counter += 1
        pct = round((count / raw_count * 100.0), 4) if raw_count else 0.0
        dq_rows.append({
            "step_order": step_counter,
            "stage": stage,
            "metric_name": metric,
            "record_count": int(count),
            "pct_of_raw": pct,
            "action_taken": action,
            "documentation": doc,
        })

    def _quarantine(mask: pd.Series, stage: str, reason: str) -> int:
        nonlocal df
        cnt = int(mask.sum())
        if cnt > 0:
            bad = df.loc[mask].copy()
            bad["quarantine_stage"] = stage
            bad["quarantine_reason"] = reason
            quarantine_chunks.append(bad)
            df = df.loc[~mask].copy()
        return cnt

    _log_dq("1_INGESTION", "raw_input_records", raw_count, "Preserved read-only", "Original Kaggle CSV row count")

    # Trim string columns safely
    for str_col in ["InvoiceNo", "StockCode", "Description", "CustomerID", "Country"]:
        df[str_col] = df[str_col].apply(lambda x: x.strip() if isinstance(x, str) else x)
        df[str_col] = df[str_col].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})

    # Requirement 3: Missing / Null analysis
    for col in EXPECTED_COLUMNS:
        n_null = int(raw_df[col].isna().sum())
        if n_null > 0:
            _log_dq("2_NULL_PROFILE", f"raw_nulls_{col}", n_null, "Audited", f"Missing values detected in {col}")

    # Critical keys missing -> quarantine
    crit_null_mask = df[["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice"]].isna().any(axis=1)
    n_crit_null = _quarantine(
        crit_null_mask,
        "2_NULL_HANDLING",
        "Missing critical transactional field (InvoiceNo, StockCode, Quantity, InvoiceDate, or UnitPrice)",
    )
    _log_dq(
        "2_NULL_HANDLING",
        "critical_null_rows_quarantined",
        n_crit_null,
        "Quarantined",
        "Rows lacking primary identifiers or numeric price/qty/date cannot be audited reliably",
    )

    # Requirement 4: Detect duplicate records
    exact_dupe_mask = df.duplicated(keep="first")
    n_exact_dupes = _quarantine(
        exact_dupe_mask,
        "3_DUPLICATE_DETECTION",
        "Exact full-row duplicate record",
    )
    _log_dq(
        "3_DUPLICATE_DETECTION",
        "exact_duplicate_rows_removed",
        n_exact_dupes,
        "Deduplicated (archived to quarantine)",
        "Retained first occurrence of identical rows; duplicates preserved in quarantined_records.csv",
    )

    # Impute missing Description from valid StockCode lookup before quarantining unrecoverable ones
    stock_desc_lookup = (
        df.dropna(subset=["Description"])
        .groupby("StockCode")["Description"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
        .to_dict()
    )
    missing_desc_before = df["Description"].isna()
    df["description_imputed"] = False
    can_impute_desc = missing_desc_before & df["StockCode"].isin(stock_desc_lookup)
    df.loc[can_impute_desc, "Description"] = df.loc[can_impute_desc, "StockCode"].map(stock_desc_lookup)
    df.loc[can_impute_desc, "description_imputed"] = True
    _log_dq(
        "2_NULL_HANDLING",
        "missing_description_imputed",
        int(can_impute_desc.sum()),
        "Imputed via StockCode mode lookup",
        "Recovered missing product descriptions deterministically from matching StockCode",
    )

    unrec_desc_mask = df["Description"].isna()
    n_unrec_desc = _quarantine(
        unrec_desc_mask,
        "2_NULL_HANDLING",
        "Missing Description with no matching StockCode catalog description",
    )
    _log_dq(
        "2_NULL_HANDLING",
        "unrecoverable_missing_description_quarantined",
        n_unrec_desc,
        "Quarantined",
        "Unlabeled stock movements/damaged checks without product description",
    )

    # Impute missing CustomerID as GUEST_UNKNOWN (do NOT silently discard ~25% of retail sales!)
    missing_cust_mask = df["CustomerID"].isna()
    df["is_guest_customer"] = missing_cust_mask
    df["CustomerID"] = df["CustomerID"].fillna("GUEST_UNKNOWN")
    df["CustomerID"] = df["CustomerID"].astype(str).str.replace(r"\.0$", "", regex=True)
    _log_dq(
        "2_NULL_HANDLING",
        "missing_customer_id_imputed",
        int(missing_cust_mask.sum()),
        "Imputed as GUEST_UNKNOWN + flagged",
        "Preserves guest/POS revenue while allowing RFM filtering via is_guest_customer=False",
    )

    # Requirement 6: Detect invalid date formats and standardize valid dates
    parsed_ts = parse_invoice_dates(df["InvoiceDate"])
    invalid_date_mask = parsed_ts.isna()
    df["parsed_timestamp"] = parsed_ts
    n_bad_dates = _quarantine(
        invalid_date_mask,
        "4_DATE_VALIDATION",
        "Invalid or out-of-range InvoiceDate format",
    )
    _log_dq(
        "4_DATE_VALIDATION",
        "invalid_date_rows_quarantined",
        n_bad_dates,
        "Quarantined",
        "Dates failing format parsing or outside valid calendar bounds (2009-2026)",
    )

    # Numeric coercion checks
    df["Quantity_num"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice_num"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    bad_num_mask = df["Quantity_num"].isna() | df["UnitPrice_num"].isna()
    n_bad_num = _quarantine(bad_num_mask, "5_NUMERIC_VALIDATION", "Non-numeric Quantity or UnitPrice")
    _log_dq("5_NUMERIC_VALIDATION", "non_numeric_rows_quarantined", n_bad_num, "Quarantined", "Invalid numeric entries")

    # Requirement 5: Investigate negative sales amounts & zero prices
    df["Quantity_num"] = df["Quantity_num"].astype(int)
    df["UnitPrice_num"] = df["UnitPrice_num"].astype(float).round(4)
    df["raw_line_total"] = (df["Quantity_num"] * df["UnitPrice_num"]).round(2)

    neg_price_mask = df["UnitPrice_num"] < 0
    n_neg_price = _quarantine(
        neg_price_mask,
        "5_NEGATIVE_SALES_INVESTIGATION",
        "Negative UnitPrice (e.g., bad debt accounting adjustment)",
    )
    _log_dq(
        "5_NEGATIVE_SALES_INVESTIGATION",
        "negative_unit_price_quarantined",
        n_neg_price,
        "Quarantined",
        "Accounting bad-debt entries with negative UnitPrice excluded from retail sales",
    )

    zero_price_mask = df["UnitPrice_num"] == 0
    n_zero_price = _quarantine(
        zero_price_mask,
        "5_NEGATIVE_SALES_INVESTIGATION",
        "Zero UnitPrice (free sample / manual stock check)",
    )
    _log_dq(
        "5_NEGATIVE_SALES_INVESTIGATION",
        "zero_unit_price_quarantined",
        n_zero_price,
        "Quarantined",
        "Zero-revenue stock adjustments removed so AOV and unit pricing stay accurate",
    )

    zero_qty_mask = df["Quantity_num"] == 0
    n_zero_qty = _quarantine(zero_qty_mask, "5_NEGATIVE_SALES_INVESTIGATION", "Zero Quantity transaction")
    if n_zero_qty > 0:
        _log_dq("5_NEGATIVE_SALES_INVESTIGATION", "zero_quantity_quarantined", n_zero_qty, "Quarantined", "Zero quantity")

    unexplained_neg_qty = (df["Quantity_num"] < 0) & (~df["InvoiceNo"].str.upper().str.startswith("C"))
    n_unexp_neg = _quarantine(
        unexplained_neg_qty,
        "5_NEGATIVE_SALES_INVESTIGATION",
        "Negative Quantity without 'C' cancellation/return InvoiceNo prefix (inventory write-off/damage)",
    )
    _log_dq(
        "5_NEGATIVE_SALES_INVESTIGATION",
        "unexplained_negative_qty_quarantined",
        n_unexp_neg,
        "Quarantined",
        "Negative quantity lacking return invoice prefix indicates stock write-off rather than customer return",
    )

    # Positive qty on 'C' invoice (inconsistent cancellation)
    inconsistent_cancel = (df["Quantity_num"] > 0) & df["InvoiceNo"].str.upper().str.startswith("C")
    n_incons_cancel = _quarantine(
        inconsistent_cancel,
        "5_NEGATIVE_SALES_INVESTIGATION",
        "Cancellation prefix 'C' paired with positive Quantity",
    )
    if n_incons_cancel > 0:
        _log_dq("5_NEGATIVE_SALES_INVESTIGATION", "inconsistent_cancel_quarantined", n_incons_cancel, "Quarantined", "Invalid cancel sign")

    # Legitimate customer returns/cancellations ('C' invoice + negative quantity + positive UnitPrice)
    legit_return_mask = (df["Quantity_num"] < 0) & df["InvoiceNo"].str.upper().str.startswith("C")
    df["is_return"] = legit_return_mask
    df["transaction_type"] = np.where(legit_return_mask, "Return_Cancellation", "Sale")
    _log_dq(
        "5_NEGATIVE_SALES_INVESTIGATION",
        "legitimate_negative_returns_retained",
        int(legit_return_mask.sum()),
        "Retained & flagged (is_return=True)",
        "Customer cancellations/returns kept so Net Sales = Gross Sales - Returns is exact",
    )

    # Requirement 7: Identify unusual sales values (non-merchandise codes & statistical outliers)
    df["StockCode_upper"] = df["StockCode"].astype(str).str.upper()
    df["is_service_fee"] = df["StockCode_upper"].isin(NON_MERCHANDISE_CODES)
    _log_dq(
        "6_UNUSUAL_VALUES",
        "non_merchandise_service_fee_rows_flagged",
        int(df["is_service_fee"].sum()),
        "Retained & flagged (is_service_fee=True)",
        "Postage/bank/manual fee codes flagged so product rankings can filter pure merchandise",
    )

    # IQR outlier detection on absolute line_total
    abs_totals = df["raw_line_total"].abs()
    q1 = float(abs_totals.quantile(0.25))
    q3 = float(abs_totals.quantile(0.75))
    iqr = q3 - q1
    upper_iqr_fence = q3 + 3.0 * iqr  # Extreme outlier fence
    p999 = float(abs_totals.quantile(0.999))
    outlier_threshold = max(upper_iqr_fence, p999)
    df["is_unusual_outlier"] = abs_totals > outlier_threshold
    _log_dq(
        "6_UNUSUAL_VALUES",
        "extreme_sales_outliers_flagged",
        int(df["is_unusual_outlier"].sum()),
        f"Retained & flagged (|line_total| > {outlier_threshold:,.2f})",
        "Extreme wholesale/bulk orders flagged via Tukey 3*IQR / 99.9th percentile without silent deletion",
    )

    # Requirement 8: Standardize remaining fields & build final cleaned DataFrame
    df["country_clean"] = df["Country"].fillna("Unknown").replace(COUNTRY_NORMALIZATION)
    df["region"] = df["country_clean"].map(lambda c: COUNTRY_TO_REGION.get(c, "Other International"))
    df["description_clean"] = df["Description"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()

    cleaned_df = pd.DataFrame({
        "invoice_no": df["InvoiceNo"].astype(str),
        "stock_code": df["StockCode"].astype(str),
        "description": df["description_clean"],
        "quantity": df["Quantity_num"].astype("int64"),
        "unit_price": df["UnitPrice_num"].astype("float64"),
        "line_total": (df["Quantity_num"] * df["UnitPrice_num"]).round(2).astype("float64"),
        "invoice_timestamp": df["parsed_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "invoice_date": df["parsed_timestamp"].dt.strftime("%Y-%m-%d"),
        "year_month": df["parsed_timestamp"].dt.strftime("%Y-%m"),
        "year": df["parsed_timestamp"].dt.year.astype("int64"),
        "month": df["parsed_timestamp"].dt.month.astype("int64"),
        "customer_id": df["CustomerID"].astype(str),
        "country": df["country_clean"].astype(str),
        "region": df["region"].astype(str),
        "transaction_type": df["transaction_type"].astype(str),
        "is_return": df["is_return"].astype(bool),
        "is_guest_customer": df["is_guest_customer"].astype(bool),
        "description_imputed": df["description_imputed"].astype(bool),
        "is_service_fee": df["is_service_fee"].astype(bool),
        "is_unusual_outlier": df["is_unusual_outlier"].astype(bool),
    }).sort_values(["invoice_timestamp", "invoice_no", "stock_code"]).reset_index(drop=True)

    quarantine_df = (
        pd.concat(quarantine_chunks, ignore_index=True)
        if quarantine_chunks
        else pd.DataFrame(columns=list(raw_df.columns) + ["quarantine_stage", "quarantine_reason"])
    )

    _log_dq("7_FINAL_OUTPUT", "cleaned_valid_records", len(cleaned_df), "Exported to cleaned CSV", "Verified clean dataset")
    _log_dq("7_FINAL_OUTPUT", "total_quarantined_records", len(quarantine_df), "Exported to quarantine CSV", "All excluded rows preserved for audit")

    dq_report_df = pd.DataFrame(dq_rows)
    return cleaned_df, quarantine_df, dq_report_df


def verify_cleaned_dataset(cleaned_df: pd.DataFrame) -> None:
    """Validation assertions verifying valid dates, consistent numerics, and accounting integrity."""
    required_non_null = [
        "invoice_no", "stock_code", "description", "quantity", "unit_price",
        "line_total", "invoice_date", "year_month", "country", "region",
    ]
    null_violations = cleaned_df[required_non_null].isna().sum()
    if (null_violations > 0).any():
        raise AssertionError(f"Cleaned dataset has unexpected nulls: {null_violations[null_violations > 0].to_dict()}")

    # Verify all invoice_date strings are valid ISO YYYY-MM-DD
    parsed_dates = pd.to_datetime(cleaned_df["invoice_date"], format="%Y-%m-%d", errors="coerce")
    if parsed_dates.isna().any():
        raise AssertionError("Cleaned dataset contains invalid invoice_date strings!")

    # Verify numeric dtypes and positive UnitPrice
    if not pd.api.types.is_integer_dtype(cleaned_df["quantity"]):
        raise AssertionError("quantity column is not integer dtype!")
    if not pd.api.types.is_float_dtype(cleaned_df["unit_price"]) or (cleaned_df["unit_price"] <= 0).any():
        raise AssertionError("unit_price must be float dtype and strictly > 0!")
    if not pd.api.types.is_float_dtype(cleaned_df["line_total"]):
        raise AssertionError("line_total must be float dtype!")

    # Verify line_total == round(quantity * unit_price, 2)
    expected_total = (cleaned_df["quantity"] * cleaned_df["unit_price"]).round(2)
    max_diff = float((cleaned_df["line_total"] - expected_total).abs().max())
    if max_diff > 0.01:
        raise AssertionError(f"Arithmetic mismatch between quantity*unit_price and line_total (max_diff={max_diff})")


def run_cleaning_pipeline(
    raw_path: Path = DEFAULT_RAW_PATH,
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    quarantine_path: Path = DEFAULT_QUARANTINE_PATH,
    dq_report_path: Path = DEFAULT_DQ_REPORT_PATH,
) -> dict[str, Any]:
    """Run full cleaning & validation pipeline from raw CSV to cleaned CSV + DQ report."""
    raw_df = load_raw_csv(raw_path)
    profile = profile_raw_dataset(raw_df)

    print("=== 1. Raw Dataset Profile ===")
    print(f"Shape: {profile['shape'][0]:,} rows x {profile['shape'][1]} columns")
    print("Columns & Data Types:")
    for col, dt in profile["dtypes"].items():
        print(f"  - {col}: {dt} (nulls: {profile['null_counts'][col]:,}, {profile['null_pcts'][col]:.2f}%)")

    cleaned_df, quarantine_df, dq_report_df = clean_kaggle_retail_data(raw_df)
    verify_cleaned_dataset(cleaned_df)

    cleaned_path.parent.mkdir(parents=True, exist_ok=True)
    quarantine_path.parent.mkdir(parents=True, exist_ok=True)
    dq_report_path.parent.mkdir(parents=True, exist_ok=True)

    cleaned_df.to_csv(cleaned_path, index=False)
    quarantine_df.to_csv(quarantine_path, index=False)
    dq_report_df.to_csv(dq_report_path, index=False)

    print("\n=== 2. Cleaning & Validation Summary ===")
    print(f"Cleaned rows saved to:     {cleaned_path} ({len(cleaned_df):,} rows)")
    print(f"Quarantined rows saved to: {quarantine_path} ({len(quarantine_df):,} rows)")
    print(f"Data Quality Report saved: {dq_report_path}")
    print("\n=== 3. Cleaned Dataset Verification Passed ===")
    return {
        "profile": profile,
        "cleaned_df": cleaned_df,
        "quarantine_df": quarantine_df,
        "dq_report_df": dq_report_df,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean & validate Kaggle E-Commerce Retail CSV")
    parser.add_argument("--input", type=Path, default=DEFAULT_RAW_PATH, help="Path to raw Kaggle data.csv")
    parser.add_argument("--output", type=Path, default=DEFAULT_CLEANED_PATH, help="Path for cleaned CSV")
    parser.add_argument("--quarantine", type=Path, default=DEFAULT_QUARANTINE_PATH, help="Path for quarantined rows CSV")
    parser.add_argument("--report", type=Path, default=DEFAULT_DQ_REPORT_PATH, help="Path for data_quality_report.csv")
    args = parser.parse_args()

    run_cleaning_pipeline(
        raw_path=args.input,
        cleaned_path=args.output,
        quarantine_path=args.quarantine,
        dq_report_path=args.report,
    )


if __name__ == "__main__":
    main()
