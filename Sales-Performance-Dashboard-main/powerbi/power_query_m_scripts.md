# Power Query (M) Scripts for Power BI

Use **Option A** when connecting directly to your Oracle Database, or **Option B** when importing the reconciled Star Schema CSV files (`data/processed/*.csv`).

---

## Option A: Oracle Database Connection (`FACT_SALES` Example)
```powerquery
let
    Source = Oracle.Database("localhost:1521/XEPDB1", [HierarchicalNavigation=true]),
    RETAIL_ANALYTICS = Source{[Schema="RETAIL_ANALYTICS"]}[Data],
    FACT_SALES = RETAIL_ANALYTICS{[Name="FACT_SALES"]}[Data],
    ChangedType = Table.TransformColumnTypes(FACT_SALES, {
        {"SALES_KEY", Int64.Type},
        {"DATE_KEY", Int64.Type},
        {"PRODUCT_KEY", Int64.Type},
        {"CUSTOMER_KEY", Int64.Type},
        {"REGION_KEY", Int64.Type},
        {"QUANTITY", Int64.Type},
        {"UNIT_PRICE", type number},
        {"DISCOUNT_PCT", type number},
        {"GROSS_AMOUNT", type number},
        {"DISCOUNT_AMOUNT", type number},
        {"NET_SALES_AMOUNT", type number},
        {"COST_AMOUNT", type number},
        {"GROSS_PROFIT", type number}
    })
in
    ChangedType
```

---

## Option B: Curated Star Schema CSVs (`FACT_SALES` & `DIM_DATE` Examples)

### `FACT_SALES` (CSV)
```powerquery
let
    Source = Csv.Document(File.Contents("C:\path\to\sales-performance-dashboard\data\processed\fact_sales.csv"), [Delimiter=",", Columns=19, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_key", Int64.Type},
        {"transaction_id", type text},
        {"line_number", Int64.Type},
        {"date_key", Int64.Type},
        {"product_key", Int64.Type},
        {"customer_key", Int64.Type},
        {"region_key", Int64.Type},
        {"sales_channel", type text},
        {"payment_method", type text},
        {"order_status", type text},
        {"is_return", type text},
        {"quantity", Int64.Type},
        {"unit_price", type number},
        {"discount_pct", type number},
        {"gross_amount", type number},
        {"discount_amount", type number},
        {"net_sales_amount", type number},
        {"cost_amount", type number},
        {"gross_profit", type number}
    })
in
    ChangedType
```

### `DIM_DATE` (CSV)
```powerquery
let
    Source = Csv.Document(File.Contents("C:\path\to\sales-performance-dashboard\data\processed\dim_date.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"year_num", Int64.Type},
        {"quarter_num", Int64.Type},
        {"month_num", Int64.Type},
        {"month_name", type text},
        {"year_month", type text},
        {"day_of_week", Int64.Type},
        {"is_weekend", type text}
    })
in
    ChangedType
```

