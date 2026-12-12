-- =============================================================================
-- File: 02_load_data.ctl
-- Purpose: SQL*Loader control file for bulk loading FACT_SALES from curated CSV.
-- Usage:
--   sqlldr userid=retail_analytics/password@localhost:1521/XEPDB1 \
--          control=oracle_sql/02_load_data.ctl log=fact_sales_load.log
-- Note: Load DIM_DATE, DIM_PRODUCT, DIM_CUSTOMER, and DIM_REGION before FACT_SALES,
--       or run `python -m src.oracle_loader` to load all dimensions and facts via python-oracledb.
-- =============================================================================

OPTIONS (SKIP=1, ERRORS=0, DIRECT=TRUE)
LOAD DATA
INFILE 'data/processed/fact_sales.csv'
TRUNCATE
INTO TABLE FACT_SALES
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    sales_key,
    transaction_id,
    line_number,
    date_key,
    product_key,
    customer_key,
    region_key,
    sales_channel,
    payment_method,
    order_status,
    is_return,
    quantity,
    unit_price,
    discount_pct,
    gross_amount,
    discount_amount,
    net_sales_amount,
    cost_amount,
    gross_profit,
    loaded_at SYSTIMESTAMP
)

