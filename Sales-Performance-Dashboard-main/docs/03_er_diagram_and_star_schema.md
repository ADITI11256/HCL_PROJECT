# Star Schema & Entity-Relationship Architecture

## 1. Dimensional Modeling Rationale
A **Star Schema** is used in the Oracle SQL warehouse (`oracle_sql/01_ddl_star_schema.sql`) and mirrored in Power BI's semantic model. Separating descriptive attributes into Dimension tables (`DIM_*`) and quantitative transaction metrics into a central Fact table (`FACT_SALES`) delivers:
- **Fast Analytical Aggregations**: Narrow fact rows with indexed integer surrogate keys.
- **Consistent Slicing**: Slicers on Region, Date (`year_month`), Category, and Sales Channel filter `FACT_SALES` cleanly via single-direction `1:*` relationships.
- **Chronological Continuity**: `DIM_DATE` guarantees continuous monthly sorting (`year_month`) and weekend/quarter rollups.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "date_key (1:N)"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key (1:N)"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key (1:N)"
    DIM_REGION ||--o{ FACT_SALES : "region_key (1:N)"

    DIM_DATE {
        NUMBER date_key PK "Surrogate YYYYMMDD"
        DATE full_date UK
        NUMBER year_num
        NUMBER quarter_num
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month "YYYY-MM"
        NUMBER day_of_week
        CHAR is_weekend "Y/N"
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id UK
        VARCHAR2 product_name
        VARCHAR2 category
        VARCHAR2 sub_category
        NUMBER unit_cost
        NUMBER list_price
    }

    DIM_CUSTOMER {
        NUMBER customer_key PK
        VARCHAR2 customer_id UK
        VARCHAR2 customer_segment
        VARCHAR2 acquisition_channel
    }

    DIM_REGION {
        NUMBER region_key PK
        VARCHAR2 region_code UK
        VARCHAR2 region_name
        VARCHAR2 state_province
        VARCHAR2 country
    }

    FACT_SALES {
        NUMBER sales_key PK
        VARCHAR2 transaction_id
        NUMBER line_number
        NUMBER date_key FK
        NUMBER product_key FK
        NUMBER customer_key FK
        NUMBER region_key FK
        VARCHAR2 sales_channel
        VARCHAR2 payment_method
        VARCHAR2 order_status
        CHAR is_return "Y/N"
        NUMBER quantity
        NUMBER unit_price
        NUMBER discount_pct
        NUMBER gross_amount
        NUMBER discount_amount
        NUMBER net_sales_amount
        NUMBER cost_amount
        NUMBER gross_profit
        TIMESTAMP loaded_at
    }

    DQ_AUDIT_LOG {
        NUMBER audit_id PK
        VARCHAR2 batch_id
        TIMESTAMP run_timestamp
        NUMBER raw_row_count
        NUMBER clean_row_count
        NUMBER quarantine_row_count
        NUMBER null_fixed_count
        NUMBER duplicate_removed_count
        NUMBER invalid_date_count
        NUMBER negative_anomaly_count
        NUMBER negative_return_count
        NUMBER total_net_sales
    }
```

---

## 3. Table Grain & Key Specifications

| Table | Type | Grain | Primary Key | Natural / Unique Key |
| :--- | :--- | :--- | :--- | :--- |
| `DIM_DATE` | Dimension | 1 row per calendar day (2024-01-01 to 2025-12-31) | `date_key` (`YYYYMMDD`) | `full_date` |
| `DIM_PRODUCT` | Dimension | 1 row per SKU | `product_key` | `product_id` |
| `DIM_CUSTOMER` | Dimension | 1 row per customer account (`CUST-UNKNOWN` for imputed nulls) | `customer_key` | `customer_id` |
| `DIM_REGION` | Dimension | 1 row per geographic market (`REG-UNK` fallback if needed) | `region_key` | `region_code` |
| `FACT_SALES` | Fact | 1 row per validated order line (`Completed` or `Returned`) | `sales_key` | `(transaction_id, line_number)` |
| `DQ_AUDIT_LOG` | Governance | 1 row per ETL execution batch | `audit_id` | `batch_id` |

