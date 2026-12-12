# Problem Statement — Sales Performance Dashboard (Retail & E-Commerce Analytics)

## 1. Business Context
Omni-channel retail enterprises operate across both physical **Retail Stores** and **E-Commerce** platforms, serving diverse customer segments (`Consumer`, `Corporate`, `VIP`) across multiple geographic regions (`North`, `South`, `East`, `West`, `Central`). Every day, point-of-sale (POS) terminals and web checkout services export transactional CSV files containing order lines, product SKUs, pricing, discounts, returns, and regional metadata.

## 2. Core Problem
In practice, raw transactional exports cannot be trusted directly for executive decision-making due to four recurring operational challenges:

1. **Data Quality Degradation**: Raw extracts contain missing values (null `customer_id`, `region`, or `discount_pct`), duplicate order lines caused by POS/API retries, inconsistent date strings (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, invalid calendar dates), and unexplained negative sales amounts.
2. **Ambiguous Negative Revenue**: Without explicit investigation, negative amounts mix **legitimate customer returns/refunds** (which must reduce Net Sales) with **corrupted system errors** (such as negative unit prices or positive quantities with negative totals), distorting revenue and margin calculations.
3. **Siloed Reporting & Metric Drift**: Analysts computing KPIs in ad-hoc spreadsheets, database engineers querying Oracle tables, and business stakeholders viewing Power BI dashboards often use inconsistent definitions (e.g., Gross vs. Net Sales, or including Cancelled orders), causing conflicting revenue totals across systems.
4. **Lack of Executive Visibility**: Decision-makers need an interactive, filterable view of regional performance, monthly growth trends, product profitability, and Top 10 revenue drivers.

## 3. Project Objectives
1. **Clean and Validate Raw Transactions**: Build a deterministic Python (`Pandas`, `NumPy`) data quality engine that handles nulls, deduplicates records, standardizes mixed date formats, investigates negative amounts, and quarantines corrupted rows with an auditable Data Quality Report.
2. **Design a Normalized Star Schema in Oracle SQL**: Model dimensions (`DIM_DATE`, `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_REGION`) and `FACT_SALES` with referential integrity, indexes, and analytical SQL views.
3. **Standardize and Visualize 6+ Business KPIs**: Define exact formulas for Net Sales, Gross Profit Margin %, Completed Orders, Average Order Value (AOV), Net Units Sold, and Return Rate % across Python (`Matplotlib`), Oracle SQL, Power BI (DAX), and Streamlit.
4. **Deliver Interactive BI Dashboards**: Provide a Power BI design specification (6 KPIs, 4 slicers including Region, Top 10 Products, Monthly Trends, Regional Comparison) alongside a live interactive Streamlit companion interface.
5. **Enforce 3-Way Financial Reconciliation (≤ 0.1%)**: Automate cross-system verification ensuring Total Net Sales, Gross Sales, Orders, and Units reconcile across **Cleaned CSV**, **Oracle SQL**, and **Power BI** within a strict `0.1%` tolerance.

