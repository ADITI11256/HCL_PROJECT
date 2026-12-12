"""Exploratory Data Analysis (EDA) & Matplotlib chart generator for cleaned Kaggle retail sales."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_sales.csv"
DEFAULT_FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
DEFAULT_KPI_SUMMARY_PATH = PROJECT_ROOT / "reports" / "eda_kpi_summary.csv"


def load_cleaned_data(cleaned_path: Path = DEFAULT_CLEANED_PATH) -> pd.DataFrame:
    """Load the validated, cleaned retail sales CSV."""
    if not cleaned_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at: {cleaned_path}\n"
            "Run `python -m src.data_cleaning` first after placing `data/raw/data.csv`."
        )
    return pd.read_csv(cleaned_path)


def compute_eda_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate core retail sales KPIs from the cleaned dataset."""
    sales_only = df[~df["is_return"]]
    returns_only = df[df["is_return"]]

    total_net_sales = float(df["line_total"].sum())
    gross_completed_sales = float(sales_only["line_total"].sum())
    total_returns_value = float(returns_only["line_total"].sum())

    completed_orders = int(sales_only["invoice_no"].nunique())
    return_orders = int(returns_only["invoice_no"].nunique())
    total_orders = int(df["invoice_no"].nunique())

    aov = (gross_completed_sales / completed_orders) if completed_orders else 0.0
    net_units_sold = int(df["quantity"].sum())
    return_rate_pct = (return_orders / total_orders * 100.0) if total_orders else 0.0

    return {
        "total_net_sales": round(total_net_sales, 2),
        "gross_completed_sales": round(gross_completed_sales, 2),
        "total_returns_value": round(total_returns_value, 2),
        "completed_orders": completed_orders,
        "return_orders": return_orders,
        "average_order_value": round(aov, 2),
        "net_units_sold": net_units_sold,
        "return_rate_pct": round(return_rate_pct, 2),
        "unique_products": int(df.loc[~df["is_service_fee"], "stock_code"].nunique()),
        "unique_countries": int(df["country"].nunique()),
    }


