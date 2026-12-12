"""Static validation tests for Oracle SQL scripts in database/."""

from __future__ import annotations

from pathlib import Path
import re
import unittest


DATABASE_DIR = Path(__file__).resolve().parent.parent / "database"


class TestOracleSQLScripts(unittest.TestCase):
    def test_required_sql_files_exist(self) -> None:
        expected = [
            "01_create_tables.sql",
            "02_load_data.sql",
            "03_views.sql",
            "04_analysis_queries.sql",
            "05_validation.sql",
        ]
        for fname in expected:
            self.assertTrue((DATABASE_DIR / fname).exists(), f"Missing {fname}")

    def test_star_schema_tables_and_constraints(self) -> None:
        ddl = (DATABASE_DIR / "01_create_tables.sql").read_text(encoding="utf-8")
        for table in ["SALES_FACT", "PRODUCT_DIM", "DATE_DIM", "REGION_DIM", "CUSTOMER_DIM"]:
            self.assertIn(f"CREATE TABLE {table}", ddl)
        self.assertIn("PRIMARY KEY", ddl)
        self.assertEqual(ddl.count("FOREIGN KEY"), 4)

    def test_oracle_compatibility_no_mysql_postgres_syntax(self) -> None:
        forbidden_patterns = [
            r"\bAUTO_INCREMENT\b",
            r"\bSERIAL\b",
            r"\bIF\s+NOT\s+EXISTS\b",
            r"\bDATE_FORMAT\b",
            r"\bLIMIT\s+\d+\b",
        ]
        for sql_file in DATABASE_DIR.glob("*.sql"):
            text = sql_file.read_text(encoding="utf-8")
            # Strip single-line comments before scanning
            no_comments = "\n".join(line for line in text.splitlines() if not line.strip().startswith("--"))
            for pat in forbidden_patterns:
                self.assertIsNone(
                    re.search(pat, no_comments, flags=re.IGNORECASE),
                    f"Non-Oracle syntax {pat} found in {sql_file.name}",
                )

    def test_analysis_queries_contain_required_clauses(self) -> None:
        sql = (DATABASE_DIR / "04_analysis_queries.sql").read_text(encoding="utf-8").upper()
        for keyword in [
            "SELECT", "WHERE", "JOIN", "GROUP BY", "HAVING", "ORDER BY",
            "SUM(", "COUNT(", "AVG(", "DENSE_RANK(", "LAG(", "OVER (",
        ]:
            self.assertIn(keyword, sql, f"Missing SQL requirement {keyword} in 04_analysis_queries.sql")


if __name__ == "__main__":
    unittest.main()

