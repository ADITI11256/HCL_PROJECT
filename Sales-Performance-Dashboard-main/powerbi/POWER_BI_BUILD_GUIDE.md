# Power BI Desktop Build & Reconciliation Guide

Follow these steps on Windows Power BI Desktop to build and refresh the `.pbix` report from the curated Oracle SQL warehouse or Star Schema CSVs.

## 1. Load the Star Schema Data Model
1. Open **Power BI Desktop**.
2. Click **Get Data** → **Oracle Database** (using `oracle_sql/` tables `DIM_DATE`, `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_REGION`, `FACT_SALES`) **OR** **Text/CSV** from `data/processed/*.csv` using the M scripts in `power_query_m_scripts.md`.
3. Open **Model View** and verify the 4 single-direction `1:*` relationships:
   - `DIM_DATE[date_key]` → `FACT_SALES[date_key]`
   - `DIM_PRODUCT[product_key]` → `FACT_SALES[product_key]`
   - `DIM_CUSTOMER[customer_key]` → `FACT_SALES[customer_key]`
   - `DIM_REGION[region_key]` → `FACT_SALES[region_key]`
4. In **Table View**, select `DIM_DATE` → **Mark as Date Table** (`full_date`) and set `DIM_DATE[year_month]` **Sort by Column** → `date_key` (or `year_num` * 100 + `month_num`).

## 2. Apply Theme & Create DAX Measures
1. Go to **View → Themes → Browse for themes** and select `powerbi/dashboard_theme.json`.
2. Create a dedicated `_Measures` table (Enter Data → blank table) and add all measures from `powerbi/dax_measures.dax`.
3. Format currency measures (`Total Net Sales`, `Total Gross Profit`, `Average Order Value`) as `$#,##0.00`, percentages (`Gross Margin %`, `Return Rate %`, `MoM Sales Growth %`) as `0.00%`, and counts as `#,##0`.

## 3. Report Canvas Layout (16:9)
- **Header Banner**: Title *"Sales Performance Dashboard – Retail & E-Commerce Analytics"*
- **Top KPI Strip (6 Cards, ≥ 5 required)**:
  1. `Total Net Sales`
  2. `Gross Margin %`
  3. `Total Completed Orders`
  4. `Average Order Value`
  5. `Total Net Units Sold`
  6. `Return Rate %`
- **Left Filter Panel (4 Slicers, ≥ 3 required)**:
  1. **Region** (`DIM_REGION[region_name]`)
  2. **Year-Month** (`DIM_DATE[year_month]`)
  3. **Category** (`DIM_PRODUCT[category]`)
  4. **Sales Channel** (`FACT_SALES[sales_channel]`)
- **Main Visual Grid**:
  1. **Monthly Sales & Profit Trend** (Line and Clustered Column Chart: X-axis `DIM_DATE[year_month]`, Column `Total Net Sales`, Line `Total Gross Profit`).
  2. **Top 10 Products by Net Sales** (Clustered Bar Chart: Y-axis `DIM_PRODUCT[product_name]`, X-axis `Total Net Sales`, Visual Filter `product_name` Top N = `10` by `Total Net Sales`).
  3. **Regional Performance by Channel** (Clustered Column Chart: X-axis `DIM_REGION[region_name]`, Y-axis `Total Net Sales`, Legend `FACT_SALES[sales_channel]`).
  4. **Category Revenue & Margin Matrix** (Table/Matrix: `DIM_PRODUCT[category]`, `Total Net Sales`, `Total Gross Profit`, `Gross Margin %`, `Return Rate %`).

## 4. Exporting Summary for 3-Way Reconciliation
To verify Power BI totals against Cleaned CSV and Oracle SQL (`<= 0.1%`):
1. Create a small **Control Summary Table** visual on a hidden/QA page with columns: `region_name`, `Total Net Sales`, `Total Gross Sales`, `Total Gross Profit`, `Total Completed Orders`, `Total Net Units Sold`.
2. Click **`...` → Export data** and overwrite `data/reconciliation/powerbi_export_summary.csv`.
3. Run `python -m src.reconciler` to verify **≤ 0.1%** reconciliation pass status.

