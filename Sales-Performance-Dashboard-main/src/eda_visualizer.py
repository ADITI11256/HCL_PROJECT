"""KPI calculation and Matplotlib visualization generator for EDA and executive reporting."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

# Ensure Matplotlib uses a writable config/cache directory in any environment
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from src.config_loader import load_settings


PALETTE = {
    "primary": "#1B4F72",
    "secondary": "#2E86C1",
    "accent": "#E67E22",
    "success": "#1E8449",
    "danger": "#C0392B",
    "neutral": "#5D6D7E",
}


def compute_business_kpis(curated_df: pd.DataFrame) -> dict[str, Any]:
    """Compute the 6 standardized business KPIs from the curated dataset."""
    net_sales = float(curated_df["net_sales_amount"].sum())
    gross_sales = float(curated_df["gross_amount"].sum())
    gross_profit = float(curated_df["gross_profit"].sum())
    gross_margin_pct = (gross_profit / net_sales * 100.0) if net_sales else 0.0

    completed_df = curated_df[curated_df["is_return"] == "N"]
    returned_df = curated_df[curated_df["is_return"] == "Y"]

    completed_orders = int(completed_df["transaction_id"].nunique())
    returned_orders = int(returned_df["transaction_id"].nunique())
    total_distinct_orders = int(curated_df["transaction_id"].nunique())

    completed_net_sales = float(completed_df["net_sales_amount"].sum())
    aov = (completed_net_sales / completed_orders) if completed_orders else 0.0
    net_units_sold = int(curated_df["quantity"].sum())
    return_rate_pct = (returned_orders / total_distinct_orders * 100.0) if total_distinct_orders else 0.0

    return {
        "total_net_sales": round(net_sales, 2),
        "total_gross_sales": round(gross_sales, 2),
        "total_gross_profit": round(gross_profit, 2),
        "gross_margin_pct": round(gross_margin_pct, 2),
        "total_completed_orders": completed_orders,
        "average_order_value": round(aov, 2),
        "total_net_units_sold": net_units_sold,
        "return_rate_pct": round(return_rate_pct, 2),
        "total_rows": int(len(curated_df)),
    }


def generate_eda_charts(
    curated_df: pd.DataFrame,
    audit_metrics: dict[str, Any] | None = None,
    images_dir: Path | None = None,
) -> list[Path]:
    """Generate publication-quality Matplotlib charts and save them to docs/images/."""
    settings = load_settings()
    out_dir = images_dir or settings["resolved_paths"]["images_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.edgecolor": "#CCCCCC", "axes.linewidth": 0.8, "font.size": 10})

    saved_files: list[Path] = []

    # 1. Monthly Sales & Gross Profit Trend
    monthly = (
        curated_df.groupby("year_month", as_index=False)
        .agg(net_sales=("net_sales_amount", "sum"), gross_profit=("gross_profit", "sum"))
        .sort_values("year_month")
    )
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["year_month"], monthly["net_sales"], marker="o", linewidth=2.4, color=PALETTE["primary"], label="Net Sales ($)")
    ax.plot(monthly["year_month"], monthly["gross_profit"], marker="s", linewidth=2.0, linestyle="--", color=PALETTE["accent"], label="Gross Profit ($)")
    ax.fill_between(monthly["year_month"], monthly["net_sales"], alpha=0.08, color=PALETTE["secondary"])
    ax.set_title("Monthly Net Sales & Gross Profit Trend", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Year-Month")
    ax.set_ylabel("Amount (USD)")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    plt.xticks(rotation=45, ha="right")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend()
    plt.tight_layout()
    p1 = out_dir / "01_monthly_sales_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved_files.append(p1)

    # 2. Top 10 Products by Net Sales
    top10 = (
        curated_df.groupby(["product_id", "product_name"], as_index=False)
        .agg(net_sales=("net_sales_amount", "sum"), units=("quantity", "sum"))
        .sort_values("net_sales", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(top10["product_name"], top10["net_sales"], color=PALETTE["secondary"])
    ax.set_title("Top 10 Products by Total Net Sales", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Total Net Sales (USD)")
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    for bar in bars:
        width = bar.get_width()
        ax.text(width * 1.01, bar.get_y() + bar.get_height() / 2, f"${width:,.0f}", va="center", fontsize=8.5)
    ax.set_xlim(0, top10["net_sales"].max() * 1.16)
    plt.tight_layout()
    p2 = out_dir / "02_top_10_products.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved_files.append(p2)

    # 3. Regional Sales Comparison by Channel
    reg_chan = (
        curated_df.pivot_table(
            index="region",
            columns="sales_channel",
            values="net_sales_amount",
            aggfunc="sum",
            fill_value=0.0,
        )
    )
    reg_chan["Total"] = reg_chan.sum(axis=1)
    reg_chan = reg_chan.sort_values("Total", ascending=False).drop(columns=["Total"])
    fig, ax = plt.subplots(figsize=(9.5, 5))
    x = np.arange(len(reg_chan.index))
    width = 0.36
    channels = list(reg_chan.columns)
    for idx, ch in enumerate(channels):
        offset = (idx - (len(channels) - 1) / 2) * width
        color = PALETTE["primary"] if "E-Commerce" in ch else PALETTE["accent"]
        ax.bar(x + offset, reg_chan[ch], width=width, label=ch, color=color)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_chan.index)
    ax.set_title("Regional Net Sales Comparison by Channel", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Total Net Sales (USD)")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend()
    plt.tight_layout()
    p3 = out_dir / "03_regional_sales_comparison.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved_files.append(p3)

    # 4. Category Revenue & Profit Margin Comparison
    cat_df = (
        curated_df.groupby("category", as_index=False)
        .agg(net_sales=("net_sales_amount", "sum"), gross_profit=("gross_profit", "sum"))
        .sort_values("net_sales", ascending=False)
    )
    cat_df["margin_pct"] = (cat_df["gross_profit"] / cat_df["net_sales"]) * 100.0
    fig, ax1 = plt.subplots(figsize=(9.5, 5))
    ax1.bar(cat_df["category"], cat_df["net_sales"], color=PALETTE["secondary"], alpha=0.88, label="Net Sales ($)")
    ax1.set_ylabel("Total Net Sales (USD)")
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax2 = ax1.twinx()
    ax2.plot(cat_df["category"], cat_df["margin_pct"], color=PALETTE["danger"], marker="o", linewidth=2.2, label="Gross Margin (%)")
    ax2.set_ylabel("Gross Margin (%)")
    ax2.set_ylim(0, max(cat_df["margin_pct"].max() * 1.25, 10))
    ax1.set_title("Category Net Sales vs. Gross Margin %", fontsize=13, fontweight="bold", pad=12)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    p4 = out_dir / "04_category_sales_margin.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved_files.append(p4)

    # 5. Data Quality Anomaly Breakdown (if audit_metrics provided)
    if audit_metrics is not None:
        dq_labels = [
            "Duplicates\nRemoved",
            "Invalid\nDates",
            "Negative\nAnomalies",
            "Critical\nNulls",
            "Cancelled\nExcluded",
            "Imputable\nNulls Fixed",
            "Legitimate\nReturns Kept",
        ]
        dq_values = [
            audit_metrics.get("duplicate_removed_count", 0),
            audit_metrics.get("invalid_date_count", 0),
            audit_metrics.get("negative_anomaly_count", 0),
            audit_metrics.get("critical_null_quarantined", 0),
            audit_metrics.get("cancelled_excluded_count", 0),
            audit_metrics.get("null_fixed_count", 0),
            audit_metrics.get("negative_return_count", 0),
        ]
        dq_colors = [
            PALETTE["danger"],
            PALETTE["danger"],
            PALETTE["danger"],
            PALETTE["danger"],
            PALETTE["neutral"],
            PALETTE["accent"],
            PALETTE["success"],
        ]
        fig, ax = plt.subplots(figsize=(10.5, 4.8))
        bars = ax.bar(dq_labels, dq_values, color=dq_colors)
        ax.set_title("Data Quality Audit Summary (Quarantined, Imputed & Verified Returns)", fontsize=12.5, fontweight="bold", pad=12)
        ax.set_ylabel("Record Count")
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + max(dq_values) * 0.015, f"{int(h):,}", ha="center", va="bottom", fontsize=9)
        ax.set_ylim(0, max(dq_values) * 1.16 if dq_values else 10)
        plt.tight_layout()
        p5 = out_dir / "05_data_quality_audit.png"
        fig.savefig(p5, dpi=150)
        plt.close(fig)
        saved_files.append(p5)

    return saved_files

