# Raw & Cleaned Dataset Instructions

## 1. Raw Dataset Sources

### Option A: Public Kaggle Retail Transaction Dataset (Primary External Benchmark)
- **Dataset Title:** E-Commerce Data (Actual transactions from UK retailer)
- **Kaggle URL:** https://www.kaggle.com/datasets/carrie1/ecommerce-data
- **Original Source / DOI:** UCI Machine Learning Repository — *Online Retail* (`https://doi.org/10.24432/C5BW33`)
- **Attribution:** Daqing Chen (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Placement Steps:**
  1. Download `archive.zip` from the Kaggle URL above and extract `data.csv`.
  2. Place the untouched raw file at: `data/raw/data.csv`.
  3. Run `python3 -m src.data_cleaning` and `python3 -m src.eda`.

### Option B: Reproducible Omni-Channel Raw Dataset (Included for Immediate End-to-End Execution)
- **File:** `data/raw/raw_retail_transactions.csv` (generated deterministically by `src/generate_sample_data.py`, `12,240` rows across 2024–2025 with realistic nulls, duplicates, mixed/invalid dates, and negative returns vs. corrupted errors).
- **Command:** `python3 -m src.pipeline_runner --all`

> **Governance Rule:** Raw CSV files in `data/raw/` are always treated as **read-only** and are never modified in-place.

---

## 2. Cleaned Dataset Outputs (`data/processed/`)

| Output File | Produced By | Description |
| :--- | :--- | :--- |
| `data/processed/curated_sales_clean.csv` | `src/pipeline_runner.py` | `11,257` validated omni-channel rows (`Completed` + `Returned`) with ISO dates, standardized regions/channels, and calculated Net Sales & Gross Profit. |
| `data/processed/dim_date.csv`, `dim_product.csv`, `dim_customer.csv`, `dim_region.csv`, `fact_sales.csv` | `src/data_cleaner.py` | Normalized Star Schema CSVs ready for Oracle SQL loading and Power BI import. |
| `data/quarantine/quarantine_records.csv` | `src/data_validator.py` | `983` excluded/quarantined records with `dq_issue_type` and `dq_reason`. |
| `data/processed/cleaned_retail_sales.csv` | `src/data_cleaning.py` | Cleaned Kaggle Online Retail dataset (generated once `data/raw/data.csv` is placed and `python3 -m src.data_cleaning` runs). |
| `data/processed/quarantined_records.csv` | `src/data_cleaning.py` | Quarantined rows from the Kaggle dataset with `quarantine_stage` and `quarantine_reason`. |
