"""End-to-end integration tests covering MANDATORY TEST CASES 1–8 and Acceptance Criteria."""

from __future__ import annotations

from contextlib import closing
from pathlib import Path
import re
import sqlite3
import unittest
import pandas as pd
from streamlit.testing.v1 import AppTest

from src.dashboard_analytics import (
    apply_dashboard_filters,
    calculate_dashboard_kpis,
    get_monthly_trends,
    get_top_products,
    load_unified_sales_data,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "raw_retail_transactions.csv"
CURATED_CSV = PROJECT_ROOT / "data" / "processed" / "curated_sales_clean.csv"
QUARANTINE_CSV = PROJECT_ROOT / "data" / "quarantine" / "quarantine_records.csv"
SQLITE_DB = PROJECT_ROOT / "data" / "local_oracle_sim.db"
REPORTS_RECON_CSV = PROJECT_ROOT / "reports" / "reconciliation_report.csv"
DQ_REPORT_MD = PROJECT_ROOT / "docs" / "04_data_quality_report.md"
DAX_FILE = PROJECT_ROOT / "powerbi" / "dax_measures.dax"
STREAMLIT_APP = PROJECT_ROOT / "app" / "streamlit_app.py"


class TestMandatoryIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_df = pd.read_csv(RAW_CSV, dtype=str)
        cls.curated_df = pd.read_csv(CURATED_CSV)
        cls.quarantine_df = pd.read_csv(QUARANTINE_CSV, dtype=str)
        cls.unified_df, cls.meta = load_unified_sales_data(CURATED_CSV)

    def test_01_null_values_detected_and_handled(self) -> None:
        """TEST 1: Verify missing values exist in raw, are quarantined/imputed, and curated has 0 nulls."""
        self.assertGreater(int(self.raw_df.isna().sum().sum()), 0)
        self.assertIn("MISSING_CRITICAL_FIELD", set(self.quarantine_df["dq_issue_type"]))
        self.assertEqual(int(self.curated_df.isna().sum().sum()), 0)

    def test_02_duplicate_records_identified_and_processed(self) -> None:
        """TEST 2: Verify duplicates are quarantined and curated data has unique (transaction_id, line_number)."""
        self.assertGreater(int(self.raw_df.duplicated().sum()), 0)
        issues = set(self.quarantine_df["dq_issue_type"])
        self.assertIn("EXACT_DUPLICATE_ROW", issues)
        self.assertIn("DUPLICATE_TRANSACTION_LINE", issues)
        self.assertFalse(self.curated_df.duplicated(subset=["transaction_id", "line_number"]).any())

    def test_03_negative_sales_investigated_and_documented(self) -> None:
        """TEST 3: Verify negative amounts are separated into valid returns vs quarantined anomalies."""
        issues = set(self.quarantine_df["dq_issue_type"])
        self.assertIn("NEGATIVE_OR_ZERO_PRICE_OR_QTY", issues)
        self.assertIn("POSITIVE_QTY_NEGATIVE_SALES_ANOMALY", issues)
        self.assertIn("NEGATIVE_QTY_NON_RETURN_ANOMALY", issues)

        neg_clean = self.curated_df[self.curated_df["net_sales_amount"] < 0]
        self.assertGreater(len(neg_clean), 0)
        self.assertTrue((neg_clean["is_return"] == "Y").all())
        self.assertTrue((neg_clean["order_status"] == "Returned").all())
        self.assertTrue((neg_clean["unit_price"] > 0).all())
        self.assertIn("Negative Sales Investigation", DQ_REPORT_MD.read_text(encoding="utf-8"))

    def test_04_invalid_dates_detected_and_standardized(self) -> None:
        """TEST 4: Verify invalid dates are quarantined and all clean dates match ISO YYYY-MM-DD."""
        self.assertIn("INVALID_DATE_FORMAT", set(self.quarantine_df["dq_issue_type"]))
        iso_ok = self.curated_df["order_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$").all()
        self.assertTrue(iso_ok)
        parsed = pd.to_datetime(self.curated_df["order_date"], format="%Y-%m-%d", errors="coerce")
        self.assertFalse(parsed.isna().any())

    def test_05_region_slicer_updates_kpis_and_streamlit_ui(self) -> None:
        """TEST 5: Verify regional filtering works in analytics and live Streamlit AppTest."""
        east_df = apply_dashboard_filters(
            self.unified_df,
            self.unified_df["order_date"].min(),
            self.unified_df["order_date"].max(),
            regions=["East"],
            categories=sorted(self.unified_df["category"].unique().tolist()),
        )
        east_kpis = calculate_dashboard_kpis(east_df, has_profit=True)

        at = AppTest.from_file(str(STREAMLIT_APP), default_timeout=20)
        at.run()
        at.multiselect(key="filter_regions").set_value(["East"]).run()
        self.assertFalse(at.exception)

        rendered_html = " ".join(m.value for m in at.markdown)
        self.assertIn(f"${east_kpis['total_net_revenue']:,.2f}", rendered_html)
        self.assertIn(f"{east_kpis['completed_orders']:,}", rendered_html)

    def test_06_top_10_products_matches_manual_and_sql(self) -> None:
        """TEST 6: Verify Top 10 product ranking across Pandas manual calc, Dashboard helper, and SQL."""
        manual_top10 = (
            self.curated_df.groupby(["product_id", "product_name"], as_index=False)["net_sales_amount"]
            .sum()
            .sort_values("net_sales_amount", ascending=False)
            .head(10)
            .reset_index(drop=True)
        )
        dash_top10 = get_top_products(self.unified_df, top_n=10)

        with closing(sqlite3.connect(SQLITE_DB)) as conn:
            sql_top10 = pd.read_sql_query(
                """
                SELECT
                    p.product_id,
                    p.product_name,
                    ROUND(SUM(f.net_sales_amount), 2) AS net_sales
                FROM FACT_SALES f
                JOIN DIM_PRODUCT p ON f.product_key = p.product_key
                GROUP BY p.product_id, p.product_name
                ORDER BY net_sales DESC
                LIMIT 10
                """,
                conn,
            )

        self.assertEqual(len(manual_top10), 10)
        self.assertEqual(manual_top10["product_id"].tolist(), dash_top10["stock_code"].tolist())
        self.assertEqual(manual_top10["product_id"].tolist(), sql_top10["product_id"].tolist())
        for i in range(10):
            self.assertAlmostEqual(float(manual_top10.loc[i, "net_sales_amount"]), float(sql_top10.loc[i, "net_sales"]), places=2)
            self.assertAlmostEqual(float(dash_top10.loc[i, "net_sales"]), float(sql_top10.loc[i, "net_sales"]), places=2)

    def test_07_monthly_sales_matches_sql_aggregation(self) -> None:
        """TEST 7: Verify monthly trends across all 24 months match SQL aggregation."""
        dash_monthly = get_monthly_trends(self.unified_df)
        with closing(sqlite3.connect(SQLITE_DB)) as conn:
            sql_monthly = pd.read_sql_query(
                """
                SELECT
                    d.year_month,
                    ROUND(SUM(f.net_sales_amount), 2) AS net_sales,
                    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END) AS completed_orders
                FROM FACT_SALES f
                JOIN DIM_DATE d ON f.date_key = d.date_key
                GROUP BY d.year_month
                ORDER BY d.year_month
                """,
                conn,
            )

        self.assertEqual(len(dash_monthly), len(sql_monthly))
        self.assertEqual(dash_monthly["year_month"].tolist(), sql_monthly["year_month"].tolist())
        for i in range(len(sql_monthly)):
            self.assertAlmostEqual(float(dash_monthly.loc[i, "net_sales"]), float(sql_monthly.loc[i, "net_sales"]), places=2)
            self.assertEqual(int(dash_monthly.loc[i, "completed_orders"]), int(sql_monthly.loc[i, "completed_orders"]))

    def test_08_cross_platform_reconciliation_and_acceptance_criteria(self) -> None:
        """TEST 8: Verify CSV, SQL Warehouse, and Power BI reconcile <= 0.1% and DAX/slicer specs hold."""
        recon_df = pd.read_csv(REPORTS_RECON_CSV)
        self.assertFalse(recon_df.empty)
        self.assertTrue((recon_df["status"] == "PASS").all())
        self.assertTrue((recon_df["max_variance_pct"] <= 0.10).all())

        # Verify Power BI DAX measures exist for 5+ KPIs & Top 10 ranking
        dax_text = DAX_FILE.read_text(encoding="utf-8")
        for measure in [
            "Total Net Sales =",
            "Gross Margin % =",
            "Total Completed Orders =",
            "Average Order Value =",
            "Total Net Units Sold =",
            "Return Rate % =",
            "Product Revenue Rank =",
        ]:
            self.assertIn(measure, dax_text)


if __name__ == "__main__":
    unittest.main()
