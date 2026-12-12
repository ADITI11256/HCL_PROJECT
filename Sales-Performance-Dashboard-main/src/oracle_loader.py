"""Oracle SQL loader with automatic SQLite simulation fallback for local Mac/CI verification."""

from __future__ import annotations

from contextlib import closing
import sqlite3
from pathlib import Path
from typing import Any
import pandas as pd

from src.config_loader import load_db_env, load_settings


SQLITE_DDL = """
DROP VIEW IF EXISTS VW_KPI_SUMMARY;
DROP TABLE IF EXISTS FACT_SALES;
DROP TABLE IF EXISTS DIM_DATE;
DROP TABLE IF EXISTS DIM_PRODUCT;
DROP TABLE IF EXISTS DIM_CUSTOMER;
DROP TABLE IF EXISTS DIM_REGION;
DROP TABLE IF EXISTS DQ_AUDIT_LOG;

CREATE TABLE DIM_DATE (
    date_key INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL UNIQUE,
    year_num INTEGER NOT NULL,
    quarter_num INTEGER NOT NULL,
    month_num INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    year_month TEXT NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekend TEXT NOT NULL
);

CREATE TABLE DIM_PRODUCT (
    product_key INTEGER PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    sub_category TEXT NOT NULL,
    unit_cost REAL NOT NULL,
    list_price REAL NOT NULL
);

CREATE TABLE DIM_CUSTOMER (
    customer_key INTEGER PRIMARY KEY,
    customer_id TEXT NOT NULL UNIQUE,
    customer_segment TEXT NOT NULL,
    acquisition_channel TEXT NOT NULL
);

CREATE TABLE DIM_REGION (
    region_key INTEGER PRIMARY KEY,
    region_code TEXT NOT NULL UNIQUE,
    region_name TEXT NOT NULL,
    state_province TEXT NOT NULL,
    country TEXT NOT NULL
);

CREATE TABLE FACT_SALES (
    sales_key INTEGER PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    line_number INTEGER NOT NULL,
    date_key INTEGER NOT NULL REFERENCES DIM_DATE(date_key),
    product_key INTEGER NOT NULL REFERENCES DIM_PRODUCT(product_key),
    customer_key INTEGER NOT NULL REFERENCES DIM_CUSTOMER(customer_key),
    region_key INTEGER NOT NULL REFERENCES DIM_REGION(region_key),
    sales_channel TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    order_status TEXT NOT NULL,
    is_return TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    discount_pct REAL NOT NULL,
    gross_amount REAL NOT NULL,
    discount_amount REAL NOT NULL,
    net_sales_amount REAL NOT NULL,
    cost_amount REAL NOT NULL,
    gross_profit REAL NOT NULL,
    UNIQUE(transaction_id, line_number)
);

CREATE TABLE DQ_AUDIT_LOG (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL UNIQUE,
    raw_row_count INTEGER NOT NULL,
    clean_row_count INTEGER NOT NULL,
    quarantine_row_count INTEGER NOT NULL,
    null_fixed_count INTEGER NOT NULL,
    duplicate_removed_count INTEGER NOT NULL,
    invalid_date_count INTEGER NOT NULL,
    negative_anomaly_count INTEGER NOT NULL,
    negative_return_count INTEGER NOT NULL,
    total_net_sales REAL NOT NULL
);

CREATE VIEW VW_KPI_SUMMARY AS
SELECT
    ROUND(SUM(net_sales_amount), 2) AS total_net_sales,
    ROUND(SUM(gross_amount), 2)     AS total_gross_sales,
    ROUND(SUM(gross_profit), 2)     AS total_gross_profit,
    ROUND(SUM(gross_profit) / NULLIF(SUM(net_sales_amount), 0) * 100.0, 2) AS gross_margin_pct,
    COUNT(DISTINCT CASE WHEN is_return = 'N' THEN transaction_id END) AS total_completed_orders,
    ROUND(
        SUM(CASE WHEN is_return = 'N' THEN net_sales_amount ELSE 0 END)
        / NULLIF(COUNT(DISTINCT CASE WHEN is_return = 'N' THEN transaction_id END), 0),
        2
    ) AS average_order_value,
    SUM(quantity) AS total_net_units_sold,
    ROUND(
        COUNT(DISTINCT CASE WHEN is_return = 'Y' THEN transaction_id END) * 100.0
        / NULLIF(COUNT(DISTINCT transaction_id), 0),
        2
    ) AS return_rate_pct,
    COUNT(*) AS total_fact_rows
FROM FACT_SALES;
"""


