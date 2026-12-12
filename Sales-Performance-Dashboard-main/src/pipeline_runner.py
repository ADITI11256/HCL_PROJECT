"""End-to-end pipeline orchestrator for generation, validation, cleaning, warehouse load, docs, and reconciliation."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any
import pandas as pd

from src.config_loader import load_settings
from src.data_cleaner import clean_and_build_star_schema
from src.data_loader import load_raw_transactions
from src.data_validator import validate_transactions
from src.eda_visualizer import compute_business_kpis, generate_eda_charts
from src.generate_sample_data import generate_raw_dataset
from src.oracle_loader import load_warehouse
from src.reconciler import export_powerbi_model_summary, run_reconciliation


def _write_data_quality_report(
    audit: dict[str, Any],
    quarantine_df: pd.DataFrame,
    report_path: Path,
) -> None:
    issue_counts = quarantine_df["dq_issue_type"].value_counts().to_dict() if not quarantine_df.empty else {}
    null_breakdown = audit["null_fixed_breakdown"]

    lines = [
        "# Data Quality & Validation Report",
        "",
        "## 1. Executive Audit Summary",
        f"- **Raw Input Records:** `{audit['raw_row_count']:,}`",
        f"- **Validated Clean Records (`FACT_SALES`):** `{audit['clean_row_count']:,}`",
        f"- **Quarantined / Excluded Records:** `{audit['quarantine_row_count']:,}`",
        f"- **Imputable Null Fields Fixed:** `{audit['null_fixed_count']:,}`",
        f"- **Legitimate Negative Returns Retained (`is_return = 'Y'`):** `{audit['negative_return_count']:,}`",
        "",
        "## 2. Mandatory Constraint Resolution Breakdown",
        "",
        "### A. Duplicate Records Handled",
        f"- **Exact full-row duplicates dropped:** `{audit['exact_duplicate_count']:,}`",
        f"- **Conflicting `(transaction_id, line_number)` key duplicates quarantined:** `{audit['key_duplicate_count']:,}`",
        f"- **Total duplicates removed:** `{audit['duplicate_removed_count']:,}`",
        "",
        "### B. Null Values Handled",
        f"- **Critical missing-key rows quarantined** (`transaction_id`, `unit_price`, etc.): `{audit['critical_null_quarantined']:,}`",
        "- **Non-critical nulls deterministically imputed:**",
    ]
    for col, cnt in null_breakdown.items():
        lines.append(f"  - `{col}`: `{cnt:,}`")

    lines.extend([
        "",
        "### C. Invalid Date Formats Handled",
        f"- **Unparseable or out-of-range dates quarantined:** `{audit['invalid_date_count']:,}`",
        "- Supported mixed input formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`, `YYYY/MM/DD`) standardized to ISO `YYYY-MM-DD`.",
        "",
        "### D. Negative Sales Investigation",
        f"- **Legitimate Customer Returns Retained** (`quantity < 0`, `unit_price > 0`, `order_status = 'Returned'`): `{audit['negative_return_count']:,}`",
        f"- **Corrupted Negative Price / Zero Quantity Quarantined:** `{audit['negative_price_or_zero_qty_count']:,}`",
        f"- **Positive Quantity with Negative Sales Quarantined:** `{audit['positive_qty_negative_sales_count']:,}`",
        f"- **Negative Quantity Marked Completed Quarantined:** `{audit['negative_qty_non_return_count']:,}`",
        "",
        "## 3. Quarantine Log Distribution",
        "",
        "| Quarantine Issue Type | Record Count |",
        "| :--- | ---: |",
    ])
    for issue, cnt in issue_counts.items():
        lines.append(f"| `{issue}` | {cnt:,} |")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_business_insights(
    curated_df: pd.DataFrame,
    kpis: dict[str, Any],
    insights_path: Path,
) -> None:
    top_prod = (
        curated_df.groupby(["product_id", "product_name", "category"], as_index=False)
        .agg(net_sales=("net_sales_amount", "sum"), profit=("gross_profit", "sum"), units=("quantity", "sum"))
        .sort_values("net_sales", ascending=False)
        .head(10)
    )
    reg_perf = (
        curated_df.groupby("region", as_index=False)
        .agg(net_sales=("net_sales_amount", "sum"), profit=("gross_profit", "sum"))
        .sort_values("net_sales", ascending=False)
    )
    reg_perf["share_pct"] = reg_perf["net_sales"] / kpis["total_net_sales"] * 100.0

    chan_perf = (
        curated_df.groupby("sales_channel", as_index=False)
        .agg(net_sales=("net_sales_amount", "sum"), orders=("transaction_id", "nunique"))
        .sort_values("net_sales", ascending=False)
    )
    monthly = (
        curated_df.groupby("year_month", as_index=False)["net_sales_amount"]
        .sum()
        .sort_values("net_sales_amount", ascending=False)
    )
    peak_month = monthly.iloc[0]
    low_month = monthly.iloc[-1]

    lines = [
        "# Executive Business Insights & Recommendations",
        "",
        "## 1. Overall Business Performance Snapshot",
        f"- **Total Net Sales:** `${kpis['total_net_sales']:,.2f}`",
        f"- **Total Gross Profit & Margin:** `${kpis['total_gross_profit']:,.2f}` (`{kpis['gross_margin_pct']:.2f}%`)",
        f"- **Total Completed Orders:** `{kpis['total_completed_orders']:,}`",
        f"- **Average Order Value (AOV):** `${kpis['average_order_value']:,.2f}`",
        f"- **Net Units Sold:** `{kpis['total_net_units_sold']:,}`",
        f"- **Return Rate:** `{kpis['return_rate_pct']:.2f}%`",
        "",
        "## 2. Top 10 Products Driving Revenue",
        "| Rank | Product ID | Product Name | Category | Net Sales | Gross Profit | Net Units |",
        "| :---: | :--- | :--- | :--- | ---: | ---: | ---: |",
    ]
    for rank, (_, r) in enumerate(top_prod.iterrows(), start=1):
        lines.append(
            f"| {rank} | `{r['product_id']}` | {r['product_name']} | {r['category']} | "
            f"${r['net_sales']:,.2f} | ${r['profit']:,.2f} | {int(r['units']):,} |"
        )

    lines.extend([
        "",
        "## 3. Regional & Channel Insights",
        f"- **Leading Region:** `{reg_perf.iloc[0]['region']}` generating `${reg_perf.iloc[0]['net_sales']:,.2f}` ({reg_perf.iloc[0]['share_pct']:.1f}% of net sales).",
        f"- **Channel Mix:** `{chan_perf.iloc[0]['sales_channel']}` leads with `${chan_perf.iloc[0]['net_sales']:,.2f}`, compared to `{chan_perf.iloc[1]['sales_channel']}` at `${chan_perf.iloc[1]['net_sales']:,.2f}`.",
        f"- **Seasonality Peak & Trough:** Highest monthly revenue occurred in `{peak_month['year_month']}` (`${peak_month['net_sales_amount']:,.2f}`), while lowest occurred in `{low_month['year_month']}` (`${low_month['net_sales_amount']:,.2f}`).",
        "",
        "## 4. Actionable Recommendations",
        "1. **Protect Top-10 Inventory Ahead of Q4 Peak:** Pre-allocate safety stock for the top 3 Electronics & Furniture SKUs before November–December demand surges.",
        "2. **Targeted Growth in Under-Indexed Regions:** Launch bundled cross-sell promotions in `Central` (the smallest market share region) to raise AOV.",
        "3. **Return Root-Cause Reduction:** Audit high-return SKUs in E-Commerce and improve sizing/spec clarity on product detail pages to compress Return Rate below 3.0%.",
        "4. **Automated DQ Gatekeeping:** Keep upstream POS/API schema validation active so negative unit prices and malformed dates never reach reporting tables.",
    ])

    insights_path.parent.mkdir(parents=True, exist_ok=True)
    insights_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_full_pipeline(regenerate: bool = False) -> dict[str, Any]:
    """Execute the complete analytics pipeline end-to-end."""
    settings = load_settings()
    paths = settings["resolved_paths"]

    if regenerate or not paths["raw_data"].exists():
        generate_raw_dataset(paths["raw_data"])

    raw_df = load_raw_transactions(paths["raw_data"])
    valid_df, quarantine_df, audit_metrics = validate_transactions(raw_df)
    cleaned_outputs = clean_and_build_star_schema(valid_df, quarantine_df)
    curated_df = cleaned_outputs["curated_df"]

    kpis = compute_business_kpis(curated_df)
    chart_paths = generate_eda_charts(curated_df, audit_metrics)

    wh_result = load_warehouse(paths["processed_dir"], audit_metrics=audit_metrics)
    export_powerbi_model_summary(paths["processed_dir"], paths["powerbi_export"])
    recon_df, recon_passed = run_reconciliation(wh_result["summary"])

    _write_data_quality_report(audit_metrics, quarantine_df, paths["dq_report_md"])
    _write_business_insights(curated_df, kpis, settings["project_root"] / "docs" / "05_business_insights.md")

    return {
        "audit_metrics": audit_metrics,
        "kpis": kpis,
        "charts": chart_paths,
        "warehouse_engine": wh_result["engine"],
        "reconciliation_passed": recon_passed,
        "reconciliation_df": recon_df,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sales Performance Analytics Pipeline")
    parser.add_argument("--all", action="store_true", help="Run full end-to-end pipeline")
    parser.add_argument("--regenerate", action="store_true", help="Force regenerate raw dataset")
    args = parser.parse_args()

    result = run_full_pipeline(regenerate=args.regenerate)
    print("=== Pipeline Complete ===")
    print(f"Warehouse Engine: {result['warehouse_engine']}")
    print(f"Total Net Sales:  ${result['kpis']['total_net_sales']:,.2f}")
    print(f"Clean Rows:       {result['audit_metrics']['clean_row_count']:,}")
    print(f"Quarantined Rows: {result['audit_metrics']['quarantine_row_count']:,}")
    print(f"3-Way Recon Pass: {result['reconciliation_passed']}")
    if not result["reconciliation_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

