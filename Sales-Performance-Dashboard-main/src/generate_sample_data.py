"""Reproducible raw retail & e-commerce transaction generator with realistic data quality anomalies."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from src.config_loader import load_settings


PRODUCT_CATALOG = [
    ("SKU-101", "ProBook Ultrabook 14\"", "Electronics", "Laptops", 620.00, 899.00),
    ("SKU-102", "AeroNoise ANC Headphones", "Electronics", "Audio", 95.00, 179.00),
    ("SKU-103", "4K UltraSharp Monitor 27\"", "Electronics", "Monitors", 240.00, 399.00),
    ("SKU-104", "SmartWatch Pulse X2", "Electronics", "Wearables", 110.00, 219.00),
    ("SKU-105", "ErgoMech Wireless Keyboard", "Electronics", "Peripherals", 42.00, 89.00),
    ("SKU-106", "Precision Pro Mouse", "Electronics", "Peripherals", 24.00, 54.00),
    ("SKU-107", "ThunderDock USB-C Hub", "Electronics", "Accessories", 35.00, 74.00),
    ("SKU-201", "ErgoMesh Executive Chair", "Furniture", "Seating", 185.00, 349.00),
    ("SKU-202", "FlexStand Motor Desk", "Furniture", "Desks", 260.00, 489.00),
    ("SKU-203", "Nordic Oak Bookshelf", "Furniture", "Storage", 95.00, 189.00),
    ("SKU-204", "Lumina LED Desk Lamp", "Furniture", "Lighting", 28.00, 59.00),
    ("SKU-205", "Acoustic Studio Panel Set", "Furniture", "Office Decor", 55.00, 115.00),
    ("SKU-301", "CloudWeave Running Shoes", "Apparel", "Footwear", 48.00, 119.00),
    ("SKU-302", "Merino All-Weather Jacket", "Apparel", "Outerwear", 68.00, 149.00),
    ("SKU-303", "Essential Cotton Polo Pack", "Apparel", "Tops", 22.00, 49.00),
    ("SKU-304", "Urban Tech Backpack 28L", "Apparel", "Bags", 38.00, 84.00),
    ("SKU-401", "BaristaPro Espresso Maker", "Home & Kitchen", "Appliances", 195.00, 369.00),
    ("SKU-402", "AeroCrisp Air Fryer 6L", "Home & Kitchen", "Appliances", 64.00, 129.00),
    ("SKU-403", "ChefForge Knife Block 8pc", "Home & Kitchen", "Cookware", 58.00, 124.00),
    ("SKU-404", "PureFlow HEPA Purifier", "Home & Kitchen", "Climate", 88.00, 179.00),
    ("SKU-501", "Executive Leather Planner", "Office Supplies", "Stationery", 14.00, 34.00),
    ("SKU-502", "LaserJet Color Toner Pack", "Office Supplies", "Printing", 62.00, 119.00),
    ("SKU-503", "GlassBoard Magnetic 48x36", "Office Supplies", "Presentation", 74.00, 145.00),
    ("SKU-504", "Bulk Copy Paper 10-Ream", "Office Supplies", "Paper", 26.00, 52.00),
    ("SKU-505", "Dual-Monitor Gas Arm", "Office Supplies", "Mounting", 44.00, 94.00),
]

REGIONS = [
    ("REG-N", "North", "Illinois", "USA", 0.22),
    ("REG-S", "South", "Texas", "USA", 0.21),
    ("REG-E", "East", "New York", "USA", 0.24),
    ("REG-W", "West", "California", "USA", 0.23),
    ("REG-C", "Central", "Colorado", "USA", 0.10),
]


def _format_mixed_date(dt: pd.Timestamp, rng: np.random.Generator, mixed_rate: float) -> str:
    """Format a timestamp cleanly or with mixed regional date representations."""
    p = rng.random()
    if p > mixed_rate:
        return dt.strftime("%Y-%m-%d")
    choice = rng.integers(0, 4)
    if choice == 0:
        return dt.strftime("%d/%m/%Y")
    if choice == 1:
        return dt.strftime("%m-%d-%Y")
    if choice == 2:
        return dt.strftime("%d-%b-%Y")
    return dt.strftime("%Y/%m/%d")


def generate_raw_dataset(output_path: Path | None = None, seed: int | None = None) -> pd.DataFrame:
    """Create a realistic retail & e-commerce CSV with intentional data quality defects."""
    settings = load_settings()
    gen_cfg = settings["data_generation"]
    rng = np.random.default_rng(seed if seed is not None else gen_cfg["random_seed"])

    n_rows = int(gen_cfg["num_base_transactions"])
    start = pd.Timestamp(gen_cfg["start_date"])
    end = pd.Timestamp(gen_cfg["end_date"])
    all_days = pd.date_range(start, end, freq="D")

    # Apply realistic seasonal weights (Q4 Nov-Dec holiday surge + year-over-year growth)
    day_weights = np.ones(len(all_days), dtype=float)
    for idx, d in enumerate(all_days):
        if d.year == 2025:
            day_weights[idx] *= 1.15
        if d.month in (11, 12):
            day_weights[idx] *= 1.45
        elif d.month in (6, 7):
            day_weights[idx] *= 1.12
        elif d.month in (1, 2):
            day_weights[idx] *= 0.85
    day_weights /= day_weights.sum()

    chosen_dates = rng.choice(all_days, size=n_rows, p=day_weights)

    # Skew product selection so Top 10 products clearly emerge
    product_weights = np.array([
        0.095, 0.080, 0.072, 0.068, 0.042, 0.036, 0.030,
        0.070, 0.065, 0.028, 0.022, 0.018,
        0.058, 0.045, 0.025, 0.032,
        0.062, 0.048, 0.020, 0.034,
        0.012, 0.014, 0.009, 0.008, 0.007,
    ])
    product_weights /= product_weights.sum()

    region_probs = [r[4] for r in REGIONS]
    channels = ["E-Commerce", "Retail Store"]
    channel_probs = [0.58, 0.42]
    segments = ["Consumer", "Corporate", "VIP"]
    segment_probs = [0.56, 0.28, 0.16]
    payment_methods = ["Credit Card", "UPI / Digital Wallet", "Debit Card", "Net Banking", "Cash"]
    discounts = [0.0, 5.0, 10.0, 15.0, 20.0]
    discount_probs = [0.45, 0.22, 0.18, 0.10, 0.05]

    rows: list[dict[str, object]] = []
    customer_pool = [f"CUST-{i:04d}" for i in range(1001, 2801)]

    for idx in range(n_rows):
        tx_num = 100001 + idx
        tx_id = f"TXN-{tx_num}"
        dt = pd.Timestamp(chosen_dates[idx])
        prod = PRODUCT_CATALOG[int(rng.choice(len(PRODUCT_CATALOG), p=product_weights))]
        reg = REGIONS[int(rng.choice(len(REGIONS), p=region_probs))]
        channel = str(rng.choice(channels, p=channel_probs))
        segment = str(rng.choice(segments, p=segment_probs))
        pay_method = "Cash" if (channel == "Retail Store" and rng.random() < 0.25) else str(
            rng.choice(payment_methods[:4])
        )
        cust_id = str(rng.choice(customer_pool))

        qty = int(rng.choice([1, 1, 2, 2, 3, 4, 5]))
        if segment == "Corporate" and rng.random() < 0.35:
            qty += int(rng.integers(1, 5))

        unit_price = float(prod[5])
        disc_pct = float(rng.choice(discounts, p=discount_probs))
        status = "Completed"
        if rng.random() < 0.018:
            status = "Cancelled"

        gross = round(qty * unit_price, 2)
        disc_amt = round(gross * (disc_pct / 100.0), 2)
        net_sales = round(gross - disc_amt, 2)

        rows.append({
            "transaction_id": tx_id,
            "line_number": 1,
            "order_date": _format_mixed_date(dt, rng, gen_cfg["anomaly_rates"]["mixed_date_format_rate"]),
            "product_id": prod[0],
            "product_name": prod[1],
            "category": prod[2],
            "sub_category": prod[3],
            "unit_cost": prod[4],
            "unit_price": unit_price,
            "quantity": qty,
            "discount_pct": disc_pct,
            "raw_sales_amount": net_sales,
            "customer_id": cust_id,
            "customer_segment": segment,
            "region_code": reg[0],
            "region": reg[1],
            "state_province": reg[2],
            "country": reg[3],
            "sales_channel": channel,
            "payment_method": pay_method,
            "order_status": status,
        })

    df = pd.DataFrame(rows)
    anomaly_cfg = gen_cfg["anomaly_rates"]

    # 1. Inject legitimate negative return transactions (~3.5% of rows)
    n_returns = int(n_rows * anomaly_cfg["legitimate_return_rate"])
    return_indices = rng.choice(df.index, size=n_returns, replace=False)
    for i in return_indices:
        qty_abs = abs(int(df.at[i, "quantity"]))
        price = float(df.at[i, "unit_price"])
        disc = float(df.at[i, "discount_pct"])
        df.at[i, "quantity"] = -qty_abs
        df.at[i, "order_status"] = "Returned"
        df.at[i, "raw_sales_amount"] = round((-qty_abs * price) * (1.0 - disc / 100.0), 2)

    # 2. Inject corrupted negative sales anomalies (~1.5% of rows, disjoint from returns)
    remaining_idx = df.index.difference(return_indices)
    n_corrupt_neg = int(n_rows * anomaly_cfg["corrupted_negative_rate"])
    corrupt_neg_indices = rng.choice(remaining_idx, size=n_corrupt_neg, replace=False)
    for pos, i in enumerate(corrupt_neg_indices):
        mode = pos % 3
        if mode == 0:
            # Corrupted negative unit price
            df.at[i, "unit_price"] = -abs(float(df.at[i, "unit_price"]))
        elif mode == 1:
            # Positive quantity with unexplained negative raw_sales_amount
            df.at[i, "quantity"] = abs(int(df.at[i, "quantity"]))
            df.at[i, "raw_sales_amount"] = -abs(float(df.at[i, "raw_sales_amount"]))
            df.at[i, "order_status"] = "Completed"
        else:
            # Negative quantity marked Completed instead of Returned
            df.at[i, "quantity"] = -abs(int(df.at[i, "quantity"]))
            df.at[i, "order_status"] = "Completed"

    # 3. Inject invalid date formats (~2.5%)
    remaining_idx = remaining_idx.difference(corrupt_neg_indices)
    n_bad_dates = int(n_rows * anomaly_cfg["invalid_date_rate"])
    bad_date_indices = rng.choice(remaining_idx, size=n_bad_dates, replace=False)
    bad_date_samples = ["N/A", "2025-02-30", "32/13/2024", "TBD", "2099-01-15", ""]
    for pos, i in enumerate(bad_date_indices):
        df.at[i, "order_date"] = bad_date_samples[pos % len(bad_date_samples)]

    # 4. Inject null values (~3.5%: mix of imputable nulls and critical-key nulls)
    remaining_idx = remaining_idx.difference(bad_date_indices)
    n_nulls = int(n_rows * anomaly_cfg["null_rate"])
    null_indices = rng.choice(remaining_idx, size=n_nulls, replace=False)
    for pos, i in enumerate(null_indices):
        bucket = pos % 6
        if bucket == 0:
            df.at[i, "customer_id"] = np.nan
        elif bucket == 1:
            df.at[i, "region"] = np.nan
            df.at[i, "region_code"] = np.nan
        elif bucket == 2:
            df.at[i, "discount_pct"] = np.nan
        elif bucket == 3:
            df.at[i, "customer_segment"] = np.nan
        elif bucket == 4:
            df.at[i, "payment_method"] = np.nan
        else:
            # Critical field null -> must be quarantined
            df.at[i, "unit_price"] = np.nan if pos % 12 == 5 else df.at[i, "unit_price"]
            if pos % 12 != 5:
                df.at[i, "transaction_id"] = np.nan

    # 5. Inject whitespace / casing noise on a few clean strings
    noise_indices = rng.choice(df.index, size=180, replace=False)
    for pos, i in enumerate(noise_indices):
        if pd.notna(df.at[i, "region"]):
            df.at[i, "region"] = f"  {str(df.at[i, 'region']).lower()}  "
        if pos % 2 == 0:
            df.at[i, "sales_channel"] = "e-commerce" if df.at[i, "sales_channel"] == "E-Commerce" else "retail store"

    # 6. Inject exact duplicates and conflicting key duplicates (~2%)
    n_dupes = int(n_rows * anomaly_cfg["duplicate_rate"])
    n_exact = int(n_dupes * 0.75)
    n_key_dupe = n_dupes - n_exact

    exact_dupes = df.sample(n=n_exact, random_state=int(gen_cfg["random_seed"]))
    key_dupes = df.dropna(subset=["transaction_id"]).sample(
        n=n_key_dupe, random_state=int(gen_cfg["random_seed"]) + 1
    ).copy()
    key_dupes["quantity"] = key_dupes["quantity"] + 1

    df_final = pd.concat([df, exact_dupes, key_dupes], ignore_index=True)
    # Shuffle deterministically so anomalies are distributed naturally
    df_final = df_final.sample(frac=1.0, random_state=int(gen_cfg["random_seed"])).reset_index(drop=True)

    target_path = output_path or settings["resolved_paths"]["raw_data"]
    target_path.parent.mkdir(parents=True, exist_ok=True)
    df_final.to_csv(target_path, index=False)
    return df_final


if __name__ == "__main__":
    generated = generate_raw_dataset()
    print(f"Generated raw dataset with {len(generated):,} rows.")

