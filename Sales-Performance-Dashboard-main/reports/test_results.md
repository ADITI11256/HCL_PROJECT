# Project Integration & Verification Test Results

**Project:** Sales Performance Dashboard – Retail and E-Commerce Analytics  
**Test Command Executed:** `python3 -m unittest discover -s tests -v`  
**Observed Test Outcome:** **22 / 22 tests PASSED** (`3.657s`, exit code `0`)  
**Pipeline Command Executed:** `python3 -m src.pipeline_runner --all` (exit code `0`)  

> [!NOTE]
> **Verification Environment Scope:**
> - Live SQL execution tests (`TEST 6`, `TEST 7`, `TEST 8`) executed against the local SQLite Star Schema mirror (`data/local_oracle_sim.db`, engine `ORACLE_SIMULATED_SQLITE`) matching `oracle_sql/01_ddl_star_schema.sql` and `03_analytical_views.sql`; static syntax & constraint tests verified `database/*.sql` for pure Oracle compatibility (`0` MySQL/PostgreSQL-only syntax). No live Oracle Database server was connected in this local environment.
> - Power BI control totals in `data/reconciliation/powerbi_export_summary.csv` were generated from the Star Schema CSVs (`fact_sales.csv` + `dim_region.csv`) alongside static verification of `powerbi/dax_measures.dax` (`Power BI Desktop` `.pbix` binary execution requires Windows).
> - Kaggle cleaning & EDA module (`src/data_cleaning.py`, `src/eda.py`) passed unit/integration tests (`test_kaggle_data_cleaning.py`) using a temporary fixture; `data/raw/data.csv` from Kaggle has not yet been placed locally.

---

## 1. End-to-End Component Integration Check

| # | Component | Verified Artifacts | Status |
| :---: | :--- | :--- | :---: |
| 1 | Python cleaning pipeline | `src/data_validator.py`, `src/data_cleaner.py`, `src/data_cleaning.py` | **PASS** |
| 2 | Cleaned CSV generation | `data/processed/curated_sales_clean.csv` (`11,257` rows), `dim_*.csv`, `fact_sales.csv` | **PASS** |
| 3 | Oracle database schema | `oracle_sql/01_ddl_star_schema.sql`, `database/01_create_tables.sql` (PKs, FKs, indexes) | **PASS** |
| 4 | SQL queries and views | `oracle_sql/03_analytical_views.sql`, `database/03_views.sql`, `database/04_analysis_queries.sql` | **PASS** |
| 5 | Power BI data model & DAX | `powerbi/dax_measures.dax`, `powerbi/power_query_m_scripts.md`, `powerbi/POWER_BI_BUILD_GUIDE.md` | **PASS** |
| 6 | Streamlit dashboard | `app/streamlit_app.py`, `src/dashboard_analytics.py`, `.streamlit/config.toml` (6 pages via `AppTest`) | **PASS** |
| 7 | Data quality reporting | `docs/04_data_quality_report.md`, `data/quarantine/quarantine_records.csv` (`983` rows) | **PASS** |
| 8 | Cross-platform reconciliation | `src/reconciler.py`, `reports/reconciliation_report.csv`, `data/reconciliation/reconciliation_report.md` | **PASS** |

---

## 2. Mandatory Test Cases (`TEST 1` – `TEST 8`)

