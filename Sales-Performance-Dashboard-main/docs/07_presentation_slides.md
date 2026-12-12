# Project Presentation Content (Academic Slide Deck Outline)

Use the 12-slide structure below for your B.Tech project presentation (`.pptx` / Google Slides).

---

## Slide 1: Title Slide
- **Title:** Sales Performance Dashboard – Retail and E-Commerce Analytics
- **Subtitle:** End-to-End Data Cleaning, Oracle Star Schema Modeling, BI Analytics & 3-Way Reconciliation
- **Course:** 2nd Year B.Tech — Data Analytics Project
- **Tech Stack:** Python (Pandas, NumPy, Matplotlib, Plotly, Streamlit) | Oracle SQL | Power BI (DAX)

## Slide 2: Problem Statement
- Omni-channel retailers export raw CSVs across physical stores & e-commerce that suffer from:
  - Missing customer/region/pricing fields
  - Duplicate transaction lines from POS/API retries
  - Mixed & invalid date formats (`DD/MM/YYYY`, `MM-DD-YYYY`, `2025-02-30`)
  - Uncategorized negative amounts mixing legitimate customer returns with system errors
  - Metric drift between raw spreadsheets, SQL warehouses, and BI dashboards

## Slide 3: Project Objectives
1. Clean & validate raw transactions with auditable quarantine logs (never silently drop records).
2. Design a normalized Oracle SQL Star Schema with analytical views & window functions.
3. Standardize 6 business KPIs across Python, Oracle SQL, Power BI, and Streamlit.
4. Build an interactive 6-page SaaS-style Streamlit dashboard + Power BI semantic model.
5. Enforce automated **3-Way Reconciliation (≤ 0.1% variance)** across CSV, Oracle SQL, and Power BI.

## Slide 4: End-to-End System Architecture
- **Layer 1 (Ingestion):** Raw CSV (`data/raw/`)
- **Layer 2 (Python DQ & ETL):** Validator + Cleaner → `curated_sales_clean.csv` + `quarantine_records.csv` + Star Schema CSVs
- **Layer 3 (Warehouse):** Oracle SQL Star Schema (`FACT_SALES` + 4 `DIM_*` tables + analytical views)
- **Layer 4 (BI & Presentation):** Power BI (DAX + 4 Slicers + 6 KPIs) & 6-Page Streamlit + Plotly App
- **Layer 5 (Governance):** Automated 3-Way Reconciliation (`reports/reconciliation_report.csv`) & `unittest` Suite

## Slide 5: Data Cleaning & Negative Sales Investigation
- **Raw Input:** `12,240` rows → **Clean:** `11,257` rows → **Quarantined/Excluded:** `983` rows
- **Key Decisions:**
  - `180` exact duplicates + `60` conflicting key duplicates removed & archived
  - `170` critical-null rows quarantined; `344` safe nulls deterministically imputed (`CUST-UNKNOWN`, `Unknown`, `0.0%`)
  - `200` invalid dates quarantined; remaining mixed formats standardized to ISO `YYYY-MM-DD`
  - **Negative Sales Split:** `420` legitimate returns (`is_return = 'Y'`) retained for Net Sales; `179` corrupted negative anomalies + `194` cancelled orders quarantined
- *(Embed chart: `docs/images/05_data_quality_audit.png`)*

## Slide 6: Star Schema & Database Design (Oracle SQL)
- **Fact Table:** `FACT_SALES` (`SALES_FACT` in `database/`) storing quantities, unit prices, discounts, net sales, cost, profit, and `is_return` flag.
- **Dimension Tables:** `DATE_DIM` (`DIM_DATE`), `PRODUCT_DIM` (`DIM_PRODUCT`), `REGION_DIM` (`DIM_REGION`), `CUSTOMER_DIM` (`DIM_CUSTOMER`).
- **Governance:** PK/FK constraints, B-Tree indexes on FKs, and `DQ_AUDIT_LOG`.
- *(Include Mermaid ER diagram from `docs/03_er_diagram_and_star_schema.md`)*

## Slide 7: Standardized Business KPIs
| KPI | Formula | Observed Value |
| :--- | :--- | ---: |
| **Total Net Sales** | `SUM((qty * unit_price) - discount)` | `$7,684,421.85` |
| **Gross Profit & Margin %** | `SUM(net_sales - cost) / Net Sales` | `$3,016,713.85` (`39.26%`) |
| **Completed Orders** | `COUNT(DISTINCT tx WHERE is_return='N')` | `10,837` |
| **Average Order Value (AOV)** | `Completed Net Sales / Completed Orders` | `$738.19` |
| **Net Units Sold** | `SUM(quantity)` | `29,429` |
| **Return Rate %** | `Returned Orders / Total Orders * 100` | `3.73%` |

## Slide 8: Exploratory & Business Insights
- **Top Product:** `ProBook Ultrabook 14"` (`SKU-101`) led with `$2,397,093.60` (`2,818` net units).
- **Leading Region:** `East` generated `$1,784,723.60` (`23.2%` share), with `E-Commerce` contributing `$4,310,285.15` vs. `Retail Store` `$3,374,136.70`.
- **Seasonality:** Revenue peaked in `2025-12` (`$453,395.30`) vs. trough in `2024-02` (`$237,620.95`).
- *(Embed charts: `docs/images/01_monthly_sales_trend.png` & `docs/images/02_top_10_products.png`)*

## Slide 9: Interactive Dashboard (Streamlit & Power BI)
- **6 Streamlit Pages:** Dashboard Overview, Sales Trends, Product Performance, Regional Performance, Data Quality Report, Business Insights.
- **Interactive Slicers:** Date Range, Region, Category (plus Sales Channel in Power BI).
- **Power BI Model:** Complete Star Schema M scripts, 11 DAX measures (`dax_measures.dax`), corporate theme JSON, and build guide.

## Slide 10: 3-Way Cross-Platform Reconciliation (≤ 0.1%)
- Verified across **Cleaned CSV**, **SQL Warehouse** (`ORACLE_SIMULATED_SQLITE`), and **Power BI Export**:
  - **Max Variance Observed:** `0.0000%` across all 5 control metrics (`PASS`).

## Slide 11: Testing & Validation Summary
- **22 / 22 Automated Tests Passed** (`3.756s`):
  - `TEST 1` Nulls, `TEST 2` Duplicates, `TEST 3` Negative Sales, `TEST 4` Invalid Dates
  - `TEST 5` Region Slicer (`AppTest`), `TEST 6` Top 10 Products vs. SQL, `TEST 7` 24-Month Trends vs. SQL, `TEST 8` Reconciliation `≤ 0.1%`

## Slide 12: Limitations & Future Scope
- **Limitations:** `.pbix` binary compilation requires Windows Power BI Desktop; local Oracle SQL verified via SQLite mirror where live Oracle server is unavailable; Kaggle CSV requires manual authenticated download.
- **Future Scope:** Live Oracle Cloud Autonomous DB connection, RFM customer churn clustering, Prophet/ARIMA sales forecasting, and automated GitHub Actions scheduled ETL refresh.

