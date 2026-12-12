"""Tests for data validation, null handling, duplicates, dates, and negative sales rules (TC-01..TC-04)."""

from __future__ import annotations

import unittest
import pandas as pd

from src.data_validator import validate_transactions


def _sample_dirty_df() -> pd.DataFrame:
    base_rows = [
        # 1. Clean row (ISO date)
        {
            "transaction_id": "TXN-1", "line_number": "1", "order_date": "2025-03-15",
            "product_id": "SKU-101", "product_name": "ProBook", "category": "Electronics", "sub_category": "Laptops",
            "unit_cost": "500.00", "unit_price": "800.00", "quantity": "2", "discount_pct": "10.0",
            "raw_sales_amount": "1440.00", "customer_id": "CUST-1", "customer_segment": "Consumer",
            "region_code": "REG-N", "region": "North", "state_province": "Illinois", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Credit Card", "order_status": "Completed",
        },
        # 2. Exact duplicate of row 1 -> should be dropped (EXACT_DUPLICATE_ROW)
        {
            "transaction_id": "TXN-1", "line_number": "1", "order_date": "2025-03-15",
            "product_id": "SKU-101", "product_name": "ProBook", "category": "Electronics", "sub_category": "Laptops",
            "unit_cost": "500.00", "unit_price": "800.00", "quantity": "2", "discount_pct": "10.0",
            "raw_sales_amount": "1440.00", "customer_id": "CUST-1", "customer_segment": "Consumer",
            "region_code": "REG-N", "region": "North", "state_province": "Illinois", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Credit Card", "order_status": "Completed",
        },
        # 3. Conflicting key duplicate of TXN-1 line 1 -> quarantined (DUPLICATE_TRANSACTION_LINE)
        {
            "transaction_id": "TXN-1", "line_number": "1", "order_date": "2025-03-15",
            "product_id": "SKU-101", "product_name": "ProBook", "category": "Electronics", "sub_category": "Laptops",
            "unit_cost": "500.00", "unit_price": "800.00", "quantity": "3", "discount_pct": "10.0",
            "raw_sales_amount": "2160.00", "customer_id": "CUST-1", "customer_segment": "Consumer",
            "region_code": "REG-N", "region": "North", "state_province": "Illinois", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Credit Card", "order_status": "Completed",
        },
        # 4. Mixed date DD/MM/YYYY + imputable nulls (region, discount_pct, customer_id)
        {
            "transaction_id": "TXN-2", "line_number": "1", "order_date": "25/04/2025",
            "product_id": "SKU-102", "product_name": "Headphones", "category": "Electronics", "sub_category": "Audio",
            "unit_cost": "80.00", "unit_price": "150.00", "quantity": "1", "discount_pct": pd.NA,
            "raw_sales_amount": "150.00", "customer_id": pd.NA, "customer_segment": "VIP",
            "region_code": pd.NA, "region": pd.NA, "state_province": pd.NA, "country": "USA",
            "sales_channel": "retail store", "payment_method": "Cash", "order_status": "Completed",
        },
        # 5. Missing critical field (unit_price is NA) -> quarantined
        {
            "transaction_id": "TXN-3", "line_number": "1", "order_date": "2025-05-01",
            "product_id": "SKU-102", "product_name": "Headphones", "category": "Electronics", "sub_category": "Audio",
            "unit_cost": "80.00", "unit_price": pd.NA, "quantity": "1", "discount_pct": "0",
            "raw_sales_amount": "150.00", "customer_id": "CUST-2", "customer_segment": "Consumer",
            "region_code": "REG-S", "region": "South", "state_province": "Texas", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Debit Card", "order_status": "Completed",
        },
        # 6. Invalid calendar date (2025-02-30) -> quarantined
        {
            "transaction_id": "TXN-4", "line_number": "1", "order_date": "2025-02-30",
            "product_id": "SKU-102", "product_name": "Headphones", "category": "Electronics", "sub_category": "Audio",
            "unit_cost": "80.00", "unit_price": "150.00", "quantity": "1", "discount_pct": "0",
            "raw_sales_amount": "150.00", "customer_id": "CUST-2", "customer_segment": "Consumer",
            "region_code": "REG-S", "region": "South", "state_province": "Texas", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Debit Card", "order_status": "Completed",
        },
        # 7. Legitimate return (quantity < 0, unit_price > 0, order_status = Returned) -> KEPT with is_return = Y
        {
            "transaction_id": "TXN-5", "line_number": "1", "order_date": "15-May-2025",
            "product_id": "SKU-102", "product_name": "Headphones", "category": "Electronics", "sub_category": "Audio",
            "unit_cost": "80.00", "unit_price": "150.00", "quantity": "-1", "discount_pct": "0",
            "raw_sales_amount": "-150.00", "customer_id": "CUST-3", "customer_segment": "Corporate",
            "region_code": "REG-E", "region": "East", "state_province": "New York", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Credit Card", "order_status": "Returned",
        },
        # 8. Corrupted negative unit_price -> quarantined
        {
            "transaction_id": "TXN-6", "line_number": "1", "order_date": "06-10-2025",
            "product_id": "SKU-102", "product_name": "Headphones", "category": "Electronics", "sub_category": "Audio",
            "unit_cost": "80.00", "unit_price": "-150.00", "quantity": "1", "discount_pct": "0",
            "raw_sales_amount": "-150.00", "customer_id": "CUST-3", "customer_segment": "Corporate",
            "region_code": "REG-E", "region": "East", "state_province": "New York", "country": "USA",
            "sales_channel": "E-Commerce", "payment_method": "Credit Card", "order_status": "Completed",
        },
        # 9. Positive qty with negative sales -> quarantined
        {
            "transaction_id": "TXN-7", "line_number": "1", "order_date": "2025-06-11",
            "product_id": "SKU-102", "product_name": "Headphones", "category": "Electronics", "sub_category": "Audio",
            "unit_cost": "80.00", "unit_price": "150.00", "quantity": "2", "discount_pct": "0",
            "raw_sales_amount": "-300.00", "customer_id": "CUST-3", "customer_segment": "Corporate",
            "region_code": "REG-W", "region": "West", "state_province": "California", "country": "USA",
            "sales_channel": "Retail Store", "payment_method": "Cash", "order_status": "Completed",
        },
    ]
    return pd.DataFrame(base_rows)


