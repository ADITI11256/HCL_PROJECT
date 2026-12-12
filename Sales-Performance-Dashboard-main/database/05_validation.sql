-- =============================================================================
-- File: database/05_validation.sql
-- Purpose: Reconcile Oracle Star Schema tables against cleaned_retail_sales.csv
--          and Python EDA outputs (must match within <= 0.1% variance).
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Check 1: Staging vs. Fact & Dimension Row Count Parity
-- Verifies zero records were dropped or duplicated during Star Schema loading.
-- -----------------------------------------------------------------------------
SELECT 'STG_RETAIL_SALES' AS table_name, COUNT(*) AS row_count FROM STG_RETAIL_SALES
UNION ALL
SELECT 'SALES_FACT'       AS table_name, COUNT(*) AS row_count FROM SALES_FACT
UNION ALL
SELECT 'DATE_DIM'         AS table_name, COUNT(*) AS row_count FROM DATE_DIM
UNION ALL
SELECT 'PRODUCT_DIM'      AS table_name, COUNT(*) AS row_count FROM PRODUCT_DIM
UNION ALL
SELECT 'REGION_DIM'       AS table_name, COUNT(*) AS row_count FROM REGION_DIM
UNION ALL
SELECT 'CUSTOMER_DIM'     AS table_name, COUNT(*) AS row_count FROM CUSTOMER_DIM;

-- -----------------------------------------------------------------------------
-- Check 2: Staging vs. SALES_FACT Variance Check (Automated 0.1% Gate)
-- Ensures Star Schema joins preserved 100% of staging financial totals.
-- -----------------------------------------------------------------------------
WITH stg_totals AS (
    SELECT
        COUNT(*) AS stg_rows,
        ROUND(SUM(line_total), 2) AS stg_net_sales,
        SUM(quantity) AS stg_net_units
    FROM STG_RETAIL_SALES
),
fact_totals AS (
    SELECT
        COUNT(*) AS fact_rows,
        ROUND(SUM(line_total), 2) AS fact_net_sales,
        SUM(quantity) AS fact_net_units
    FROM SALES_FACT
)
SELECT
    s.stg_rows,
    f.fact_rows,
    (f.fact_rows - s.stg_rows) AS row_count_diff,
    s.stg_net_sales,
    f.fact_net_sales,
    ROUND(ABS(f.fact_net_sales - s.stg_net_sales), 4) AS abs_sales_diff,
    ROUND(
        ABS(f.fact_net_sales - s.stg_net_sales) / NULLIF(ABS(s.stg_net_sales), 0) * 100,
        6
    ) AS variance_pct,
    CASE
        WHEN f.fact_rows = s.stg_rows
         AND (ABS(f.fact_net_sales - s.stg_net_sales) / NULLIF(ABS(s.stg_net_sales), 0) * 100) <= 0.10
        THEN 'PASS (<= 0.1%)'
        ELSE 'FAIL (> 0.1%)'
    END AS reconciliation_status
FROM stg_totals s
CROSS JOIN fact_totals f;

-- -----------------------------------------------------------------------------
-- Check 3: Referential Integrity Check (Orphan Foreign Keys Must Equal 0)
-- -----------------------------------------------------------------------------
SELECT
    SUM(CASE WHEN d.date_key IS NULL THEN 1 ELSE 0 END)     AS orphan_date_keys,
    SUM(CASE WHEN p.product_key IS NULL THEN 1 ELSE 0 END)  AS orphan_product_keys,
    SUM(CASE WHEN r.region_key IS NULL THEN 1 ELSE 0 END)   AS orphan_region_keys,
    SUM(CASE WHEN c.customer_key IS NULL THEN 1 ELSE 0 END) AS orphan_customer_keys
FROM SALES_FACT f
LEFT JOIN DATE_DIM d     ON f.date_key     = d.date_key
LEFT JOIN PRODUCT_DIM p  ON f.product_key  = p.product_key
LEFT JOIN REGION_DIM r   ON f.region_key   = r.region_key
LEFT JOIN CUSTOMER_DIM c ON f.customer_key = c.customer_key;

-- -----------------------------------------------------------------------------
-- Check 4: Python vs. Oracle Control Totals Comparison
-- Compare these Oracle output values directly against reports/eda_kpi_summary.csv
-- (or replace the placeholders below in SQL Developer with Python's printed
-- total_net_sales and cleaned row count to run an automated 0.1% check).
-- -----------------------------------------------------------------------------
SELECT
    total_fact_rows        AS oracle_row_count,
    total_net_revenue      AS oracle_total_net_revenue,
    gross_completed_sales  AS oracle_gross_completed_sales,
    total_returns_value    AS oracle_returns_value,
    completed_orders       AS oracle_completed_orders,
    average_order_value    AS oracle_average_order_value,
    net_units_sold         AS oracle_net_units_sold,
    return_rate_pct        AS oracle_return_rate_pct
FROM VW_EXECUTIVE_SALES_KPIS;

-- Interactive SQL Developer Reconciliation Check:
-- Replace :python_net_sales and :python_row_count (or bind variables when prompted)
-- with the exact values printed by `python3 -m src.eda`.
SELECT
    :python_row_count AS python_csv_rows,
    k.total_fact_rows AS oracle_fact_rows,
    (k.total_fact_rows - :python_row_count) AS row_diff,
    ROUND(:python_net_sales, 2) AS python_net_sales,
    k.total_net_revenue AS oracle_net_sales,
    ROUND(ABS(k.total_net_revenue - :python_net_sales), 4) AS abs_sales_diff,
    ROUND(
        ABS(k.total_net_revenue - :python_net_sales) / NULLIF(ABS(:python_net_sales), 0) * 100,
        6
    ) AS variance_pct,
    CASE
        WHEN (ABS(k.total_net_revenue - :python_net_sales) / NULLIF(ABS(:python_net_sales), 0) * 100) <= 0.10
        THEN 'PASS (Within 0.1%)'
        ELSE 'FAIL (Exceeds 0.1%)'
    END AS python_vs_oracle_status
FROM VW_EXECUTIVE_SALES_KPIS k;

