"""Tests for dashboard analytics, dynamic filtering, Plotly charts, and all 6 page views."""

from __future__ import annotations

import tempfile
from pathlib import Path
import unittest
import pandas as pd

from src.dashboard_analytics import (
    apply_dashboard_filters,
    build_category_bar_chart,
    build_monthly_orders_aov_chart,
    build_monthly_trend_chart,
    build_regional_bar_chart,
    build_regional_share_donut,
    build_top_products_chart,
    calculate_dashboard_kpis,
    generate_dynamic_insights,
    get_category_performance,
    get_monthly_trends,
    get_regional_performance,
    get_top_products,
    load_data_quality_artifacts,
    load_unified_sales_data,
)


class TestDashboardAnalytics(unittest.TestCase):
    def test_real_curated_dataset_filters_kpis_and_charts(self) -> None:
        df, meta = load_unified_sales_data()
        self.assertGreater(len(df), 0)

        # Full dataset KPIs
        full_kpis = calculate_dashboard_kpis(df, has_profit=meta["has_profit"])
        self.assertGreater(full_kpis["total_net_revenue"], 0)
        self.assertGreater(full_kpis["completed_orders"], 0)
        self.assertGreater(full_kpis["average_order_value"], 0)
        self.assertGreater(full_kpis["net_units_sold"], 0)
        self.assertGreaterEqual(full_kpis["return_rate_pct"], 0)

        # Filter interaction: subset by date, single region, single category
        regions = sorted(df["region"].unique().tolist())
        categories = sorted(df["category"].unique().tolist())
        mid_date = df["order_date"].median()

        filtered = apply_dashboard_filters(
            df,
            start_date=df["order_date"].min(),
            end_date=mid_date,
            regions=[regions[0]],
            categories=[categories[0]],
        )
        self.assertGreater(len(filtered), 0)
        self.assertLess(len(filtered), len(df))

        filt_kpis = calculate_dashboard_kpis(filtered, has_profit=meta["has_profit"])
        self.assertNotEqual(filt_kpis["total_net_revenue"], full_kpis["total_net_revenue"])

        # Top 10 products, monthly trends, regional & category aggregations + Plotly figures
        monthly = get_monthly_trends(filtered)
        top_prod = get_top_products(filtered, top_n=10)
        reg_df = get_regional_performance(filtered)
        cat_df = get_category_performance(filtered)

        self.assertLessEqual(len(top_prod), 10)
        self.assertTrue(len(build_monthly_trend_chart(monthly).data) >= 1)
        self.assertTrue(len(build_monthly_orders_aov_chart(monthly).data) >= 1)
        self.assertTrue(len(build_top_products_chart(top_prod).data) >= 1)
        self.assertTrue(len(build_regional_bar_chart(reg_df).data) >= 1)
        self.assertTrue(len(build_regional_share_donut(reg_df).data) >= 1)
        self.assertTrue(len(build_category_bar_chart(cat_df).data) >= 1)

        # Insights & Data Quality artifacts
        insights = generate_dynamic_insights(filtered, currency=meta["currency_symbol"])
        self.assertGreaterEqual(len(insights), 3)
        dq = load_data_quality_artifacts(meta["schema_type"])
        self.assertIn("dq_report_df", dq)

        # Empty filter state should not crash
        empty = apply_dashboard_filters(df, df["order_date"].min(), df["order_date"].max(), [], [])
        self.assertEqual(len(empty), 0)
        empty_kpis = calculate_dashboard_kpis(empty)
        self.assertEqual(empty_kpis["total_net_revenue"], 0.0)

    def test_kaggle_cleaned_schema_normalization(self) -> None:
        sample = pd.DataFrame([
            {
                "invoice_no": "536365", "stock_code": "85123A",
                "description": "WHITE HANGING HEART T-LIGHT HOLDER",
                "quantity": 6, "unit_price": 2.55, "line_total": 15.30,
                "invoice_timestamp": "2010-12-01 08:26:00",
                "invoice_date": "2010-12-01", "year_month": "2010-12",
                "year": 2010, "month": 12, "customer_id": "17850",
                "country": "United Kingdom", "region": "United Kingdom",
                "transaction_type": "Sale", "is_return": False,
                "is_guest_customer": False, "description_imputed": False,
                "is_service_fee": False, "is_unusual_outlier": False,
            },
            {
                "invoice_no": "C536379", "stock_code": "POST",
                "description": "POSTAGE",
                "quantity": -1, "unit_price": 15.00, "line_total": -15.00,
                "invoice_timestamp": "2010-12-02 09:00:00",
                "invoice_date": "2010-12-02", "year_month": "2010-12",
                "year": 2010, "month": 12, "customer_id": "GUEST_UNKNOWN",
                "country": "France", "region": "Western Europe",
                "transaction_type": "Return_Cancellation", "is_return": True,
                "is_guest_customer": True, "description_imputed": False,
                "is_service_fee": True, "is_unusual_outlier": False,
            },
        ])
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "cleaned_retail_sales.csv"
            sample.to_csv(p, index=False)
            df, meta = load_unified_sales_data(p)
            self.assertEqual(meta["schema_type"], "kaggle_online_retail")
            self.assertEqual(meta["currency_symbol"], "£")
            self.assertIn("Lighting & Candles", df["category"].tolist())
            self.assertIn("Service & Postage", df["category"].tolist())


if __name__ == "__main__":
    unittest.main()

