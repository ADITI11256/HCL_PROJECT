"""Tests for 3-way reconciliation tolerance enforcement <= 0.1% (TC-07)."""

from __future__ import annotations

import unittest

from src.reconciler import reconcile_metrics


class TestReconciler(unittest.TestCase):
    def test_reconcile_within_tolerance_passes(self) -> None:
        csv_t = {
            "total_net_sales": 100000.00,
            "total_gross_sales": 110000.00,
            "total_gross_profit": 40000.00,
            "total_completed_orders": 500,
            "total_net_units_sold": 1200,
        }
        oracle_t = dict(csv_t)
        # Simulate 0.05% difference in Power BI (within 0.10% tolerance)
        pbi_t = dict(csv_t)
        pbi_t["total_net_sales"] = 100050.00

        df_recon, passed = reconcile_metrics(csv_t, oracle_t, pbi_t, tolerance_pct=0.10)
        self.assertTrue(passed)
        self.assertTrue((df_recon["status"] == "PASS").all())

    def test_reconcile_exceeding_tolerance_fails(self) -> None:
        csv_t = {
            "total_net_sales": 100000.00,
            "total_gross_sales": 110000.00,
            "total_gross_profit": 40000.00,
            "total_completed_orders": 500,
            "total_net_units_sold": 1200,
        }
        oracle_t = dict(csv_t)
        # Simulate 0.15% difference (> 0.10% tolerance)
        pbi_t = dict(csv_t)
        pbi_t["total_net_sales"] = 100150.00

        df_recon, passed = reconcile_metrics(csv_t, oracle_t, pbi_t, tolerance_pct=0.10)
        self.assertFalse(passed)
        net_row = df_recon[df_recon["metric"] == "total_net_sales"].iloc[0]
        self.assertEqual(net_row["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()

