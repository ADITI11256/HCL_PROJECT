# Five-Minute Project Demonstration Script (Live Academic Evaluation)

**Project:** Sales Performance Dashboard – Retail and E-Commerce Analytics  
**Total Duration:** 5:00 minutes  

---

## [0:00 – 0:45] 1. Introduction, Problem Statement & Architecture
- **Action:** Show `README.md` architecture diagram and [01_problem_statement.md](01_problem_statement.md).
- **Narration:**
  > "Good morning/afternoon. My name is [Your Name], and today I'm presenting my second-year B.Tech Data Analytics project: **Sales Performance Dashboard – Retail and E-Commerce Analytics**.
  > In omni-channel retail, raw CSV extracts from POS terminals and web stores frequently contain missing fields, duplicate lines, inconsistent date formats, and negative amounts that mix real customer returns with corrupted errors. When analysts, database teams, and BI dashboards calculate metrics differently, leadership loses a single source of truth.
  > To solve this, I engineered an end-to-end governed pipeline using **Python (Pandas, NumPy, Matplotlib)**, **Oracle SQL**, **Power BI (DAX)**, and **Streamlit + Plotly**, verified by an automated **3-Way Reconciliation Engine** enforcing `≤ 0.1%` variance across all three platforms."

---

## [0:45 – 1:45] 2. Python Data Cleaning, Validation & Negative Sales Audit
- **Action:** Show [src/data_validator.py](../src/data_validator.py), [notebooks/01_data_cleaning_and_eda.ipynb](../notebooks/01_data_cleaning_and_eda.ipynb), and [04_data_quality_report.md](04_data_quality_report.md) (plus [docs/images/05_data_quality_audit.png](images/05_data_quality_audit.png)).
- **Narration:**
  > "Let's inspect the Python cleaning layer. Starting from **12,240 raw records** in `raw_retail_transactions.csv`:
  > 1. **Duplicates:** We dropped **180** exact full-row duplicates and quarantined **60** conflicting `(transaction_id, line_number)` keys.
  > 2. **Null Values:** **170** rows missing critical keys like `transaction_id` or `unit_price` were quarantined, while **344** non-critical nulls (`region`, `customer_id`, `discount_pct`, `customer_segment`, `payment_method`) were deterministically imputed rather than silently dropped.
  > 3. **Invalid Dates:** Mixed formats (`DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`) were standardized to ISO `YYYY-MM-DD`, and **200** impossible or out-of-range dates like `2025-02-30` were quarantined.
  > 4. **Negative Sales Investigation:** Crucially, we separated **420 legitimate customer returns** (`is_return = 'Y'`)—which reduce Net Sales accurately—from **179 corrupted negative anomalies** and **194 cancelled orders**, leaving **11,257 validated rows** in `curated_sales_clean.csv` and preserving all **983 rejected rows** in `quarantine_records.csv`."

---

## [1:45 – 2:45] 3. Oracle SQL Star Schema & Analytical Views
- **Action:** Show [03_er_diagram_and_star_schema.md](03_er_diagram_and_star_schema.md), [database/01_create_tables.sql](../database/01_create_tables.sql), and [oracle_sql/03_analytical_views.sql](../oracle_sql/03_analytical_views.sql).
- **Narration:**
  > "Next, the curated dataset is modeled into a **Star Schema** in Oracle SQL: four dimension tables—`DATE_DIM`, `PRODUCT_DIM`, `CUSTOMER_DIM`, and `REGION_DIM`—joined via surrogate keys and foreign key constraints to `SALES_FACT` (and `FACT_SALES` in the automated pipeline), with B-Tree indexes on every foreign key.
  > Using pure Oracle SQL views (`VW_KPI_SUMMARY`, `VW_TOP_10_PRODUCTS`, `VW_MONTHLY_SALES_SUMMARY`, and `VW_REGIONAL_SALES_SUMMARY`), we use `DENSE_RANK()`, `LAG()`, `SUM() OVER`, and `RATIO_TO_REPORT()` to compute KPIs, Month-over-Month growth, and regional revenue shares directly inside the warehouse."

---

## [2:45 – 4:05] 4. Live Interactive Streamlit & Plotly Dashboard Demo
- **Action:** Run `streamlit run app/streamlit_app.py` in terminal, open `http://localhost:8501`, and click through the **6 pages** (`Dashboard Overview`, `Sales Trends`, `Product Performance`, `Regional Performance`, `Data Quality Report`, `Business Insights`). Filter by Region (`East`), adjust the Date/Category filters, and click **Reset All Filters**.
- **Narration:**
  > "Now let's view the live interactive dashboard built with **Streamlit and Plotly**. Across the full 24-month dataset, our 5+ KPI cards dynamically display:
  > - **Total Net Revenue:** **$7,684,421.85** (`39.26%` Gross Margin)
  > - **Completed Orders:** **10,837**
  > - **Average Order Value (AOV):** **$738.19**
  > - **Net Units Sold:** **29,429**
  > - **Return Rate:** **3.73%**
  > In the sidebar, I can slice by **Date Range**, **Region**, and **Category**. Watch how selecting `East` updates every KPI card, the monthly trend, Top 10 products—led overall by *ProBook Ultrabook 14"* at **$2.40M**—and regional charts in real time. Each page also includes a one-click **CSV export**, and the **Business Insights** page calculates live insights directly from the active filtered data."

---

## [4:05 – 5:00] 5. Power BI DAX, Automated Testing & 3-Way Reconciliation
- **Action:** Show [powerbi/dax_measures.dax](../powerbi/dax_measures.dax), [reports/reconciliation_report.csv](../reports/reconciliation_report.csv), and run `python3 -m unittest discover -s tests -v` in the terminal.
- **Narration:**
  > "Finally, let's verify governance and testing. Our Power BI semantic model uses the exact same Star Schema and standardized DAX measures (`dax_measures.dax`). Running our automated test suite executes **22 tests** covering nulls, duplicates, negative sales, invalid dates, Region slicing, Top 10 products, 24-month SQL matching, live Streamlit `AppTest` across all 6 pages, and **3-Way Reconciliation**.
  > As shown in `reports/reconciliation_report.csv`, Total Net Sales (`$7,684,421.85`), Gross Sales (`$8,125,503.00`), Gross Profit (`$3,016,713.85`), Completed Orders (`10,837`), and Net Units (`29,429`) all match with **0.0000% variance**—passing well inside the `0.1%` threshold. Thank you, I'm happy to take any questions."