def generate_eda_charts(
    df: pd.DataFrame,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
) -> list[Path]:
    """Generate and save Matplotlib EDA charts from cleaned retail data."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8, "font.size": 10})
    saved: list[Path] = []

    # 1. Monthly Net Sales Trend & Completed Orders
    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(
            net_sales=("line_total", "sum"),
            orders=("invoice_no", "nunique"),
        )
        .sort_values("year_month")
    )
    fig, ax1 = plt.subplots(figsize=(11, 5))
    ax1.plot(monthly["year_month"], monthly["net_sales"], marker="o", linewidth=2.4, color="#1B4F72", label="Net Sales (£)")
    ax1.fill_between(monthly["year_month"], monthly["net_sales"], alpha=0.08, color="#2E86C1")
    ax1.set_title("Monthly Net Sales Trend & Transaction Volume", fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("Year-Month")
    ax1.set_ylabel("Net Sales (£)")
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("£{x:,.0f}"))
    plt.xticks(rotation=45, ha="right")
    ax1.grid(axis="y", linestyle=":", alpha=0.6)

    ax2 = ax1.twinx()
    ax2.bar(monthly["year_month"], monthly["orders"], alpha=0.22, color="#E67E22", width=0.5, label="Distinct Invoices")
    ax2.set_ylabel("Distinct Invoices")
    plt.tight_layout()
    p1 = figures_dir / "01_monthly_sales_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(p1)

    # 2. Top 10 Merchandise Products by Net Sales (excluding service fee codes)
    merch_df = df[~df["is_service_fee"]]
    top10_prod = (
        merch_df.groupby(["stock_code", "description"], as_index=False)
        .agg(net_sales=("line_total", "sum"), net_units=("quantity", "sum"))
        .sort_values("net_sales", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    fig, ax = plt.subplots(figsize=(11, 5.5))
    labels = top10_prod["description"].str.slice(0, 38)
    bars = ax.barh(labels, top10_prod["net_sales"], color="#2E86C1")
    ax.set_title("Top 10 Merchandise Products by Net Sales", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Total Net Sales (£)")
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("£{x:,.0f}"))
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    max_val = float(top10_prod["net_sales"].max()) if not top10_prod.empty else 1.0
    for bar in bars:
        w = bar.get_width()
        ax.text(w + max_val * 0.01, bar.get_y() + bar.get_height() / 2, f"£{w:,.0f}", va="center", fontsize=8.5)
    ax.set_xlim(0, max_val * 1.18)
    plt.tight_layout()
    p2 = figures_dir / "02_top_10_products.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(p2)

    # 3. Sales by Region
    reg_df = (
        df.groupby("region", as_index=False)["line_total"]
        .sum()
        .sort_values("line_total", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(reg_df["region"], reg_df["line_total"], color="#1B4F72")
    ax.set_title("Net Sales Comparison Across Regions", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Net Sales (£)")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("£{x:,.0f}"))
    plt.xticks(rotation=25, ha="right")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    max_reg = float(reg_df["line_total"].max()) if not reg_df.empty else 1.0
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + max_reg * 0.015, f"£{h:,.0f}", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, max_reg * 1.15)
    plt.tight_layout()
    p3 = figures_dir / "03_sales_by_region.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(p3)

    # 4. Top 10 International Countries (excluding UK to highlight non-domestic markets)
    intl_df = df[df["country"] != "United Kingdom"]
    if intl_df.empty:
        intl_df = df
    top10_countries = (
        intl_df.groupby("country", as_index=False)["line_total"]
        .sum()
        .sort_values("line_total", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(top10_countries["country"], top10_countries["line_total"], color="#1E8449")
    ax.set_title("Top 10 International Markets by Net Sales (Excl. UK)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Net Sales (£)")
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("£{x:,.0f}"))
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    plt.tight_layout()
    p4 = figures_dir / "04_top_10_international_countries.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved.append(p4)

    # 5. Completed Sales vs. Returns & Outlier Profile
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    tx_split = df.groupby("transaction_type", as_index=False)["line_total"].agg(lambda s: s.abs().sum())
    axes[0].bar(tx_split["transaction_type"], tx_split["line_total"], color=["#C0392B", "#2E86C1"] if len(tx_split) == 2 else ["#2E86C1"])
    axes[0].set_title("Gross Sales vs. Returns Magnitude (£)", fontsize=11.5, fontweight="bold")
    axes[0].yaxis.set_major_formatter(mticker.StrMethodFormatter("£{x:,.0f}"))
    axes[0].grid(axis="y", linestyle=":", alpha=0.6)

    normal_sales = df[(~df["is_return"]) & (~df["is_unusual_outlier"])]["line_total"]
    if not normal_sales.empty:
        p95 = float(np.percentile(normal_sales, 95))
        clipped = normal_sales[normal_sales <= p95]
        axes[1].hist(clipped, bins=30, color="#5D6D7E", edgecolor="white")
        axes[1].set_title("Order-Line Value Distribution (≤ 95th Percentile)", fontsize=11.5, fontweight="bold")
        axes[1].set_xlabel("Line Total (£)")
        axes[1].set_ylabel("Frequency")
        axes[1].grid(axis="y", linestyle=":", alpha=0.6)

    plt.tight_layout()
    p5 = figures_dir / "05_sales_distribution_and_returns.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    saved.append(p5)

    return saved


def run_eda_pipeline(
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
    kpi_summary_path: Path = DEFAULT_KPI_SUMMARY_PATH,
) -> dict[str, Any]:
    """Run EDA KPI calculations and generate Matplotlib figures from cleaned CSV."""
    df = load_cleaned_data(cleaned_path)
    kpis = compute_eda_kpis(df)
    charts = generate_eda_charts(df, figures_dir)

    kpi_summary_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"metric": k, "value": v} for k, v in kpis.items()]).to_csv(kpi_summary_path, index=False)

    print("=== EDA Business KPI Summary ===")
    for k, v in kpis.items():
        print(f"  {k}: {v:,.2f}" if isinstance(v, float) else f"  {k}: {v:,}")
    print(f"\nSaved {len(charts)} Matplotlib charts to: {figures_dir}")
    return {"kpis": kpis, "charts": charts}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run EDA and generate Matplotlib charts from cleaned retail CSV")
    parser.add_argument("--input", type=Path, default=DEFAULT_CLEANED_PATH, help="Path to cleaned CSV")
    parser.add_argument("--figures", type=Path, default=DEFAULT_FIGURES_DIR, help="Output folder for charts")
    parser.add_argument("--kpi-out", type=Path, default=DEFAULT_KPI_SUMMARY_PATH, help="Output CSV for KPI summary")
    args = parser.parse_args()

    run_eda_pipeline(cleaned_path=args.input, figures_dir=args.figures, kpi_summary_path=args.kpi_out)


if __name__ == "__main__":
    main()

