-- =============================================================================
-- File: database/03_views.sql
-- Purpose: Reusable Oracle Database Views for Retail Sales Analytics
-- Compatibility: Oracle Database 19c / 21c / 23ai
-- =============================================================================

-- -----------------------------------------------------------------------------
-- View 1: VW_EXECUTIVE_SALES_KPIS
-- Calculates Total Net Revenue, Gross Completed Sales, Returns, Orders, AOV
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_EXECUTIVE_SALES_KPIS AS
SELECT
    ROUND(SUM(f.line_total), 2) AS total_net_revenue,
    ROUND(SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END), 2) AS gross_completed_sales,
    ROUND(SUM(CASE WHEN f.is_return = 'Y' THEN f.line_total ELSE 0 END), 2) AS total_returns_value,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
    COUNT(DISTINCT CASE WHEN f.is_return = 'Y' THEN f.invoice_no END) AS return_orders,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END), 0),
        2
    ) AS average_order_value,
    SUM(f.quantity) AS net_units_sold,
    ROUND(
        COUNT(DISTINCT CASE WHEN f.is_return = 'Y' THEN f.invoice_no END) * 100
        / NULLIF(COUNT(DISTINCT f.invoice_no), 0),
        2
    ) AS return_rate_pct,
    COUNT(*) AS total_fact_rows
FROM SALES_FACT f;

-- -----------------------------------------------------------------------------
-- View 2: VW_MONTHLY_SALES_SUMMARY
-- Monthly Revenue, Orders, AOV, MoM Growth % (LAG), and Running YTD Total
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_MONTHLY_SALES_SUMMARY AS
WITH monthly_agg AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        ROUND(SUM(f.line_total), 2) AS monthly_net_revenue,
        ROUND(SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END), 2) AS monthly_gross_sales,
        COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
        SUM(f.quantity) AS net_units_sold
    FROM SALES_FACT f
    JOIN DATE_DIM d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_num,
    month_num,
    year_month,
    monthly_net_revenue,
    monthly_gross_sales,
    completed_orders,
    ROUND(monthly_gross_sales / NULLIF(completed_orders, 0), 2) AS monthly_aov,
    net_units_sold,
    LAG(monthly_net_revenue) OVER (ORDER BY year_month) AS prev_month_revenue,
    ROUND(
        (monthly_net_revenue - LAG(monthly_net_revenue) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_net_revenue) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct,
    ROUND(
        SUM(monthly_net_revenue) OVER (PARTITION BY year_num ORDER BY month_num),
        2
    ) AS ytd_cumulative_revenue
FROM monthly_agg
ORDER BY year_month;

-- -----------------------------------------------------------------------------
-- View 3: VW_REGIONAL_SALES_SUMMARY
-- Regional Revenue, Orders, AOV, Units Sold, and Revenue Share %
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_REGIONAL_SALES_SUMMARY AS
SELECT
    r.region_name,
    COUNT(DISTINCT r.country) AS country_count,
    ROUND(SUM(f.line_total), 2) AS net_revenue,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END), 0),
        2
    ) AS average_order_value,
    SUM(f.quantity) AS net_units_sold,
    ROUND(RATIO_TO_REPORT(SUM(f.line_total)) OVER () * 100, 2) AS revenue_share_pct
FROM SALES_FACT f
JOIN REGION_DIM r ON f.region_key = r.region_key
GROUP BY r.region_name
ORDER BY net_revenue DESC;

-- -----------------------------------------------------------------------------
-- View 4: VW_TOP_10_PRODUCTS
-- Top 10 Merchandise Products by Net Revenue (Excludes service fee codes)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_TOP_10_PRODUCTS AS
SELECT
    product_rank,
    stock_code,
    description,
    net_revenue,
    net_units_sold,
    completed_orders,
    avg_selling_price
FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY SUM(f.line_total) DESC) AS product_rank,
        p.stock_code,
        p.description,
        ROUND(SUM(f.line_total), 2) AS net_revenue,
        SUM(f.quantity) AS net_units_sold,
        COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
        ROUND(AVG(f.unit_price), 2) AS avg_selling_price
    FROM SALES_FACT f
    JOIN PRODUCT_DIM p ON f.product_key = p.product_key
    WHERE p.is_service_fee = 'N'
    GROUP BY p.stock_code, p.description
)
WHERE product_rank <= 10
ORDER BY product_rank, net_revenue DESC;

-- -----------------------------------------------------------------------------
-- View 5: VW_COUNTRY_SALES_SUMMARY
-- Country-level performance for all countries with positive net revenue
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_COUNTRY_SALES_SUMMARY AS
SELECT
    r.region_name,
    r.country,
    ROUND(SUM(f.line_total), 2) AS net_revenue,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
    SUM(f.quantity) AS net_units_sold
FROM SALES_FACT f
JOIN REGION_DIM r ON f.region_key = r.region_key
GROUP BY r.region_name, r.country
HAVING SUM(f.line_total) > 0
ORDER BY net_revenue DESC;