def _read_star_csvs(processed_dir: Path) -> dict[str, pd.DataFrame]:
    return {
        "DIM_DATE": pd.read_csv(processed_dir / "dim_date.csv"),
        "DIM_PRODUCT": pd.read_csv(processed_dir / "dim_product.csv"),
        "DIM_CUSTOMER": pd.read_csv(processed_dir / "dim_customer.csv"),
        "DIM_REGION": pd.read_csv(processed_dir / "dim_region.csv"),
        "FACT_SALES": pd.read_csv(processed_dir / "fact_sales.csv"),
    }


def _execute_oracle_sql_statements(cursor: Any, sql_text: str) -> None:
    """Execute DDL/View scripts containing '/' PL/SQL blocks or ';' SQL statements."""
    # Split PL/SQL blocks first on standalone '/' lines, otherwise split on ';'
    if "\n/\n" in sql_text or sql_text.strip().endswith("/"):
        blocks = [b.strip() for b in sql_text.split("\n/") if b.strip()]
        for block in blocks:
            if block.upper().startswith("BEGIN"):
                cursor.execute(block)
            else:
                for stmt in block.split(";"):
                    s = stmt.strip()
                    if s and not s.startswith("--"):
                        cursor.execute(s)
    else:
        for stmt in sql_text.split(";"):
            s = stmt.strip()
            if s and not s.startswith("--"):
                cursor.execute(s)


