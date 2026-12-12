"""3-way reconciliation engine across Cleaned CSV, Oracle SQL, and Power BI (<= 0.1% variance)."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import pandas as pd

from src.config_loader import load_settings
from src.eda_visualizer import compute_business_kpis


RECON_METRICS = [
    "total_net_sales",
    "total_gross_sales",
    "total_gross_profit",
    "total_completed_orders",
    "total_net_units_sold",
]


def export_powerbi_model_summary(
    processed_dir: Path | None = None,
    export_path: Path | None = None,
) -> Path:
    """Create the Power BI Star Schema control-summary export from fact_sales + dim_region."""
    settings = load_settings()
    paths = settings["resolved_paths"]
    proc_dir = processed_dir or paths["processed_dir"]
    out_file = export_path or paths["powerbi_export"]
    out_file.parent.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(proc_dir / "fact_sales.csv")
    reg = pd.read_csv(proc_dir / "dim_region.csv")
    merged = fact.merge(reg[["region_key", "region_name"]], on="region_key", how="left")

    summary_rows: list[dict[str, Any]] = []
    for region_name, grp in merged.groupby("region_name", sort=True):
        completed = grp[grp["is_return"] == "N"]
        summary_rows.append({
            "region_name": region_name,
            "total_net_sales": round(float(grp["net_sales_amount"].sum()), 2),
            "total_gross_sales": round(float(grp["gross_amount"].sum()), 2),
            "total_gross_profit": round(float(grp["gross_profit"].sum()), 2),
            "total_completed_orders": int(completed["transaction_id"].nunique()),
            "total_net_units_sold": int(grp["quantity"].sum()),
        })

    pd.DataFrame(summary_rows).to_csv(out_file, index=False)
    return out_file


def read_powerbi_totals(export_path: Path) -> dict[str, float]:
    """Aggregate Power BI exported summary table into control totals."""
    pbi_df = pd.read_csv(export_path)
    pbi_df.columns = [c.strip().lower().replace(" ", "_") for c in pbi_df.columns]
    return {
        "total_net_sales": round(float(pbi_df["total_net_sales"].sum()), 2),
        "total_gross_sales": round(float(pbi_df["total_gross_sales"].sum()), 2),
        "total_gross_profit": round(float(pbi_df["total_gross_profit"].sum()), 2),
        "total_completed_orders": int(pbi_df["total_completed_orders"].sum()),
        "total_net_units_sold": int(pbi_df["total_net_units_sold"].sum()),
    }


def reconcile_metrics(
    csv_totals: dict[str, Any],
    oracle_totals: dict[str, Any],
    powerbi_totals: dict[str, Any],
    tolerance_pct: float = 0.10,
) -> tuple[pd.DataFrame, bool]:
    """Compare all 3 sources and enforce max pairwise variance <= tolerance_pct."""
    rows: list[dict[str, Any]] = []
    all_passed = True

    for metric in RECON_METRICS:
        c_val = float(csv_totals[metric])
        o_val = float(oracle_totals[metric])
        p_val = float(powerbi_totals[metric])

        max_diff = max(abs(c_val - o_val), abs(c_val - p_val), abs(o_val - p_val))
        denom = abs(c_val) if abs(c_val) > 0 else 1.0
        variance_pct = round((max_diff / denom) * 100.0, 6)
        passed = variance_pct <= tolerance_pct
        if not passed:
            all_passed = False

        rows.append({
            "metric": metric,
            "csv_value": round(c_val, 2),
            "oracle_value": round(o_val, 2),
            "powerbi_value": round(p_val, 2),
            "max_abs_diff": round(max_diff, 4),
            "max_variance_pct": variance_pct,
            "tolerance_pct": tolerance_pct,
            "status": "PASS" if passed else "FAIL",
        })

    return pd.DataFrame(rows), all_passed


def run_reconciliation(
    oracle_summary: dict[str, Any],
    curated_path: Path | None = None,
    powerbi_export_path: Path | None = None,
    report_csv_path: Path | None = None,
    report_md_path: Path | None = None,
) -> tuple[pd.DataFrame, bool]:
    """Execute full 3-way reconciliation across CSV, Oracle SQL, and Power BI."""
    settings = load_settings()
    paths = settings["resolved_paths"]
    tolerance_pct = float(settings["reconciliation"]["tolerance_pct"])

    cur_file = curated_path or paths["curated_data"]
    pbi_file = powerbi_export_path or paths["powerbi_export"]
    rep_csv = report_csv_path or paths["reconciliation_report_csv"]
    rep_md = report_md_path or paths["reconciliation_report_md"]

    curated_df = pd.read_csv(cur_file)
    csv_totals = compute_business_kpis(curated_df)

    if not pbi_file.exists():
        export_powerbi_model_summary(paths["processed_dir"], pbi_file)
    powerbi_totals = read_powerbi_totals(pbi_file)

    recon_df, all_passed = reconcile_metrics(
        csv_totals=csv_totals,
        oracle_totals=oracle_summary,
        powerbi_totals=powerbi_totals,
        tolerance_pct=tolerance_pct,
    )

    rep_csv.parent.mkdir(parents=True, exist_ok=True)
    recon_df.to_csv(rep_csv, index=False)

    reports_recon_csv = settings["project_root"] / "reports" / "reconciliation_report.csv"
    reports_recon_csv.parent.mkdir(parents=True, exist_ok=True)
    recon_df.to_csv(reports_recon_csv, index=False)

    status_badge = "PASS (All variances ≤ 0.1%)" if all_passed else "FAIL (Variance exceeded 0.1%)"
    md_lines = [
        "# 3-Way Financial Reconciliation Report",
        "",
        f"**Overall Status:** `{status_badge}`  ",
        f"**Tolerance Threshold:** `±{tolerance_pct:.2f}%`  ",
        "",
        "| Metric | Cleaned CSV | Oracle SQL | Power BI | Max Diff | Variance % | Status |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]
    for _, r in recon_df.iterrows():
        md_lines.append(
            f"| `{r['metric']}` | {r['csv_value']:,.2f} | {r['oracle_value']:,.2f} | "
            f"{r['powerbi_value']:,.2f} | {r['max_abs_diff']:,.4f} | "
            f"{r['max_variance_pct']:.4f}% | **{r['status']}** |"
        )
    rep_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return recon_df, all_passed


if __name__ == "__main__":
    from src.oracle_loader import load_warehouse

    wh_result = load_warehouse()
    df_recon, ok = run_reconciliation(wh_result["summary"])
    print(df_recon.to_string(index=False))
    if not ok:
        raise SystemExit(1)

