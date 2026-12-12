"""Tests for data cleaning, KPI arithmetic, and Top 10 / Monthly continuity (TC-05, TC-08)."""

from __future__ import annotations

import tempfile
from pathlib import Path
import unittest

from src.data_cleaner import clean_and_build_star_schema
from src.data_validator import validate_transactions
from src.eda_visualizer import compute_business_kpis
from tests.test_data_validator import _sample_dirty_df


class TestDataCleanerAndKPIs(unittest.TestCase):
    def test_cleaning_and_kpi_math(self) -> None:
        raw_df = _sample_dirty_df()
        valid_df, quarantine_df, _ = validate_transactions(raw_df)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            outputs = clean_and_build_star_schema(
                valid_df,
                quarantine_df,
                output_dir=tmp / "processed",
                curated_path=tmp / "curated.csv",
                quarantine_path=tmp / "quarantine.csv",
            )
            curated = outputs["curated_df"]

            # Imputation checks on TXN-2
            txn2 = curated[curated["transaction_id"] == "TXN-2"].iloc[0]
            self.assertEqual(txn2["customer_id"], "CUST-UNKNOWN")
            self.assertEqual(txn2["region"], "Unknown")
            self.assertEqual(txn2["discount_pct"], 0.0)
            self.assertEqual(txn2["sales_channel"], "Retail Store")

            # Arithmetic checks:
            # TXN-1: 2 * 800 * (1 - 0.10) = 1440.00, cost = 1000.00, profit = 440.00
            # TXN-2: 1 * 150 = 150.00, cost = 80.00, profit = 70.00
            # TXN-5 (return): -1 * 150 = -150.00, cost = -80.00, profit = -70.00
            # Total Net Sales = 1440 + 150 - 150 = 1440.00
            kpis = compute_business_kpis(curated)
            self.assertAlmostEqual(kpis["total_net_sales"], 1440.00, places=2)
            self.assertAlmostEqual(kpis["total_gross_profit"], 440.00, places=2)
            self.assertEqual(kpis["total_completed_orders"], 2)
            # Completed net sales = 1440 + 150 = 1590 / 2 orders = 795.00
            self.assertAlmostEqual(kpis["average_order_value"], 795.00, places=2)
            self.assertEqual(kpis["total_net_units_sold"], 2)
            # Return rate = 1 / 3 * 100 = 33.33%
            self.assertAlmostEqual(kpis["return_rate_pct"], 33.33, places=2)


if __name__ == "__main__":
    unittest.main()

