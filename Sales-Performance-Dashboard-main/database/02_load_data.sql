-- =============================================================================
-- File: database/02_load_data.sql
-- Purpose: Load cleaned_retail_sales.csv into Oracle Star Schema Tables
--
-- HOW TO LOAD DATA IN ORACLE SQL DEVELOPER (Step-by-Step):
--   1. Run database/01_create_tables.sql first to create STG_RETAIL_SALES and
--      the 5 Star Schema tables.
--   2. In Oracle SQL Developer's Connections panel, expand your user -> Tables.
--   3. Right-click STG_RETAIL_SALES -> "Import Data...".
--   4. Browse and select: data/processed/cleaned_retail_sales.csv
--      - Format: csv, Header: Checked, Encoding: UTF-8.
--   5. Click Next through Column Definition (match columns by name) -> Finish.
--   6. Once STG_RETAIL_SALES is populated, run THIS script (02_load_data.sql)
--      using F5 (Run Script) to populate DATE_DIM, PRODUCT_DIM, REGION_DIM,
--      CUSTOMER_DIM, and SALES_FACT.
--
-- ALTERNATIVE (SQL*Loader Command-Line):
--   You can also load STG_RETAIL_SALES via `sqlldr` using a control file with
--   `INFILE 'data/processed/cleaned_retail_sales.csv'`, `SKIP=1`, and
--   `FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'`, then run this SQL.
-- =============================================================================

-- Clear Star Schema tables in child-to-parent order before reloading
DELETE FROM SALES_FACT;
DELETE FROM CUSTOMER_DIM;
DELETE FROM REGION_DIM;
DELETE FROM PRODUCT_DIM;
DELETE FROM DATE_DIM;
COMMIT;

-- -----------------------------------------------------------------------------
-- 1. Populate DATE_DIM from STG_RETAIL_SALES
-- -----------------------------------------------------------------------------
INSERT INTO DATE_DIM (
    date_key,
    full_date,
    year_num,
    quarter_num,
    month_num,
    month_name,
    year_month,
    day_of_week,
    is_weekend
)
SELECT DISTINCT
    TO_NUMBER(TO_CHAR(TO_DATE(s.invoice_date, 'YYYY-MM-DD'), 'YYYYMMDD')) AS date_key,
    TO_DATE(s.invoice_date, 'YYYY-MM-DD')                                 AS full_date,
    EXTRACT(YEAR FROM TO_DATE(s.invoice_date, 'YYYY-MM-DD'))              AS year_num,
    TO_NUMBER(TO_CHAR(TO_DATE(s.invoice_date, 'YYYY-MM-DD'), 'Q'))        AS quarter_num,
    EXTRACT(MONTH FROM TO_DATE(s.invoice_date, 'YYYY-MM-DD'))             AS month_num,
    RTRIM(TO_CHAR(TO_DATE(s.invoice_date, 'YYYY-MM-DD'), 'Month', 'NLS_DATE_LANGUAGE=ENGLISH')) AS month_name,
    s.year_month                                                          AS year_month,
    TO_NUMBER(TO_CHAR(TO_DATE(s.invoice_date, 'YYYY-MM-DD'), 'D'))        AS day_of_week,
    CASE
        WHEN UPPER(TRIM(TO_CHAR(TO_DATE(s.invoice_date, 'YYYY-MM-DD'), 'DY', 'NLS_DATE_LANGUAGE=ENGLISH'))) IN ('SAT', 'SUN')
        THEN 'Y'
        ELSE 'N'
    END AS is_weekend
FROM STG_RETAIL_SALES s;

-- -----------------------------------------------------------------------------
-- 2. Populate PRODUCT_DIM from STG_RETAIL_SALES (1 row per unique stock_code)
-- -----------------------------------------------------------------------------
INSERT INTO PRODUCT_DIM (
    stock_code,
    description,
    is_service_fee,
    unit_price_ref
)
SELECT
    s.stock_code,
    MAX(s.description) AS description,
    MAX(CASE WHEN UPPER(TRIM(s.is_service_fee)) IN ('TRUE', 'Y', '1') THEN 'Y' ELSE 'N' END) AS is_service_fee,
    ROUND(AVG(s.unit_price), 4) AS unit_price_ref
FROM STG_RETAIL_SALES s
GROUP BY s.stock_code;

