"""Data cleaning, deterministic imputation, KPI calculation, and Star Schema CSV builder."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

from src.config_loader import load_settings


REGION_CODE_MAP = {
    "North": ("REG-N", "Illinois", "USA"),
    "South": ("REG-S", "Texas", "USA"),
    "East": ("REG-E", "New York", "USA"),
    "West": ("REG-W", "California", "USA"),
    "Central": ("REG-C", "Colorado", "USA"),
    "Unknown": ("REG-UNK", "Unknown", "USA"),
}


def clean_and_build_star_schema(
    valid_df: pd.DataFrame,
    quarantine_df: pd.DataFrame,
    output_dir: Path | None = None,
    curated_path: Path | None = None,
    quarantine_path: Path | None = None,
) -> dict[str, Any]:
    """Impute remaining safe nulls, compute financial metrics, and export Star Schema tables."""
    settings = load_settings()
    paths = settings["resolved_paths"]
    out_dir = output_dir or paths["processed_dir"]
    cur_file = curated_path or paths["curated_data"]
    quar_file = quarantine_path or paths["quarantine_data"]

    out_dir.mkdir(parents=True, exist_ok=True)
    cur_file.parent.mkdir(parents=True, exist_ok=True)
    quar_file.parent.mkdir(parents=True, exist_ok=True)

    df = valid_df.copy()

    # 1. Deterministic imputations and string standardizations
    df["customer_id"] = df["customer_id"].fillna("CUST-UNKNOWN").astype(str).str.upper()
    df["customer_segment"] = df["customer_segment"].fillna("Unknown").astype(str).str.strip().str.title()
    df.loc[df["customer_segment"] == "Vip", "customer_segment"] = "VIP"

    df["region"] = df["region"].fillna("Unknown").astype(str).str.strip().str.title()
    df["region_code"] = df["region"].map(lambda r: REGION_CODE_MAP.get(r, ("REG-UNK", "Unknown", "USA"))[0])
    df["state_province"] = df.apply(
        lambda row: row["state_province"]
        if pd.notna(row["state_province"]) and row["region"] != "Unknown"
        else REGION_CODE_MAP.get(row["region"], ("REG-UNK", "Unknown", "USA"))[1],
        axis=1,
    )
    df["country"] = df["country"].fillna("USA").astype(str).str.strip()
    df["payment_method"] = df["payment_method"].fillna("Unknown").astype(str).str.strip()
    df["discount_pct"] = df["discount_pct_num"].fillna(0.0).clip(lower=0.0, upper=90.0).round(2)

    df["order_date"] = pd.to_datetime(df["parsed_order_date"]).dt.strftime("%Y-%m-%d")
    df["date_key"] = pd.to_datetime(df["parsed_order_date"]).dt.strftime("%Y%m%d").astype(int)
    df["year_month"] = pd.to_datetime(df["parsed_order_date"]).dt.strftime("%Y-%m")
    df["sales_channel"] = df["sales_channel_norm"]
    df["order_status"] = df["order_status_norm"]

    # 2. Exact standardized financial metrics (rounded consistently to 2 decimals)
    df["quantity"] = df["quantity"].astype(int)
    df["line_number"] = df["line_number"].astype(int)
    df["unit_price"] = df["unit_price"].astype(float).round(2)
    df["unit_cost"] = df["unit_cost"].astype(float).round(2)

    df["gross_amount"] = (df["quantity"] * df["unit_price"]).round(2)
    df["discount_amount"] = (df["gross_amount"] * (df["discount_pct"] / 100.0)).round(2)
    df["net_sales_amount"] = (df["gross_amount"] - df["discount_amount"]).round(2)
    df["cost_amount"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["gross_profit"] = (df["net_sales_amount"] - df["cost_amount"]).round(2)

    # Sort deterministically for reproducibility
    df = df.sort_values(["date_key", "transaction_id", "line_number"]).reset_index(drop=True)

    # 3. Build Dimension Tables
    # DIM_DATE (continuous calendar from min to max date)
    min_dt = pd.to_datetime(df["parsed_order_date"]).min()
    max_dt = pd.to_datetime(df["parsed_order_date"]).max()
    cal_dates = pd.date_range(min_dt, max_dt, freq="D")
    dim_date = pd.DataFrame({
        "date_key": cal_dates.strftime("%Y%m%d").astype(int),
        "full_date": cal_dates.strftime("%Y-%m-%d"),
        "year_num": cal_dates.year,
        "quarter_num": cal_dates.quarter,
        "month_num": cal_dates.month,
        "month_name": cal_dates.strftime("%B"),
        "year_month": cal_dates.strftime("%Y-%m"),
        "day_of_week": cal_dates.dayofweek + 1,
        "is_weekend": np.where(cal_dates.dayofweek >= 5, "Y", "N"),
    })

    # DIM_PRODUCT
    dim_product = (
        df[["product_id", "product_name", "category", "sub_category", "unit_cost", "unit_price"]]
        .drop_duplicates(subset=["product_id"])
        .sort_values("product_id")
        .reset_index(drop=True)
    )
    dim_product = dim_product.rename(columns={"unit_price": "list_price"})
    dim_product.insert(0, "product_key", np.arange(1, len(dim_product) + 1))

    # DIM_CUSTOMER
    dim_customer = (
        df.groupby("customer_id", as_index=False)
        .agg(
            customer_segment=("customer_segment", "first"),
            acquisition_channel=("sales_channel", "first"),
        )
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "customer_key", np.arange(1, len(dim_customer) + 1))

    # DIM_REGION
    dim_region = (
        df[["region_code", "region", "state_province", "country"]]
        .drop_duplicates(subset=["region_code"])
        .rename(columns={"region": "region_name"})
        .sort_values("region_code")
        .reset_index(drop=True)
    )
    dim_region.insert(0, "region_key", np.arange(1, len(dim_region) + 1))

    # Map surrogate foreign keys onto FACT_SALES
    fact_df = df.merge(dim_product[["product_key", "product_id"]], on="product_id", how="left")
    fact_df = fact_df.merge(dim_customer[["customer_key", "customer_id"]], on="customer_id", how="left")
    fact_df = fact_df.merge(dim_region[["region_key", "region_code"]], on="region_code", how="left")

    fact_sales = pd.DataFrame({
        "sales_key": np.arange(1, len(fact_df) + 1),
        "transaction_id": fact_df["transaction_id"],
        "line_number": fact_df["line_number"],
        "date_key": fact_df["date_key"],
        "product_key": fact_df["product_key"].astype(int),
        "customer_key": fact_df["customer_key"].astype(int),
        "region_key": fact_df["region_key"].astype(int),
        "sales_channel": fact_df["sales_channel"],
        "payment_method": fact_df["payment_method"],
        "order_status": fact_df["order_status"],
        "is_return": fact_df["is_return"],
        "quantity": fact_df["quantity"],
        "unit_price": fact_df["unit_price"],
        "discount_pct": fact_df["discount_pct"],
        "gross_amount": fact_df["gross_amount"],
        "discount_amount": fact_df["discount_amount"],
        "net_sales_amount": fact_df["net_sales_amount"],
        "cost_amount": fact_df["cost_amount"],
        "gross_profit": fact_df["gross_profit"],
    })

    # Curated flat CSV (convenient for Streamlit & Python analytics)
    curated_cols = [
        "transaction_id",
        "line_number",
        "date_key",
        "order_date",
        "year_month",
        "product_id",
        "product_name",
        "category",
        "sub_category",
        "customer_id",
        "customer_segment",
        "region_code",
        "region",
        "state_province",
        "country",
        "sales_channel",
        "payment_method",
        "order_status",
        "is_return",
        "quantity",
        "unit_cost",
        "unit_price",
        "discount_pct",
        "gross_amount",
        "discount_amount",
        "net_sales_amount",
        "cost_amount",
        "gross_profit",
    ]
    curated_df = df[curated_cols].copy()

    # Export all outputs
    curated_df.to_csv(cur_file, index=False)
    quarantine_df.to_csv(quar_file, index=False)
    dim_date.to_csv(out_dir / "dim_date.csv", index=False)
    dim_product.to_csv(out_dir / "dim_product.csv", index=False)
    dim_customer.to_csv(out_dir / "dim_customer.csv", index=False)
    dim_region.to_csv(out_dir / "dim_region.csv", index=False)
    fact_sales.to_csv(out_dir / "fact_sales.csv", index=False)

    return {
        "curated_df": curated_df,
        "dim_date": dim_date,
        "dim_product": dim_product,
        "dim_customer": dim_customer,
        "dim_region": dim_region,
        "fact_sales": fact_sales,
    }

