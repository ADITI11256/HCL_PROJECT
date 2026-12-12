-- =============================================================================
-- File: database/04_analysis_queries.sql
-- Purpose: Comprehensive Oracle SQL Analytical Queries
-- Demonstrates: SELECT, WHERE, JOIN, GROUP BY, HAVING, ORDER BY, Aggregates,
--               and Analytic Window Functions (DENSE_RANK, RANK, LAG, SUM OVER)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Q1: Total Revenue, Total Completed Orders, and Average Order Value (AOV)
-- -----------------------------------------------------------------------------
SELECT
    ROUND(SUM(f.line_total), 2) AS total_net_revenue,
    ROUND(SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END), 2) AS gross_completed_sales,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS total_completed_orders,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END), 0),
        2
    ) AS average_order_value,
    SUM(f.quantity) AS net_units_sold
FROM SALES_FACT f;

-- -----------------------------------------------------------------------------
-- Q2: Monthly Sales Analysis with MoM Growth % and Running YTD Revenue
-- Uses: JOIN, GROUP BY, ORDER BY, Aggregate SUM/COUNT, Window LAG() & SUM() OVER
-- -----------------------------------------------------------------------------
SELECT
    d.year_num,
    d.month_num,
    d.year_month,
    ROUND(SUM(f.line_total), 2) AS monthly_net_revenue,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
    ROUND(
        (SUM(f.line_total) - LAG(SUM(f.line_total)) OVER (ORDER BY d.year_month))
        / NULLIF(LAG(SUM(f.line_total)) OVER (ORDER BY d.year_month), 0) * 100,
        2
    ) AS mom_growth_pct,
    ROUND(
        SUM(SUM(f.line_total)) OVER (PARTITION BY d.year_num ORDER BY d.month_num),
        2
    ) AS ytd_cumulative_revenue
FROM SALES_FACT f
JOIN DATE_DIM d ON f.date_key = d.date_key
GROUP BY d.year_num, d.month_num, d.year_month
ORDER BY d.year_month;

-- -----------------------------------------------------------------------------
-- Q3: Regional Sales Analysis (Filtered to Active Regions with Revenue > 0)
-- Uses: JOIN, GROUP BY, HAVING, ORDER BY, RATIO_TO_REPORT Window Function
-- -----------------------------------------------------------------------------
SELECT
    r.region_name,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
    SUM(f.quantity) AS net_units_sold,
    ROUND(SUM(f.line_total), 2) AS net_revenue,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END), 0),
        2
    ) AS avg_order_value,
    ROUND(RATIO_TO_REPORT(SUM(f.line_total)) OVER () * 100, 2) AS pct_share_of_revenue
FROM SALES_FACT f
JOIN REGION_DIM r ON f.region_key = r.region_key
GROUP BY r.region_name
HAVING SUM(f.line_total) > 0
ORDER BY net_revenue DESC;

-- -----------------------------------------------------------------------------
-- Q4: Top 10 Merchandise Products by Net Revenue
-- Uses: WHERE, JOIN, GROUP BY, HAVING, DENSE_RANK() Window Function, ORDER BY
-- -----------------------------------------------------------------------------
SELECT
    product_rank,
    stock_code,
    description,
    net_revenue,
    net_units_sold,
    completed_orders
FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY SUM(f.line_total) DESC) AS product_rank,
        p.stock_code,
        p.description,
        ROUND(SUM(f.line_total), 2) AS net_revenue,
        SUM(f.quantity) AS net_units_sold,
        COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders
    FROM SALES_FACT f
    JOIN PRODUCT_DIM p ON f.product_key = p.product_key
    WHERE p.is_service_fee = 'N'
    GROUP BY p.stock_code, p.description
    HAVING SUM(f.line_total) > 0
)
WHERE product_rank <= 10
ORDER BY product_rank ASC;

-- -----------------------------------------------------------------------------
-- Q5: High-Volume Country Analysis (Countries with >= 20 Completed Orders)
-- Uses: WHERE, JOIN, GROUP BY, HAVING, ORDER BY, Aggregate MIN/MAX/AVG/SUM
-- -----------------------------------------------------------------------------
SELECT
    r.region_name,
    r.country,
    COUNT(DISTINCT f.invoice_no) AS completed_orders,
    ROUND(SUM(f.line_total), 2) AS gross_completed_sales,
    ROUND(AVG(f.line_total), 2) AS avg_line_value,
    ROUND(MAX(f.line_total), 2) AS max_single_line_sale
FROM SALES_FACT f
JOIN REGION_DIM r ON f.region_key = r.region_key
WHERE f.is_return = 'N'
GROUP BY r.region_name, r.country
HAVING COUNT(DISTINCT f.invoice_no) >= 20
ORDER BY gross_completed_sales DESC;

-- -----------------------------------------------------------------------------
-- Q6: Top 3 Products within Each Region
-- Uses: Multi-table JOIN, WHERE, GROUP BY, PARTITION BY Window Function
-- -----------------------------------------------------------------------------
SELECT
    region_name,
    region_product_rank,
    stock_code,
    description,
    regional_net_revenue
FROM (
    SELECT
        r.region_name,
        p.stock_code,
        p.description,
        ROUND(SUM(f.line_total), 2) AS regional_net_revenue,
        RANK() OVER (PARTITION BY r.region_name ORDER BY SUM(f.line_total) DESC) AS region_product_rank
    FROM SALES_FACT f
    JOIN REGION_DIM r  ON f.region_key = r.region_key
    JOIN PRODUCT_DIM p ON f.product_key = p.product_key
    WHERE p.is_service_fee = 'N'
    GROUP BY r.region_name, p.stock_code, p.description
)
WHERE region_product_rank <= 3
ORDER BY region_name ASC, region_product_rank ASC;

-- -----------------------------------------------------------------------------
-- Q7: Guest vs. Registered Customer Revenue & AOV Comparison
-- -----------------------------------------------------------------------------
SELECT
    CASE WHEN c.is_guest_customer = 'Y' THEN 'Guest / Unknown Customer' ELSE 'Registered Customer' END AS customer_type,
    COUNT(DISTINCT c.customer_id) AS distinct_customers,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END) AS completed_orders,
    ROUND(SUM(f.line_total), 2) AS net_revenue,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.line_total ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.invoice_no END), 0),
        2
    ) AS avg_order_value
FROM SALES_FACT f
JOIN CUSTOMER_DIM c ON f.customer_key = c.customer_key
GROUP BY c.is_guest_customer
ORDER BY net_revenue DESC;

