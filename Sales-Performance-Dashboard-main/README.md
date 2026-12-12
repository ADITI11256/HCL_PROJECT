# Sales Performance Dashboard – Retail and E-Commerce Analytics

[![Data Analytics CI](.github/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)

---

## 1. Project Introduction
**Sales Performance Dashboard – Retail and E-Commerce Analytics** is a second-year B.Tech Data Analytics project implementing an end-to-end, governed Business Intelligence pipeline. It transforms raw, defect-prone transactional sales extracts into a validated **Oracle SQL Star Schema**, interactive **Streamlit + Plotly** and **Power BI** dashboards, and an automated **3-Way Financial Reconciliation** report enforcing `≤ 0.1%` variance across all data layers.

---

## 2. Problem Statement
Omni-channel retail businesses generate daily order lines across physical **Retail Stores** and **E-Commerce** platforms, but raw transactional exports routinely suffer from missing customer/region values, duplicate records, mixed and invalid date formats, and negative amounts that conflate legitimate customer returns with corrupted system errors. When spreadsheets, databases, and BI tools apply inconsistent cleanup or KPI formulas, executive reports drift and trust in analytics breaks down.

Full details: [docs/01_problem_statement.md](docs/01_problem_statement.md)

---

## 3. Project Objectives
1. Analyse retail & e-commerce sales transactions across channels, categories, and customer segments.
2. Identify the **Top 10 Products** driving net revenue.
3. Analyse **Monthly Sales Trends** and Month-over-Month (MoM) growth across continuous calendar periods.
4. Compare sales performance across geographic **Regions** and channels.
5. Standardize and compute **6 Business KPIs** identically across Python, Oracle SQL, Power BI, and Streamlit.
6. Perform auditable **Data Cleaning & Validation** (nulls, duplicates, negative sales investigation, date standardization).
7. Reconcile financial totals across **Cleaned CSV**, **Oracle SQL**, and **Power BI** within **≤ 0.1%** variance.

---

## 4. Key Features
- **Auditable Quarantine Engine:** Never silently drops data; preserves all rejected rows with explicit reason codes (`quarantine_records.csv`).
- **Negative Sales Investigation:** Separates legitimate customer returns (`is_return = 'Y'`) from corrupted negative unit prices or sign mismatches.
- **Oracle SQL Star Schema:** Normalized `DATE_DIM`/`DIM_DATE`, `PRODUCT_DIM`/`DIM_PRODUCT`, `REGION_DIM`/`DIM_REGION`, `CUSTOMER_DIM`/`DIM_CUSTOMER`, and `SALES_FACT`/`FACT_SALES` with analytical window-function views.
- **6-Page Interactive Streamlit + Plotly SaaS UI:** Includes `Dashboard Overview`, `Sales Trends`, `Product Performance`, `Regional Performance`, `Data Quality Report`, and `Business Insights` with live Date, Region, and Category filters plus CSV exports.
- **3-Way Reconciliation Gate:** Automated variance verification across CSV, SQL Warehouse, and Power BI (`reports/reconciliation_report.csv`).

---

## 5. Technologies Used
- **Python 3.14:** `pandas`, `numpy`, `matplotlib`, `plotly`, `streamlit`, `oracledb`, `PyYAML`, `unittest` / `pytest`, Jupyter Notebook
- **Database:** Oracle Database SQL / PL-SQL (`oracle_sql/` & `database/`), with automated local SQLite simulation fallback (`ORACLE_SIMULATED_SQLITE`) for offline macOS/CI testing
- **Business Intelligence:** Power BI (Star Schema model, Power Query M, DAX measures, JSON theme)

---

## 6. Dataset Source & Attribution
- **External Public Kaggle Benchmark:** *E-Commerce Data* (`carrie1/ecommerce-data`) — https://www.kaggle.com/datasets/carrie1/ecommerce-data
  - **Original Source:** Daqing Chen (2015), *Online Retail* [Dataset], UCI Machine Learning Repository (`https://doi.org/10.24432/C5BW33`), licensed under **CC BY 4.0**.
  - **Setup:** Download `data.csv` from Kaggle and place at `data/raw/data.csv` (see [data/raw/DATASET_INSTRUCTIONS.md](data/raw/DATASET_INSTRUCTIONS.md)).
- **Included Reproducible Omni-Channel Dataset:** `data/raw/raw_retail_transactions.csv` (`12,240` rows generated deterministically by `src/generate_sample_data.py`), yielding `11,257` cleaned rows and `983` quarantined/excluded rows.

---

## 7. Installation Instructions
```bash
# 1. Clone the repository
git clone <your-repo-url>
cd sales-performance-dashboard

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 8. Execution Instructions

### A. Run the Complete End-to-End Analytics & Reconciliation Pipeline
```bash
python3 -m src.pipeline_runner --all
```

### B. Run the Kaggle Cleaning & EDA Modules (after placing `data/raw/data.csv`)
```bash
python3 -m src.data_cleaning
python3 -m src.eda
```

### C. Launch the Interactive 6-Page Streamlit Dashboard
```bash
streamlit run app/streamlit_app.py
```
Open `http://localhost:8501` in your browser.

### D. Run the Automated Test Suite
```bash
python3 -m unittest discover -s tests -v
# Or with pytest:
pytest -v
```

---

## 9. Oracle Database & Power BI Setup

### Oracle SQL Setup
- **SQL Developer Track (`database/`):** Follow [database/ORACLE_SQL_DEVELOPER_GUIDE.md](database/ORACLE_SQL_DEVELOPER_GUIDE.md) to run `01_create_tables.sql` through `05_validation.sql` in Oracle SQL Developer.
- **Automated Python Loader Track (`oracle_sql/`):** Copy `config/db_config.example.env` to `config/db_config.env` (never commit `db_config.env`), enter your Oracle DSN/credentials, and run `python3 -m src.pipeline_runner --all` or `python3 -m src.oracle_loader`.

### Power BI Setup
- Follow [powerbi/POWER_BI_BUILD_GUIDE.md](powerbi/POWER_BI_BUILD_GUIDE.md) on Windows Power BI Desktop using [powerbi/power_query_m_scripts.md](powerbi/power_query_m_scripts.md), [powerbi/dax_measures.dax](powerbi/dax_measures.dax), and [powerbi/dashboard_theme.json](powerbi/dashboard_theme.json).

---

## 10. Generated EDA Visuals & Dashboard Previews
*(Below are actual Matplotlib charts generated from `curated_sales_clean.csv` via `src/eda_visualizer.py`. Live interactive Streamlit / Power BI browser screenshots can be captured locally after launching `streamlit run app/streamlit_app.py` or opening Power BI Desktop.)*

| Monthly Sales & Profit Trend | Top 10 Products by Net Sales |
| :---: | :---: |
| ![Monthly Sales Trend](docs/images/01_monthly_sales_trend.png) | ![Top 10 Products](docs/images/02_top_10_products.png) |

| Regional Sales by Channel | Data Quality Audit Breakdown |
| :---: | :---: |
| ![Regional Sales](docs/images/03_regional_sales_comparison.png) | ![DQ Audit](docs/images/05_data_quality_audit.png) |

---

## 11. Verified Test & Reconciliation Results
- **Automated Test Suite (`python3 -m unittest discover -s tests -v`):** **22 / 22 tests passed** (`3.756s`, covering `TEST 1`–`TEST 8`, Kaggle cleaning rules, Oracle SQL compatibility checks, and live `streamlit.testing.v1.AppTest` across all 6 pages and filters). Full details: [reports/test_results.md](reports/test_results.md).
- **3-Way Reconciliation (`reports/reconciliation_report.csv`):**
  - **Total Net Sales:** `$7,684,421.85` (`0.0000%` variance — **PASS**)
  - **Total Gross Sales:** `$8,125,503.00` (`0.0000%` variance — **PASS**)
  - **Total Gross Profit:** `$3,016,713.85` (`0.0000%` variance — **PASS**)
  - **Completed Orders:** `10,837` (`0.0000%` variance — **PASS**)
  - **Net Units Sold:** `29,429` (`0.0000%` variance — **PASS**)

---

## 12. Limitations
1. **Power BI `.pbix` Binary Authoring:** Power BI Desktop is Windows-only; a compiled `.pbix` binary cannot be generated natively on macOS. Full `.pbip` metadata, Power Query M scripts, DAX measures, theme JSON, and assembly instructions are included.
2. **Offline Oracle SQL Verification:** Local automated SQL tests ran against an `ORACLE_SIMULATED_SQLITE` Star Schema mirror because no live Oracle Database server was connected locally; `database/*.sql` and `oracle_sql/*.sql` were statically verified for pure Oracle syntax.
3. **External Kaggle CSV Download:** Kaggle's `data.csv` requires manual authenticated download by the user before running `src/data_cleaning.py` on the external dataset.

---

## 13. Future Improvements
- Connect directly to **Oracle Cloud Autonomous Database (Always Free)** for cloud-hosted BI refreshes.
- Add **RFM Customer Segmentation** and **SARIMA / Prophet** monthly demand forecasting.
- Publish the Streamlit app to Streamlit Community Cloud / Docker with automated CI deployment.
- Export and commit the compiled `.pbix` report once assembled on Windows Power BI Desktop.

---

## 14. Repository Structure & Deliverables Index

```text
├── .github/workflows/ci.yml                 # Automated CI workflow
├── .streamlit/config.toml                   # SaaS theme configuration
├── app/streamlit_app.py                     # 6-page Streamlit + Plotly dashboard
├── config/                                  # YAML settings & Oracle env template
├── data/
│   ├── raw/                                 # Raw CSV + DATASET_INSTRUCTIONS.md
│   ├── processed/                           # Cleaned CSVs & Star Schema exports
│   ├── quarantine/                          # Audited rejected rows
│   └── reconciliation/                      # Power BI export & recon markdown
├── database/                                # Oracle SQL Developer track (01–05 + guide)
├── docs/                                    # Problem statement, KPIs, ER, DQ, Insights, Slides, Viva, Script
├── notebooks/                               # Jupyter notebooks (cleaning & EDA)
├── oracle_sql/                              # Automated pipeline Oracle DDL, CTL, views
├── powerbi/                                 # PBIP, DAX measures, M scripts, theme, guide
├── reports/                                 # test_results.md, reconciliation_report.csv, DQ CSV
├── src/                                     # Modular Python ETL, EDA, SQL loader, reconciler
└── tests/                                   # 22 automated unit & integration tests
```

| Deliverable | File Link | Status |
| :--- | :--- | :---: |
| Problem Statement & Objectives | [docs/01_problem_statement.md](docs/01_problem_statement.md) | Complete |
| KPI Definitions | [docs/02_kpi_definitions.md](docs/02_kpi_definitions.md) | Complete |
| ER / Star Schema Diagram | [docs/03_er_diagram_and_star_schema.md](docs/03_er_diagram_and_star_schema.md) | Complete |
| Python Source Code | [src/](src/) | Complete |
| Jupyter Notebooks | [01_data_cleaning_and_eda.ipynb](notebooks/01_data_cleaning_and_eda.ipynb), [sales_analysis.ipynb](notebooks/sales_analysis.ipynb) | Complete |
| Raw & Cleaned Dataset Instructions | [data/raw/DATASET_INSTRUCTIONS.md](data/raw/DATASET_INSTRUCTIONS.md) | Complete |
| Oracle SQL Scripts | [database/](database/) & [oracle_sql/](oracle_sql/) | Complete (static + SQLite-mirrored; pending live Oracle run) |
| Power BI `.pbix` File | [powerbi/](powerbi/) (`.pbip`, DAX, M, theme, guide) | Incomplete (`.pbix` binary requires Windows Power BI Desktop) |
| Streamlit Application | [app/streamlit_app.py](app/streamlit_app.py) | Complete |
| Data Quality Report | [docs/04_data_quality_report.md](docs/04_data_quality_report.md) | Complete (`reports/data_quality_report.csv` awaits Kaggle `data.csv`) |
| Testing Report | [reports/test_results.md](reports/test_results.md) | Complete |
| Reconciliation Report | [reports/reconciliation_report.csv](reports/reconciliation_report.csv) | Complete |
| Business Insights Summary | [docs/05_business_insights.md](docs/05_business_insights.md) | Complete |
| Presentation Content | [docs/07_presentation_slides.md](docs/07_presentation_slides.md) | Complete |
| Viva Questions & Answers | [docs/08_viva_questions_and_answers.md](docs/08_viva_questions_and_answers.md) | Complete |
| 5-Minute Demo Script | [docs/06_demo_video_script.md](docs/06_demo_video_script.md) | Complete |
