-- =============================================================================
-- File: 03_analytical_views.sql
-- Purpose: Standardized Oracle SQL Views for KPIs, Top 10 Products, Monthly Trends,
--          and Regional Performance. Consumed by Power BI and Reconciliation.
-- =============================================================================

-- 1. Executive KPI Summary View (6 Core KPIs)
CREATE OR REPLACE VIEW VW_KPI_SUMMARY AS
SELECT
    ROUND(SUM(f.net_sales_amount), 2) AS total_net_sales,
    ROUND(SUM(f.gross_amount), 2)     AS total_gross_sales,
    ROUND(SUM(f.gross_profit), 2)     AS total_gross_profit,
    ROUND(
        SUM(f.gross_profit) / NULLIF(SUM(f.net_sales_amount), 0) * 100,
        2
    ) AS gross_margin_pct,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END) AS total_completed_orders,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.net_sales_amount ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END), 0),
        2
    ) AS average_order_value,
    SUM(f.quantity) AS total_net_units_sold,
    ROUND(
        COUNT(DISTINCT CASE WHEN f.is_return = 'Y' THEN f.transaction_id END)
        / NULLIF(COUNT(DISTINCT f.transaction_id), 0) * 100,
        2
    ) AS return_rate_pct,
    COUNT(*) AS total_fact_rows
FROM FACT_SALES f;

-- 2. Top 10 Products by Total Net Sales
CREATE OR REPLACE VIEW VW_TOP_10_PRODUCTS AS
SELECT
    product_rank,
    product_id,
    product_name,
    category,
    sub_category,
    total_net_sales,
    total_gross_profit,
    gross_margin_pct,
    net_units_sold
FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY SUM(f.net_sales_amount) DESC) AS product_rank,
        p.product_id,
        p.product_name,
        p.category,
        p.sub_category,
        ROUND(SUM(f.net_sales_amount), 2) AS total_net_sales,
        ROUND(SUM(f.gross_profit), 2)     AS total_gross_profit,
        ROUND(
            SUM(f.gross_profit) / NULLIF(SUM(f.net_sales_amount), 0) * 100,
            2
        ) AS gross_margin_pct,
        SUM(f.quantity) AS net_units_sold
    FROM FACT_SALES f
    JOIN DIM_PRODUCT p ON f.product_key = p.product_key
    GROUP BY p.product_id, p.product_name, p.category, p.sub_category
)
WHERE product_rank <= 10
ORDER BY product_rank, total_net_sales DESC;

-- 3. Monthly Sales Trends with MoM Growth % and YTD Cumulative Sales
CREATE OR REPLACE VIEW VW_MONTHLY_TRENDS AS
WITH monthly_base AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        ROUND(SUM(f.net_sales_amount), 2) AS monthly_net_sales,
        ROUND(SUM(f.gross_profit), 2)     AS monthly_gross_profit,
        COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END) AS completed_orders,
        SUM(f.quantity) AS net_units_sold
    FROM FACT_SALES f
    JOIN DIM_DATE d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_num,
    month_num,
    year_month,
    monthly_net_sales,
    monthly_gross_profit,
    completed_orders,
    net_units_sold,
    LAG(monthly_net_sales) OVER (ORDER BY year_month) AS prev_month_net_sales,
    ROUND(
        (monthly_net_sales - LAG(monthly_net_sales) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_net_sales) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct,
    ROUND(
        SUM(monthly_net_sales) OVER (PARTITION BY year_num ORDER BY month_num),
        2
    ) AS ytd_net_sales
FROM monthly_base
ORDER BY year_month;

-- 4. Regional Performance & Channel Breakdown
CREATE OR REPLACE VIEW VW_REGIONAL_PERFORMANCE AS
SELECT
    r.region_code,
    r.region_name,
    f.sales_channel,
    ROUND(SUM(f.net_sales_amount), 2) AS total_net_sales,
    ROUND(SUM(f.gross_profit), 2)     AS total_gross_profit,
    ROUND(
        SUM(f.gross_profit) / NULLIF(SUM(f.net_sales_amount), 0) * 100,
        2
    ) AS gross_margin_pct,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END) AS completed_orders,
    SUM(f.quantity) AS net_units_sold,
    ROUND(
        SUM(f.net_sales_amount) / NULLIF(SUM(SUM(f.net_sales_amount)) OVER (), 0) * 100,
        2
    ) AS revenue_share_pct
FROM FACT_SALES f
JOIN DIM_REGION r ON f.region_key = r.region_key
GROUP BY r.region_code, r.region_name, f.sales_channel
ORDER BY total_net_sales DESC;

