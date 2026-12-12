# Data Quality & Validation Report

## 1. Executive Audit Summary
- **Raw Input Records:** `12,240`
- **Validated Clean Records (`FACT_SALES`):** `11,257`
- **Quarantined / Excluded Records:** `983`
- **Imputable Null Fields Fixed:** `344`
- **Legitimate Negative Returns Retained (`is_return = 'Y'`):** `420`

## 2. Mandatory Constraint Resolution Breakdown

### A. Duplicate Records Handled
- **Exact full-row duplicates dropped:** `180`
- **Conflicting `(transaction_id, line_number)` key duplicates quarantined:** `60`
- **Total duplicates removed:** `240`

### B. Null Values Handled
- **Critical missing-key rows quarantined** (`transaction_id`, `unit_price`, etc.): `170`
- **Non-critical nulls deterministically imputed:**
  - `customer_id`: `70`
  - `customer_segment`: `68`
  - `region`: `69`
  - `discount_pct`: `69`
  - `payment_method`: `68`

### C. Invalid Date Formats Handled
- **Unparseable or out-of-range dates quarantined:** `200`
- Supported mixed input formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`, `YYYY/MM/DD`) standardized to ISO `YYYY-MM-DD`.

### D. Negative Sales Investigation
- **Legitimate Customer Returns Retained** (`quantity < 0`, `unit_price > 0`, `order_status = 'Returned'`): `420`
- **Corrupted Negative Price / Zero Quantity Quarantined:** `59`
- **Positive Quantity with Negative Sales Quarantined:** `60`
- **Negative Quantity Marked Completed Quarantined:** `60`

## 3. Quarantine Log Distribution

| Quarantine Issue Type | Record Count |
| :--- | ---: |
| `INVALID_DATE_FORMAT` | 200 |
| `CANCELLED_ORDER_EXCLUDED` | 194 |
| `EXACT_DUPLICATE_ROW` | 180 |
| `MISSING_CRITICAL_FIELD` | 170 |
| `DUPLICATE_TRANSACTION_LINE` | 60 |
| `POSITIVE_QTY_NEGATIVE_SALES_ANOMALY` | 60 |
| `NEGATIVE_QTY_NON_RETURN_ANOMALY` | 60 |
| `NEGATIVE_OR_ZERO_PRICE_OR_QTY` | 59 |