-- -----------------------------------------------------------------------------
-- 3. Populate REGION_DIM from STG_RETAIL_SALES (1 row per unique country)
-- -----------------------------------------------------------------------------
INSERT INTO REGION_DIM (
    country,
    region_name
)
SELECT
    s.country,
    MAX(s.region) AS region_name
FROM STG_RETAIL_SALES s
GROUP BY s.country;

-- -----------------------------------------------------------------------------
-- 4. Populate CUSTOMER_DIM from STG_RETAIL_SALES (1 row per unique customer_id)
-- -----------------------------------------------------------------------------
INSERT INTO CUSTOMER_DIM (
    customer_id,
    is_guest_customer
)
SELECT
    s.customer_id,
    MAX(CASE WHEN UPPER(TRIM(s.is_guest_customer)) IN ('TRUE', 'Y', '1') THEN 'Y' ELSE 'N' END) AS is_guest_customer
FROM STG_RETAIL_SALES s
GROUP BY s.customer_id;

-- -----------------------------------------------------------------------------
-- 5. Populate SALES_FACT by joining staging rows to all 4 Dimension tables
-- -----------------------------------------------------------------------------
INSERT /*+ APPEND */ INTO SALES_FACT (
    invoice_no,
    date_key,
    product_key,
    region_key,
    customer_key,
    invoice_timestamp,
    quantity,
    unit_price,
    line_total,
    transaction_type,
    is_return,
    is_unusual_outlier,
    description_imputed
)
SELECT
    s.invoice_no,
    d.date_key,
    p.product_key,
    r.region_key,
    c.customer_key,
    TO_TIMESTAMP(s.invoice_timestamp, 'YYYY-MM-DD HH24:MI:SS') AS invoice_timestamp,
    s.quantity,
    s.unit_price,
    s.line_total,
    s.transaction_type,
    CASE WHEN UPPER(TRIM(s.is_return)) IN ('TRUE', 'Y', '1') THEN 'Y' ELSE 'N' END AS is_return,
    CASE WHEN UPPER(TRIM(s.is_unusual_outlier)) IN ('TRUE', 'Y', '1') THEN 'Y' ELSE 'N' END AS is_unusual_outlier,
    CASE WHEN UPPER(TRIM(s.description_imputed)) IN ('TRUE', 'Y', '1') THEN 'Y' ELSE 'N' END AS description_imputed
FROM STG_RETAIL_SALES s
JOIN DATE_DIM d     ON d.full_date   = TO_DATE(s.invoice_date, 'YYYY-MM-DD')
JOIN PRODUCT_DIM p  ON p.stock_code  = s.stock_code
JOIN REGION_DIM r   ON r.country     = s.country
JOIN CUSTOMER_DIM c ON c.customer_id = s.customer_id;

COMMIT;

-- =============================================================================
-- OPTIONAL REFERENCE: Manual Single-Row INSERT Syntax (For Small Unit Tests Only)
-- =============================================================================
/*
INSERT INTO DATE_DIM (date_key, full_date, year_num, quarter_num, month_num, month_name, year_month, day_of_week, is_weekend)
VALUES (20101201, TO_DATE('2010-12-01', 'YYYY-MM-DD'), 2010, 4, 12, 'December', '2010-12', 4, 'N');

INSERT INTO PRODUCT_DIM (stock_code, description, is_service_fee, unit_price_ref)
VALUES ('85123A', 'WHITE HANGING HEART T-LIGHT HOLDER', 'N', 2.55);

INSERT INTO REGION_DIM (country, region_name)
VALUES ('United Kingdom', 'United Kingdom');

INSERT INTO CUSTOMER_DIM (customer_id, is_guest_customer)
VALUES ('17850', 'N');

INSERT INTO SALES_FACT (
    invoice_no, date_key, product_key, region_key, customer_key,
    invoice_timestamp, quantity, unit_price, line_total, transaction_type,
    is_return, is_unusual_outlier, description_imputed
)
SELECT
    '536365', 20101201, p.product_key, r.region_key, c.customer_key,
    TO_TIMESTAMP('2010-12-01 08:26:00', 'YYYY-MM-DD HH24:MI:SS'),
    6, 2.55, 15.30, 'Sale', 'N', 'N', 'N'
FROM PRODUCT_DIM p, REGION_DIM r, CUSTOMER_DIM c
WHERE p.stock_code = '85123A'
  AND r.country = 'United Kingdom'
  AND c.customer_id = '17850';
COMMIT;
*/