class TestDataValidator(unittest.TestCase):
    def test_validation_rules(self) -> None:
        raw_df = _sample_dirty_df()
        valid_df, quarantine_df, audit = validate_transactions(raw_df)

        # Only TXN-1, TXN-2, TXN-5 should remain valid
        self.assertEqual(len(valid_df), 3)
        self.assertEqual(set(valid_df["transaction_id"]), {"TXN-1", "TXN-2", "TXN-5"})

        # Check legitimate return flag
        ret_row = valid_df[valid_df["transaction_id"] == "TXN-5"].iloc[0]
        self.assertEqual(ret_row["is_return"], "Y")

        # Check quarantine counts
        issues = set(quarantine_df["dq_issue_type"].tolist())
        self.assertIn("EXACT_DUPLICATE_ROW", issues)
        self.assertIn("DUPLICATE_TRANSACTION_LINE", issues)
        self.assertIn("MISSING_CRITICAL_FIELD", issues)
        self.assertIn("INVALID_DATE_FORMAT", issues)
        self.assertIn("NEGATIVE_OR_ZERO_PRICE_OR_QTY", issues)
        self.assertIn("POSITIVE_QTY_NEGATIVE_SALES_ANOMALY", issues)

        # Check audit numbers
        self.assertEqual(audit["duplicate_removed_count"], 2)
        self.assertEqual(audit["negative_return_count"], 1)
        self.assertEqual(audit["invalid_date_count"], 1)
        self.assertEqual(audit["null_fixed_count"], 3)


if __name__ == "__main__":
    unittest.main()

