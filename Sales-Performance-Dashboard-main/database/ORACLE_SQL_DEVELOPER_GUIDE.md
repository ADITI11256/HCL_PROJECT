# Beginner Guide: Running the Star Schema Scripts in Oracle SQL Developer

Follow these steps in order after you have generated `data/processed/cleaned_retail_sales.csv` with Python (`python3 -m src.data_cleaning`).

---

## Step 1: Connect to Your Oracle Database
1. Open **Oracle SQL Developer**.
2. Click the green **`+`** icon under the **Connections** pane to create a new connection (or select your existing local/cloud Oracle connection).
3. Enter your **Username**, **Password**, **Hostname** (`localhost` for local XE/Free), **Port** (`1521`), and **Service Name** (e.g., `XEPDB1` or `FREEPDB1`), then click **Test** → **Connect**.

---

## Step 2: Create the Star Schema Tables (`01_create_tables.sql`)
1. Go to **File → Open** and select `database/01_create_tables.sql`.
2. Make sure your Oracle connection is selected in the top-right dropdown of the SQL Worksheet.
3. Press **`F5`** (**Run Script** — do *not* use `Ctrl+Enter` / `Cmd+Enter`, because `F5` executes the entire script including PL/SQL `/` blocks).
4. Verify in the **Script Output** panel that `STG_RETAIL_SALES`, `DATE_DIM`, `PRODUCT_DIM`, `REGION_DIM`, `CUSTOMER_DIM`, and `SALES_FACT` were created without errors.

---

## Step 3: Import the Cleaned CSV into `STG_RETAIL_SALES`
1. In the **Connections** tree on the left, expand **Your Connection → Tables**.
2. Right-click **`STG_RETAIL_SALES`** → **Import Data…**.
3. Click **Browse…** and select `data/processed/cleaned_retail_sales.csv`.
4. Set **Format:** `csv`, check **Header**, and set **Encoding:** `UTF-8`, then click **Next**.
5. Keep **Import Method:** `Insert`, click **Next** through **Choose Columns** (all 20 columns selected) and **Column Definition** (verify names match `STG_RETAIL_SALES`), then click **Finish**.
6. Wait for the import confirmation popup (`Import data into table STG_RETAIL_SALES from file ... completed`).

---

## Step 4: Populate the Star Schema (`02_load_data.sql`)
1. Open `database/02_load_data.sql` in SQL Developer.
2. Press **`F5`** (**Run Script**).
3. This inserts unique rows into `DATE_DIM`, `PRODUCT_DIM`, `REGION_DIM`, and `CUSTOMER_DIM`, then joins `STG_RETAIL_SALES` to all four dimensions to populate `SALES_FACT` and runs `COMMIT;`.

---

## Step 5: Create Analytical Views (`03_views.sql`)
1. Open `database/03_views.sql`.
2. Press **`F5`** (**Run Script**) to create:
   - `VW_EXECUTIVE_SALES_KPIS`
   - `VW_MONTHLY_SALES_SUMMARY`
   - `VW_REGIONAL_SALES_SUMMARY`
   - `VW_TOP_10_PRODUCTS`
   - `VW_COUNTRY_SALES_SUMMARY`

---

## Step 6: Run Business Analysis Queries (`04_analysis_queries.sql`)
1. Open `database/04_analysis_queries.sql`.
2. Place your cursor inside any query (`Q1`–`Q7`) and press **`Ctrl+Enter`** (Windows/Linux) or **`Cmd+Enter`** (Mac) to view its result grid, or press **`F5`** to run all 7 analytical queries together.

---

## Step 7: Validate Counts & Reconcile Totals Within 0.1% (`05_validation.sql`)
1. Open `database/05_validation.sql` and run Checks 1–4 (`F5` or statement-by-statement).
2. Confirm:
   - `STG_RETAIL_SALES` row count equals `SALES_FACT` row count (`row_count_diff = 0`).
   - All orphan FK counts equal `0`.
   - When prompted for `:python_row_count` and `:python_net_sales` in Check 4, enter the exact values printed by `python3 -m src.eda` (and saved in `reports/eda_kpi_summary.csv`). Confirm `python_vs_oracle_status` returns `PASS (Within 0.1%)`.

---

## Why Small Differences (< 0.1%) Could Occur (Troubleshooting Guide)
1. **Binary Floating-Point vs. Oracle Decimal Rounding:** Pandas `float64` uses IEEE-754 binary floating-point arithmetic, whereas Oracle `NUMBER(14,2)` uses exact base-10 decimal arithmetic. Line-level rounding (`ROUND(quantity * unit_price, 2)`) minimizes this, though aggregating 400k+ rows can occasionally differ by £0.01–£0.05 (`< 0.0001%`).
2. **CSV Import Locale / Encoding Issues:** If SQL Developer imports with a non-UTF-8 encoding or drops rows on long `Description` strings, Check 1 (`row_count_diff`) will catch it immediately. Always ensure `Encoding: UTF-8` and check the SQL Developer import log for rejected lines.
3. **Returns or Service-Fee Filter Mismatch:** Make sure both Python and Oracle use identical scope—`total_net_revenue` includes legitimate returns (`is_return = 'Y'`) and service fees (`is_service_fee`), while `VW_TOP_10_PRODUCTS` filters `WHERE p.is_service_fee = 'N'`.

