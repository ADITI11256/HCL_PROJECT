-- =============================================================================
-- File: 01_ddl_star_schema.sql
-- Purpose: Oracle Star Schema DDL for Sales Performance Dashboard (Retail & E-Commerce)
-- Compatibility: Oracle Database 19c / 21c / 23ai
-- =============================================================================

-- Safe idempotent drop helper blocks
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE FACT_SALES CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_DATE CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_PRODUCT CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_CUSTOMER CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_REGION CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DQ_AUDIT_LOG CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

-- -----------------------------------------------------------------------------
-- 1. DIM_DATE: Continuous Calendar Dimension
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_DATE (
    date_key      NUMBER(8)     NOT NULL,
    full_date     DATE          NOT NULL,
    year_num      NUMBER(4)     NOT NULL,
    quarter_num   NUMBER(1)     NOT NULL,
    month_num     NUMBER(2)     NOT NULL,
    month_name    VARCHAR2(20)  NOT NULL,
    year_month    VARCHAR2(7)   NOT NULL,
    day_of_week   NUMBER(1)     NOT NULL,
    is_weekend    CHAR(1)       NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT chk_dim_date_wknd CHECK (is_weekend IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 2. DIM_PRODUCT: Product Catalog Dimension
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_PRODUCT (
    product_key   NUMBER(10)    NOT NULL,
    product_id    VARCHAR2(30)  NOT NULL,
    product_name  VARCHAR2(150) NOT NULL,
    category      VARCHAR2(60)  NOT NULL,
    sub_category  VARCHAR2(60)  NOT NULL,
    unit_cost     NUMBER(12,2)  NOT NULL,
    list_price    NUMBER(12,2)  NOT NULL,
    CONSTRAINT pk_dim_product PRIMARY KEY (product_key),
    CONSTRAINT uq_dim_product_id UNIQUE (product_id),
    CONSTRAINT chk_dim_prod_price CHECK (list_price > 0 AND unit_cost >= 0)
);

-- -----------------------------------------------------------------------------
-- 3. DIM_CUSTOMER: Customer Account Dimension
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_CUSTOMER (
    customer_key        NUMBER(10)   NOT NULL,
    customer_id         VARCHAR2(30) NOT NULL,
    customer_segment    VARCHAR2(40) NOT NULL,
    acquisition_channel VARCHAR2(30) NOT NULL,
    CONSTRAINT pk_dim_customer PRIMARY KEY (customer_key),
    CONSTRAINT uq_dim_customer_id UNIQUE (customer_id)
);

-- -----------------------------------------------------------------------------
-- 4. DIM_REGION: Geographic Market Dimension
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_REGION (
    region_key     NUMBER(10)   NOT NULL,
    region_code    VARCHAR2(20) NOT NULL,
    region_name    VARCHAR2(50) NOT NULL,
    state_province VARCHAR2(60) NOT NULL,
    country        VARCHAR2(60) NOT NULL,
    CONSTRAINT pk_dim_region PRIMARY KEY (region_key),
    CONSTRAINT uq_dim_region_code UNIQUE (region_code)
);

-- -----------------------------------------------------------------------------
-- 5. FACT_SALES: Validated Transaction Line Fact Table
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_SALES (
    sales_key        NUMBER(12)    NOT NULL,
    transaction_id   VARCHAR2(40)  NOT NULL,
    line_number      NUMBER(4)     NOT NULL,
    date_key         NUMBER(8)     NOT NULL,
    product_key      NUMBER(10)    NOT NULL,
    customer_key     NUMBER(10)    NOT NULL,
    region_key       NUMBER(10)    NOT NULL,
    sales_channel    VARCHAR2(30)  NOT NULL,
    payment_method   VARCHAR2(40)  NOT NULL,
    order_status     VARCHAR2(20)  NOT NULL,
    is_return        CHAR(1)       NOT NULL,
    quantity         NUMBER(10)    NOT NULL,
    unit_price       NUMBER(12,2)  NOT NULL,
    discount_pct     NUMBER(5,2)   NOT NULL,
    gross_amount     NUMBER(14,2)  NOT NULL,
    discount_amount  NUMBER(14,2)  NOT NULL,
    net_sales_amount NUMBER(14,2)  NOT NULL,
    cost_amount      NUMBER(14,2)  NOT NULL,
    gross_profit     NUMBER(14,2)  NOT NULL,
    loaded_at        TIMESTAMP     DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT pk_fact_sales PRIMARY KEY (sales_key),
    CONSTRAINT uq_fact_sales_tx_line UNIQUE (transaction_id, line_number),
    CONSTRAINT fk_fact_date FOREIGN KEY (date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT fk_fact_product FOREIGN KEY (product_key) REFERENCES DIM_PRODUCT (product_key),
    CONSTRAINT fk_fact_customer FOREIGN KEY (customer_key) REFERENCES DIM_CUSTOMER (customer_key),
    CONSTRAINT fk_fact_region FOREIGN KEY (region_key) REFERENCES DIM_REGION (region_key),
    CONSTRAINT chk_fact_return CHECK (is_return IN ('Y', 'N')),
    CONSTRAINT chk_fact_status CHECK (order_status IN ('Completed', 'Returned')),
    CONSTRAINT chk_fact_unit_price CHECK (unit_price > 0)
);

CREATE INDEX idx_fact_sales_date     ON FACT_SALES (date_key);
CREATE INDEX idx_fact_sales_product  ON FACT_SALES (product_key);
CREATE INDEX idx_fact_sales_region   ON FACT_SALES (region_key);
CREATE INDEX idx_fact_sales_customer ON FACT_SALES (customer_key);
CREATE INDEX idx_fact_sales_channel  ON FACT_SALES (sales_channel);

-- -----------------------------------------------------------------------------
-- 6. DQ_AUDIT_LOG: ETL Data Quality & Control Total Audit Table
-- -----------------------------------------------------------------------------
CREATE TABLE DQ_AUDIT_LOG (
    audit_id               NUMBER(10)   GENERATED BY DEFAULT ON NULL AS IDENTITY PRIMARY KEY,
    batch_id               VARCHAR2(50) NOT NULL,
    run_timestamp          TIMESTAMP    DEFAULT CURRENT_TIMESTAMP NOT NULL,
    raw_row_count          NUMBER(12)   NOT NULL,
    clean_row_count        NUMBER(12)   NOT NULL,
    quarantine_row_count   NUMBER(12)   NOT NULL,
    null_fixed_count       NUMBER(12)   NOT NULL,
    duplicate_removed_count NUMBER(12)  NOT NULL,
    invalid_date_count     NUMBER(12)   NOT NULL,
    negative_anomaly_count NUMBER(12)   NOT NULL,
    negative_return_count  NUMBER(12)   NOT NULL,
    total_net_sales        NUMBER(16,2) NOT NULL,
    CONSTRAINT uq_dq_audit_batch UNIQUE (batch_id)
);