def load_warehouse(
    processed_dir: Path | None = None,
    audit_metrics: dict[str, Any] | None = None,
    batch_id: str = "BATCH-001",
) -> dict[str, Any]:
    """Load Star Schema into live Oracle DB if configured, else SQLite simulation DB."""
    settings = load_settings()
    paths = settings["resolved_paths"]
    proc_dir = processed_dir or paths["processed_dir"]
    db_env = load_db_env()
    tables = _read_star_csvs(proc_dir)

    mode = db_env.get("DB_MODE", "auto").lower()
    use_oracle = (
        mode in {"oracle", "auto"}
        and bool(db_env.get("ORACLE_USER"))
        and bool(db_env.get("ORACLE_PASSWORD"))
        and bool(db_env.get("ORACLE_DSN"))
    )

    if use_oracle:
        try:
            import oracledb  # type: ignore

            conn = oracledb.connect(
                user=db_env["ORACLE_USER"],
                password=db_env["ORACLE_PASSWORD"],
                dsn=db_env["ORACLE_DSN"],
            )
            cur = conn.cursor()
            ddl_sql = (settings["project_root"] / "oracle_sql" / "01_ddl_star_schema.sql").read_text(encoding="utf-8")
            views_sql = (settings["project_root"] / "oracle_sql" / "03_analytical_views.sql").read_text(encoding="utf-8")

            _execute_oracle_sql_statements(cur, ddl_sql)

            # Bulk insert dimensions then fact_sales
            load_order = [
                ("DIM_DATE", "INSERT INTO DIM_DATE (date_key, full_date, year_num, quarter_num, month_num, month_name, year_month, day_of_week, is_weekend) VALUES (:1, TO_DATE(:2, 'YYYY-MM-DD'), :3, :4, :5, :6, :7, :8, :9)"),
                ("DIM_PRODUCT", "INSERT INTO DIM_PRODUCT (product_key, product_id, product_name, category, sub_category, unit_cost, list_price) VALUES (:1, :2, :3, :4, :5, :6, :7)"),
                ("DIM_CUSTOMER", "INSERT INTO DIM_CUSTOMER (customer_key, customer_id, customer_segment, acquisition_channel) VALUES (:1, :2, :3, :4)"),
                ("DIM_REGION", "INSERT INTO DIM_REGION (region_key, region_code, region_name, state_province, country) VALUES (:1, :2, :3, :4, :5)"),
                ("FACT_SALES", "INSERT INTO FACT_SALES (sales_key, transaction_id, line_number, date_key, product_key, customer_key, region_key, sales_channel, payment_method, order_status, is_return, quantity, unit_price, discount_pct, gross_amount, discount_amount, net_sales_amount, cost_amount, gross_profit) VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10, :11, :12, :13, :14, :15, :16, :17, :18, :19)"),
            ]
            for tbl_name, insert_sql in load_order:
                rows = [tuple(r) for r in tables[tbl_name].itertuples(index=False, name=None)]
                cur.executemany(insert_sql, rows)

            _execute_oracle_sql_statements(cur, views_sql)

            if audit_metrics:
                total_net = round(float(tables["FACT_SALES"]["net_sales_amount"].sum()), 2)
                cur.execute(
                    """INSERT INTO DQ_AUDIT_LOG (
                        batch_id, raw_row_count, clean_row_count, quarantine_row_count,
                        null_fixed_count, duplicate_removed_count, invalid_date_count,
                        negative_anomaly_count, negative_return_count, total_net_sales
                    ) VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10)""",
                    (
                        batch_id,
                        audit_metrics["raw_row_count"],
                        audit_metrics["clean_row_count"],
                        audit_metrics["quarantine_row_count"],
                        audit_metrics["null_fixed_count"],
                        audit_metrics["duplicate_removed_count"],
                        audit_metrics["invalid_date_count"],
                        audit_metrics["negative_anomaly_count"],
                        audit_metrics["negative_return_count"],
                        total_net,
                    ),
                )

            conn.commit()
            cur.execute("SELECT total_net_sales, total_gross_sales, total_gross_profit, gross_margin_pct, total_completed_orders, average_order_value, total_net_units_sold, return_rate_pct, total_fact_rows FROM VW_KPI_SUMMARY")
            kpi_row = cur.fetchone()
            cur.close()
            conn.close()
            return {
                "engine": "ORACLE_SQL",
                "summary": {
                    "total_net_sales": float(kpi_row[0]),
                    "total_gross_sales": float(kpi_row[1]),
                    "total_gross_profit": float(kpi_row[2]),
                    "gross_margin_pct": float(kpi_row[3]),
                    "total_completed_orders": int(kpi_row[4]),
                    "average_order_value": float(kpi_row[5]),
                    "total_net_units_sold": int(kpi_row[6]),
                    "return_rate_pct": float(kpi_row[7]),
                    "total_rows": int(kpi_row[8]),
                },
            }
        except Exception as exc:
            if mode == "oracle":
                raise RuntimeError(f"Oracle DB load failed in strict oracle mode: {exc}") from exc

    # Local SQLite fallback simulating Oracle Star Schema + VW_KPI_SUMMARY
    sqlite_path = paths["local_db_fallback"]
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(sqlite_path)) as conn:
        conn.executescript(SQLITE_DDL)
        for tbl_name in ["DIM_DATE", "DIM_PRODUCT", "DIM_CUSTOMER", "DIM_REGION", "FACT_SALES"]:
            tables[tbl_name].to_sql(tbl_name, conn, if_exists="append", index=False)

        if audit_metrics:
            total_net = round(float(tables["FACT_SALES"]["net_sales_amount"].sum()), 2)
            conn.execute(
                """INSERT INTO DQ_AUDIT_LOG (
                    batch_id, raw_row_count, clean_row_count, quarantine_row_count,
                    null_fixed_count, duplicate_removed_count, invalid_date_count,
                    negative_anomaly_count, negative_return_count, total_net_sales
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    batch_id,
                    audit_metrics["raw_row_count"],
                    audit_metrics["clean_row_count"],
                    audit_metrics["quarantine_row_count"],
                    audit_metrics["null_fixed_count"],
                    audit_metrics["duplicate_removed_count"],
                    audit_metrics["invalid_date_count"],
                    audit_metrics["negative_anomaly_count"],
                    audit_metrics["negative_return_count"],
                    total_net,
                ),
            )

        conn.commit()
        summary_df = pd.read_sql_query("SELECT * FROM VW_KPI_SUMMARY", conn)
        row = summary_df.iloc[0]
        return {
            "engine": "ORACLE_SIMULATED_SQLITE",
            "db_path": str(sqlite_path),
            "summary": {
                "total_net_sales": float(row["total_net_sales"]),
                "total_gross_sales": float(row["total_gross_sales"]),
                "total_gross_profit": float(row["total_gross_profit"]),
                "gross_margin_pct": float(row["gross_margin_pct"]),
                "total_completed_orders": int(row["total_completed_orders"]),
                "average_order_value": float(row["average_order_value"]),
                "total_net_units_sold": int(row["total_net_units_sold"]),
                "return_rate_pct": float(row["return_rate_pct"]),
                "total_rows": int(row["total_fact_rows"]),
            },
        }
