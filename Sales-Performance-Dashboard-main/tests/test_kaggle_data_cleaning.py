"""Unit tests for Kaggle Online Retail cleaning and EDA modules (using isolated temp files)."""

from __future__ import annotations

import tempfile
from pathlib import Path
import unittest
import pandas as pd

from src.data_cleaning import run_cleaning_pipeline
from src.eda import run_eda_pipeline


class TestKaggleDataCleaningAndEDA(unittest.TestCase):
    def test_full_kaggle_cleaning_and_eda_flow(self) -> None:
        # Small temporary test fixture exercising every Kaggle data quality rule
        rows = [
            # 1. Valid UK sale (ISO-8859-1 friendly string, MM/DD/YYYY HH:MM)
            {"InvoiceNo": "536365", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": 6, "InvoiceDate": "12/1/2010 8:26", "UnitPrice": 2.55, "CustomerID": "17850", "Country": "United Kingdom"},
            # 2. Exact duplicate of row 1 -> quarantined
            {"InvoiceNo": "536365", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": 6, "InvoiceDate": "12/1/2010 8:26", "UnitPrice": 2.55, "CustomerID": "17850", "Country": "United Kingdom"},
            # 3. Missing Description recoverable via StockCode 85123A + Missing CustomerID -> imputed
            {"InvoiceNo": "536366", "StockCode": "85123A", "Description": None, "Quantity": 2, "InvoiceDate": "12/2/2010 9:00", "UnitPrice": 2.55, "CustomerID": None, "Country": "EIRE"},
            # 4. Unrecoverable missing Description -> quarantined
            {"InvoiceNo": "536367", "StockCode": "99999X", "Description": None, "Quantity": 1, "InvoiceDate": "12/2/2010 9:15", "UnitPrice": 5.00, "CustomerID": "13047", "Country": "France"},
            # 5. Legitimate 'C' cancellation/return -> retained & flagged is_return=True
            {"InvoiceNo": "C536379", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": -1, "InvoiceDate": "12/3/2010 10:00", "UnitPrice": 2.55, "CustomerID": "17850", "Country": "United Kingdom"},
            # 6. Negative UnitPrice (bad debt) -> quarantined
            {"InvoiceNo": "A563185", "StockCode": "B", "Description": "Adjust bad debt", "Quantity": 1, "InvoiceDate": "08/12/2011 14:50", "UnitPrice": -100.0, "CustomerID": None, "Country": "United Kingdom"},
            # 7. Zero UnitPrice -> quarantined
            {"InvoiceNo": "536368", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": 1, "InvoiceDate": "12/3/2010 10:30", "UnitPrice": 0.0, "CustomerID": "17850", "Country": "United Kingdom"},
            # 8. Negative Quantity without 'C' prefix -> quarantined
            {"InvoiceNo": "536369", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": -3, "InvoiceDate": "12/3/2010 11:00", "UnitPrice": 2.55, "CustomerID": None, "Country": "United Kingdom"},
            # 9. Invalid date -> quarantined
            {"InvoiceNo": "536370", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": 1, "InvoiceDate": "99/99/2010", "UnitPrice": 2.55, "CustomerID": "17850", "Country": "Germany"},
            # 10. Non-merchandise service fee code POST -> retained & flagged is_service_fee=True
            {"InvoiceNo": "536371", "StockCode": "POST", "Description": "POSTAGE", "Quantity": 1, "InvoiceDate": "2011-01-15 12:00:00", "UnitPrice": 18.00, "CustomerID": "12583", "Country": "France"},
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            raw_csv = tmp / "data.csv"
            cleaned_csv = tmp / "cleaned.csv"
            quar_csv = tmp / "quarantine.csv"
            dq_csv = tmp / "dq_report.csv"
            fig_dir = tmp / "figures"
            kpi_csv = tmp / "kpis.csv"

            pd.DataFrame(rows).to_csv(raw_csv, index=False, encoding="ISO-8859-1")

            clean_res = run_cleaning_pipeline(
                raw_path=raw_csv,
                cleaned_path=cleaned_csv,
                quarantine_path=quar_csv,
                dq_report_path=dq_csv,
            )

            cleaned = clean_res["cleaned_df"]
            quar = clean_res["quarantine_df"]
            dq = clean_res["dq_report_df"]

            # Expected retained rows: #1, #3, #5 (return), #10 (POST) = 4 rows
            self.assertEqual(len(cleaned), 4)
            # Expected quarantined rows: #2, #4, #6, #7, #8, #9 = 6 rows
            self.assertEqual(len(quar), 6)
            self.assertTrue(dq_csv.exists())
            self.assertFalse(dq.empty)

            # Check imputations and flags
            row_3 = cleaned[cleaned["invoice_no"] == "536366"].iloc[0]
            self.assertEqual(row_3["description"], "WHITE HANGING HEART T-LIGHT HOLDER")
            self.assertTrue(bool(row_3["description_imputed"]))
            self.assertEqual(row_3["customer_id"], "GUEST_UNKNOWN")
            self.assertTrue(bool(row_3["is_guest_customer"]))
            self.assertEqual(row_3["country"], "Ireland")
            self.assertEqual(row_3["region"], "Western Europe")

            row_5 = cleaned[cleaned["invoice_no"] == "C536379"].iloc[0]
            self.assertTrue(bool(row_5["is_return"]))
            self.assertAlmostEqual(float(row_5["line_total"]), -2.55, places=2)

            row_10 = cleaned[cleaned["invoice_no"] == "536371"].iloc[0]
            self.assertTrue(bool(row_10["is_service_fee"]))
            self.assertEqual(row_10["invoice_date"], "2011-01-15")

            # Run EDA on cleaned CSV
            eda_res = run_eda_pipeline(
                cleaned_path=cleaned_csv,
                figures_dir=fig_dir,
                kpi_summary_path=kpi_csv,
            )
            self.assertEqual(len(eda_res["charts"]), 5)
            for chart_path in eda_res["charts"]:
                self.assertTrue(chart_path.exists())
            self.assertTrue(kpi_csv.exists())


if __name__ == "__main__":
    unittest.main()