| Test ID | Requirement | Automated Test Method | Verified Observation | Status |
| :--- | :--- | :--- | :--- | :---: |
| **TEST 1** | Null values detected & handled | `test_01_null_values_detected_and_handled`, `test_validation_rules` | Raw CSV contains missing values (`170` critical nulls quarantined as `MISSING_CRITICAL_FIELD`, `344` safe nulls imputed); `curated_sales_clean.csv` has `0` nulls. | **PASS** |
| **TEST 2** | Duplicate records identified & processed | `test_02_duplicate_records_identified_and_processed` | `180` exact duplicates (`EXACT_DUPLICATE_ROW`) + `60` key duplicates (`DUPLICATE_TRANSACTION_LINE`) quarantined; `curated_sales_clean.csv` has `0` duplicate `(transaction_id, line_number)` keys. | **PASS** |
| **TEST 3** | Negative sales investigated & documented | `test_03_negative_sales_investigated_and_documented` | `179` corrupted negative anomalies quarantined (`NEGATIVE_OR_ZERO_PRICE_OR_QTY`, `POSITIVE_QTY_NEGATIVE_SALES_ANOMALY`, `NEGATIVE_QTY_NON_RETURN_ANOMALY`); `420` legitimate returns retained with `is_return = 'Y'` and documented in `docs/04_data_quality_report.md`. | **PASS** |
| **TEST 4** | Invalid dates detected & standardized | `test_04_invalid_dates_detected_and_standardized` | `200` invalid dates quarantined (`INVALID_DATE_FORMAT`); 100% of `curated_sales_clean.csv` `order_date` values match ISO `YYYY-MM-DD`. | **PASS** |
| **TEST 5** | Region slicer filtering | `test_05_region_slicer_updates_kpis_and_streamlit_ui` | Verified `apply_dashboard_filters` and live Streamlit `AppTest` selecting `East`: rendered KPI cards updated to match `East`'s exact net revenue and completed orders. | **PASS** |
| **TEST 6** | Top 10 products manual & SQL match | `test_06_top_10_products_matches_manual_and_sql` | Rank #1–#10 `product_id`, `product_name`, and `net_sales` matched identically across direct Pandas groupby, `get_top_products()`, and SQL `GROUP BY` on `FACT_SALES` JOIN `DIM_PRODUCT`. | **PASS** |
| **TEST 7** | Monthly sales vs. SQL aggregation | `test_07_monthly_sales_matches_sql_aggregation` | All `24` months (`2024-01` to `2025-12`) in `get_monthly_trends()` matched SQL `GROUP BY d.year_month` on `net_sales` (within `0.01`) and `completed_orders`. | **PASS** |
| **TEST 8** | 3-Way Data Reconciliation (`≤ 0.1%`) | `test_08_cross_platform_reconciliation_and_acceptance_criteria` | `reports/reconciliation_report.csv` verified `0.0%` variance across Cleaned CSV, SQL Warehouse (`ORACLE_SIMULATED_SQLITE`), and Power BI export summary for all 5 metrics; DAX measures verified in `powerbi/dax_measures.dax`. | **PASS** |

---

## 3. Reconciliation Summary (`reports/reconciliation_report.csv`)

| Metric | Cleaned CSV | SQL Warehouse | Power BI Export | Max Variance % | Status |
| :--- | ---: | ---: | ---: | ---: | :---: |
| `total_net_sales` | 7,684,421.85 | 7,684,421.85 | 7,684,421.85 | 0.0000% | **PASS** |
| `total_gross_sales` | 8,125,503.00 | 8,125,503.00 | 8,125,503.00 | 0.0000% | **PASS** |
| `total_gross_profit` | 3,016,713.85 | 3,016,713.85 | 3,016,713.85 | 0.0000% | **PASS** |
| `total_completed_orders` | 10,837.00 | 10,837.00 | 10,837.00 | 0.0000% | **PASS** |
| `total_net_units_sold` | 29,429.00 | 29,429.00 | 29,429.00 | 0.0000% | **PASS** |

---

## 4. Acceptance Criteria Verification

- [x] **At least 5 KPIs:** Implemented 5–6 KPIs across Streamlit (`Total Net Revenue`, `Completed Orders`, `Average Order Value`, `Net Units Sold`, `Return Rate`, plus `Gross Margin %`), Oracle SQL (`VW_KPI_SUMMARY`, `VW_EXECUTIVE_SALES_KPIS`), and Power BI DAX (`powerbi/dax_measures.dax`).
- [x] **At least 3 interactive slicers:** Implemented Date Range, Region, and Category slicers in Streamlit (`app/streamlit_app.py`) and 4 slicers specified in Power BI (`Region`, `Year-Month`, `Category`, `Sales Channel`).
- [x] **Correct Top 10 product ranking:** Verified identically across Pandas, Dashboard helper, and SQL (`test_06`).
- [x] **Correct monthly sales trend:** Verified across all 24 months against SQL (`test_07`).
- [x] **Total sales difference within 0.1%:** Verified `0.0000%` variance in `reports/reconciliation_report.csv` (`test_08`).
- [x] **All test cases documented:** Recorded in `tests/` (`22` passing tests) and this report.

