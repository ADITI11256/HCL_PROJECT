"""Tests for Star Schema referential integrity and uniqueness (TC-06)."""

from __future__ import annotations

import tempfile
from pathlib import Path
import unittest

from src.data_cleaner import clean_and_build_star_schema
from src.data_validator import validate_transactions
from tests.test_data_validator import _sample_dirty_df


class TestStarSchemaIntegrity(unittest.TestCase):
    def test_star_schema_keys_and_continuity(self) -> None:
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
            fact = outputs["fact_sales"]
            dim_date = outputs["dim_date"]
            dim_prod = outputs["dim_product"]
            dim_cust = outputs["dim_customer"]
            dim_reg = outputs["dim_region"]

            # Primary key uniqueness
            self.assertTrue(dim_date["date_key"].is_unique)
            self.assertTrue(dim_prod["product_key"].is_unique)
            self.assertTrue(dim_cust["customer_key"].is_unique)
            self.assertTrue(dim_reg["region_key"].is_unique)
            self.assertTrue(fact["sales_key"].is_unique)

            # Foreign key referential integrity
            self.assertTrue(set(fact["date_key"]).issubset(set(dim_date["date_key"])))
            self.assertTrue(set(fact["product_key"]).issubset(set(dim_prod["product_key"])))
            self.assertTrue(set(fact["customer_key"]).issubset(set(dim_cust["customer_key"])))
            self.assertTrue(set(fact["region_key"]).issubset(set(dim_reg["region_key"])))

            # DIM_DATE spans continuous days from 2025-03-15 to 2025-05-15 (62 days)
            self.assertEqual(len(dim_date), 62)


if __name__ == "__main__":
    unittest.main()

