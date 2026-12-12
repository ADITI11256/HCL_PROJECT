-- =============================================================================
-- File: 04_business_queries.sql
-- Purpose: Ad-hoc analytical queries for executive insight generation.
-- =============================================================================

-- Q1: Customer Segment Revenue, Order Volume & AOV
SELECT
    c.customer_segment,
    COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END) AS completed_orders,
    ROUND(SUM(f.net_sales_amount), 2) AS total_net_sales,
    ROUND(
        SUM(CASE WHEN f.is_return = 'N' THEN f.net_sales_amount ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN f.is_return = 'N' THEN f.transaction_id END), 0),
        2
    ) AS avg_order_value,
    ROUND(SUM(f.gross_profit), 2) AS total_gross_profit
FROM FACT_SALES f
JOIN DIM_CUSTOMER c ON f.customer_key = c.customer_key
GROUP BY c.customer_segment
ORDER BY total_net_sales DESC;

-- Q2: Category Performance & Return Rate Monitoring
SELECT
    p.category,
    ROUND(SUM(f.net_sales_amount), 2) AS total_net_sales,
    ROUND(SUM(f.gross_profit), 2)     AS total_gross_profit,
    ROUND(SUM(f.gross_profit) / NULLIF(SUM(f.net_sales_amount), 0) * 100, 2) AS gross_margin_pct,
    ROUND(
        COUNT(DISTINCT CASE WHEN f.is_return = 'Y' THEN f.transaction_id END)
        / NULLIF(COUNT(DISTINCT f.transaction_id), 0) * 100,
        2
    ) AS return_rate_pct
FROM FACT_SALES f
JOIN DIM_PRODUCT p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY total_net_sales DESC;

-- Q3: Top 3 Products within Each Region (Window Function)
SELECT *
FROM (
    SELECT
        r.region_name,
        p.product_name,
        ROUND(SUM(f.net_sales_amount), 2) AS regional_net_sales,
        RANK() OVER (PARTITION BY r.region_name ORDER BY SUM(f.net_sales_amount) DESC) AS region_prod_rank
    FROM FACT_SALES f
    JOIN DIM_REGION r  ON f.region_key = r.region_key
    JOIN DIM_PRODUCT p ON f.product_key = p.product_key
    GROUP BY r.region_name, p.product_name
)
WHERE region_prod_rank <= 3
ORDER BY region_name, region_prod_rank;

