-- =============================================================================
-- File: 05_reconciliation_queries.sql
-- Purpose: Control totals extracted from Oracle SQL for 3-way reconciliation
--          against Cleaned CSV and Power BI (tolerance <= 0.1%).
-- =============================================================================

-- Control Check 1: Overall Grand Totals
SELECT
    'ORACLE_SQL' AS source_system,
    ROUND(SUM(net_sales_amount), 2) AS total_net_sales,
    ROUND(SUM(gross_amount), 2)     AS total_gross_sales,
    ROUND(SUM(gross_profit), 2)     AS total_gross_profit,
    COUNT(DISTINCT CASE WHEN is_return = 'N' THEN transaction_id END) AS total_completed_orders,
    SUM(quantity)                   AS total_net_units_sold,
    COUNT(*)                        AS total_row_count
FROM FACT_SALES;

-- Control Check 2: Regional Breakdown Control Totals
SELECT
    r.region_name,
    ROUND(SUM(f.net_sales_amount), 2) AS total_net_sales,
    SUM(f.quantity)                   AS total_net_units_sold,
    COUNT(*)                          AS total_row_count
FROM FACT_SALES f
JOIN DIM_REGION r ON f.region_key = r.region_key
GROUP BY r.region_name
ORDER BY r.region_name;

