# Business KPI Definitions & Accounting Standards

To guarantee **≤ 0.1% variance** across Cleaned CSV (Python), Oracle SQL, Power BI, and Streamlit, every layer uses the exact mathematical rules below.

---

## 1. Transaction Inclusion Rules
- **Quarantined rows** (corrupted negative prices, unparseable/invalid dates, missing critical keys, exact/conflicting duplicates) are excluded from `curated_sales_clean.csv` and `FACT_SALES`.
- **Cancelled orders** (`order_status = 'Cancelled'`) are excluded from financial revenue (`FACT_SALES` contains only `Completed` and `Returned` transactions) so order cancellations do not artificially inflate order counts or distort AOV.
- **Legitimate Returns** (`order_status = 'Returned'`, `is_return = 'Y'`) have `quantity < 0`, `unit_price > 0`, and `net_sales_amount < 0`, reducing **Total Net Sales** and **Net Units Sold**.

---

## 2. Standardized KPI Formulas

### KPI 1: Total Net Sales (Primary Revenue Metric)
- **Definition**: Total revenue earned after deducting discounts and legitimate customer returns/refunds.
- **Row-Level Formula**:
  $$\text{gross\_amount} = \text{quantity} \times \text{unit\_price}$$
  $$\text{discount\_amount} = \text{gross\_amount} \times \left(\frac{\text{discount\_pct}}{100}\right)$$
  $$\text{net\_sales\_amount} = \text{gross\_amount} - \text{discount\_amount}$$
- **Aggregation**: `SUM(net_sales_amount)`
- **Oracle SQL**: `ROUND(SUM(net_sales_amount), 2)`
- **Power BI DAX**: `Total Net Sales = SUM(FACT_SALES[net_sales_amount])`

### KPI 2: Gross Profit & Gross Margin %
- **Definition**: Net revenue minus total cost of goods sold (`cost_amount = quantity * unit_cost`), expressed in currency and as a percentage of Net Sales.
- **Formulas**:
  $$\text{Gross Profit} = \sum (\text{net\_sales\_amount} - \text{cost\_amount})$$
  $$\text{Gross Margin \%} = \frac{\text{Gross Profit}}{\text{Total Net Sales}} \times 100$$
- **Oracle SQL**: `ROUND(SUM(gross_profit) / NULLIF(SUM(net_sales_amount), 0) * 100, 2)`
- **Power BI DAX**: `Gross Margin % = DIVIDE([Total Gross Profit], [Total Net Sales], 0)`

### KPI 3: Total Completed Orders
- **Definition**: Count of distinct completed (non-return) sales transactions.
- **Formula**: `COUNT(DISTINCT transaction_id)` where `is_return = 'N'`
- **Oracle SQL**: `COUNT(DISTINCT CASE WHEN is_return = 'N' THEN transaction_id END)`
- **Power BI DAX**: `Total Completed Orders = CALCULATE(DISTINCTCOUNT(FACT_SALES[transaction_id]), FACT_SALES[is_return] = "N")`

### KPI 4: Average Order Value (AOV)
- **Definition**: Average net revenue generated per completed customer order (excluding return credit notes from the denominator).
- **Formula**:
  $$\text{AOV} = \frac{\sum_{\text{is\_return}=\text{'N'}} \text{net\_sales\_amount}}{\text{Total Completed Orders}}$$
- **Oracle SQL**: `ROUND(SUM(CASE WHEN is_return = 'N' THEN net_sales_amount ELSE 0 END) / NULLIF(COUNT(DISTINCT CASE WHEN is_return = 'N' THEN transaction_id END), 0), 2)`
- **Power BI DAX**: `Average Order Value = DIVIDE(CALCULATE([Total Net Sales], FACT_SALES[is_return] = "N"), [Total Completed Orders], 0)`

### KPI 5: Total Net Units Sold
- **Definition**: Net quantity of items sold across all completed orders minus returned item quantities.
- **Formula**: `SUM(quantity)`
- **Oracle SQL**: `SUM(quantity)`
- **Power BI DAX**: `Total Net Units = SUM(FACT_SALES[quantity])`

### KPI 6: Return Rate %
- **Definition**: Percentage of distinct transactions that represent customer returns/refunds.
- **Formula**:
  $$\text{Return Rate \%} = \frac{\text{COUNT(DISTINCT transaction\_id WHERE is\_return = 'Y')}}{\text{COUNT(DISTINCT transaction\_id)}} \times 100$$
- **Oracle SQL**: `ROUND(COUNT(DISTINCT CASE WHEN is_return = 'Y' THEN transaction_id END) / NULLIF(COUNT(DISTINCT transaction_id), 0) * 100, 2)`
- **Power BI DAX**: `Return Rate % = DIVIDE(CALCULATE(DISTINCTCOUNT(FACT_SALES[transaction_id]), FACT_SALES[is_return] = "Y"), DISTINCTCOUNT(FACT_SALES[transaction_id]), 0)`

### KPI 7 (Trend Metric): Month-over-Month (MoM) Revenue Growth %
- **Definition**: Percentage change in Total Net Sales compared to the immediately preceding calendar month.
- **Formula**:
  $$\text{MoM Growth \%} = \frac{\text{Net Sales}_t - \text{Net Sales}_{t-1}}{\text{Net Sales}_{t-1}} \times 100$$

