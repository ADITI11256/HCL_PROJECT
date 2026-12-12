"""Modular data loading, dynamic KPI computation, Plotly figures, and insight generation for Streamlit."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


PROJECT_ROOT = Path(__file__).resolve().parent.parent
KAGGLE_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_sales.csv"
CURATED_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "curated_sales_clean.csv"
KAGGLE_DQ_REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.csv"
KAGGLE_QUARANTINE_PATH = PROJECT_ROOT / "data" / "processed" / "quarantined_records.csv"
CURATED_QUARANTINE_PATH = PROJECT_ROOT / "data" / "quarantine" / "quarantine_records.csv"

SAAS_COLORS = {
    "navy": "#0F172A",
    "primary": "#2563EB",
    "sky": "#0EA5E9",
    "emerald": "#10B981",
    "amber": "#F59E0B",
    "coral": "#EF4444",
    "slate": "#64748B",
    "grid": "#E2E8F0",
    "bg": "#FFFFFF",
}

CATEGORY_PALETTE = [
    "#2563EB",
    "#0EA5E9",
    "#10B981",
    "#F59E0B",
    "#8B5CF6",
    "#EC4899",
    "#64748B",
]


def _classify_kaggle_description(description: str, is_service_fee: bool) -> str:
    """Derive clean retail product categories from Kaggle Online Retail product descriptions."""
    if is_service_fee:
        return "Service & Postage"
    text = str(description).upper()
    if any(k in text for k in ["LIGHT", "LAMP", "CANDLE", "LANTERN", "T-LIGHT", "HOLDER"]):
        return "Lighting & Candles"
    if any(k in text for k in ["MUG", "CUP", "PLATE", "BOWL", "CAKE", "TEA", "KITCHEN", "LUNCH", "BOTTLE", "JAR", "TIN"]):
        return "Kitchen & Dining"
    if any(k in text for k in ["BAG", "POUCH", "PURSE", "UMBRELLA", "BACKPACK", "JUMBO"]):
        return "Bags & Accessories"
    if any(k in text for k in ["CHRISTMAS", "XMAS", "EASTER", "PARTY", "BUNTING", "GARLAND", "RIBBON", "WRAP"]):
        return "Seasonal & Party"
    if any(k in text for k in ["CARD", "NOTEBOOK", "PEN", "PAPER", "STICKER", "BOOK", "CALENDAR"]):
        return "Stationery & Gifts"
    return "Home & Decor"


def discover_available_datasets() -> list[tuple[str, Path]]:
    """Return available cleaned CSV files on disk without fabricating data."""
    found: list[tuple[str, Path]] = []
    if KAGGLE_CLEANED_PATH.exists():
        found.append(("Kaggle Cleaned Retail Sales (cleaned_retail_sales.csv)", KAGGLE_CLEANED_PATH))
    if CURATED_CLEANED_PATH.exists():
        found.append(("Curated Omni-Channel Sales (curated_sales_clean.csv)", CURATED_CLEANED_PATH))
    return found


def load_unified_sales_data(csv_path: Path | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the active cleaned CSV and normalize into a unified analytics schema."""
    target = csv_path
    if target is None:
        available = discover_available_datasets()
        if not available:
            raise FileNotFoundError(
                "No cleaned dataset found in `data/processed/`. "
                "Run `python3 -m src.data_cleaning` (with Kaggle `data/raw/data.csv`) "
                "or `python3 -m src.pipeline_runner --all` first."
            )
        _, target = available[0]

    if not target.exists():
        raise FileNotFoundError(f"Selected dataset does not exist: {target}")

    raw = pd.read_csv(target)
    cols = set(raw.columns)

    # Schema A: Kaggle Online Retail cleaned CSV (src/data_cleaning.py)
    if {"invoice_no", "stock_code", "description", "line_total"}.issubset(cols):
        is_fee = raw["is_service_fee"].astype(str).str.lower().isin(["true", "1", "y"])
        is_ret = raw["is_return"].astype(str).str.lower().isin(["true", "1", "y"])
        df = pd.DataFrame({
            "invoice_no": raw["invoice_no"].astype(str),
            "order_date": pd.to_datetime(raw["invoice_date"], format="%Y-%m-%d", errors="coerce"),
            "year_month": raw["year_month"].astype(str),
            "stock_code": raw["stock_code"].astype(str),
            "product_name": raw["description"].astype(str),
            "category": [
                _classify_kaggle_description(desc, fee)
                for desc, fee in zip(raw["description"], is_fee)
            ],
            "region": raw["region"].astype(str),
            "country": raw["country"].astype(str),
            "sales_channel": np.where(is_fee, "Service / Adjustment", "E-Commerce"),
            "customer_id": raw["customer_id"].astype(str),
            "quantity": pd.to_numeric(raw["quantity"], errors="coerce").fillna(0).astype(int),
            "unit_price": pd.to_numeric(raw["unit_price"], errors="coerce").fillna(0.0).astype(float),
            "net_sales": pd.to_numeric(raw["line_total"], errors="coerce").fillna(0.0).astype(float),
            "gross_sales": pd.to_numeric(raw["line_total"], errors="coerce").fillna(0.0).astype(float),
            "gross_profit": np.nan,
            "is_return": is_ret,
            "is_service_fee": is_fee,
        })
        meta = {
            "source_name": target.name,
            "source_path": str(target),
            "schema_type": "kaggle_online_retail",
            "currency_symbol": "£",
            "has_profit": False,
            "row_count": len(df),
        }
    # Schema B: Curated omni-channel dataset (src/data_cleaner.py)
    elif {"transaction_id", "product_id", "product_name", "net_sales_amount"}.issubset(cols):
        is_ret = raw["is_return"].astype(str).str.upper().isin(["Y", "TRUE", "1"])
        df = pd.DataFrame({
            "invoice_no": raw["transaction_id"].astype(str),
            "order_date": pd.to_datetime(raw["order_date"], format="%Y-%m-%d", errors="coerce"),
            "year_month": raw["year_month"].astype(str),
            "stock_code": raw["product_id"].astype(str),
            "product_name": raw["product_name"].astype(str),
            "category": raw["category"].astype(str),
            "region": raw["region"].astype(str),
            "country": raw["country"].astype(str),
            "sales_channel": raw["sales_channel"].astype(str),
            "customer_id": raw["customer_id"].astype(str),
            "quantity": pd.to_numeric(raw["quantity"], errors="coerce").fillna(0).astype(int),
            "unit_price": pd.to_numeric(raw["unit_price"], errors="coerce").fillna(0.0).astype(float),
            "net_sales": pd.to_numeric(raw["net_sales_amount"], errors="coerce").fillna(0.0).astype(float),
            "gross_sales": pd.to_numeric(raw["gross_amount"], errors="coerce").fillna(0.0).astype(float),
            "gross_profit": pd.to_numeric(raw["gross_profit"], errors="coerce").fillna(0.0).astype(float),
            "is_return": is_ret,
            "is_service_fee": False,
        })
        meta = {
            "source_name": target.name,
            "source_path": str(target),
            "schema_type": "curated_omnichannel",
            "currency_symbol": "$",
            "has_profit": True,
            "row_count": len(df),
        }
    else:
        raise ValueError(f"Unrecognized cleaned CSV schema in {target}. Columns found: {sorted(cols)}")

    df = df.dropna(subset=["order_date"]).sort_values("order_date").reset_index(drop=True)
    return df, meta


def apply_dashboard_filters(
    df: pd.DataFrame,
    start_date: pd.Timestamp | Any,
    end_date: pd.Timestamp | Any,
    regions: list[str],
    categories: list[str],
) -> pd.DataFrame:
    """Filter the unified sales dataframe by date range, regions, and categories."""
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    mask = (
        (df["order_date"] >= start_ts)
        & (df["order_date"] <= end_ts)
        & (df["region"].isin(regions))
        & (df["category"].isin(categories))
    )
    return df.loc[mask].copy()


def calculate_dashboard_kpis(df: pd.DataFrame, has_profit: bool = False) -> dict[str, Any]:
    """Compute working business KPIs directly from the filtered dataset."""
    if df.empty:
        return {
            "total_net_revenue": 0.0,
            "completed_orders": 0,
            "average_order_value": 0.0,
            "net_units_sold": 0,
            "return_rate_pct": 0.0,
            "gross_profit": 0.0,
            "gross_margin_pct": 0.0,
            "return_orders": 0,
            "total_rows": 0,
        }

    completed = df[~df["is_return"]]
    returned = df[df["is_return"]]

    total_net_revenue = float(df["net_sales"].sum())
    completed_revenue = float(completed["net_sales"].sum())
    completed_orders = int(completed["invoice_no"].nunique())
    return_orders = int(returned["invoice_no"].nunique())
    total_orders = int(df["invoice_no"].nunique())

    aov = (completed_revenue / completed_orders) if completed_orders else 0.0
    net_units_sold = int(df["quantity"].sum())
    return_rate_pct = (return_orders / total_orders * 100.0) if total_orders else 0.0

    gross_profit = float(df["gross_profit"].sum()) if has_profit else 0.0
    gross_margin_pct = (gross_profit / total_net_revenue * 100.0) if (has_profit and total_net_revenue) else 0.0

    return {
        "total_net_revenue": round(total_net_revenue, 2),
        "completed_orders": completed_orders,
        "average_order_value": round(aov, 2),
        "net_units_sold": net_units_sold,
        "return_rate_pct": round(return_rate_pct, 2),
        "gross_profit": round(gross_profit, 2),
        "gross_margin_pct": round(gross_margin_pct, 2),
        "return_orders": return_orders,
        "total_rows": int(len(df)),
    }


def get_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly revenue, completed orders, AOV, and MoM growth %."""
    if df.empty:
        return pd.DataFrame(columns=["year_month", "net_sales", "completed_orders", "net_units", "aov", "mom_growth_pct"])

    completed = df[~df["is_return"]]
    base = (
        df.groupby("year_month", as_index=False)
        .agg(net_sales=("net_sales", "sum"), net_units=("quantity", "sum"))
        .sort_values("year_month")
    )
    comp_agg = (
        completed.groupby("year_month", as_index=False)
        .agg(completed_orders=("invoice_no", "nunique"), completed_sales=("net_sales", "sum"))
    )
    merged = base.merge(comp_agg, on="year_month", how="left").fillna({"completed_orders": 0, "completed_sales": 0.0})
    merged["completed_orders"] = merged["completed_orders"].astype(int)
    merged["aov"] = np.where(
        merged["completed_orders"] > 0,
        merged["completed_sales"] / merged["completed_orders"],
        0.0,
    ).round(2)
    merged["net_sales"] = merged["net_sales"].round(2)
    merged["mom_growth_pct"] = (merged["net_sales"].pct_change() * 100.0).round(2)
    return merged


def get_top_products(df: pd.DataFrame, top_n: int = 10, exclude_service_fees: bool = True) -> pd.DataFrame:
    """Return top N products ranked by Net Sales."""
    work = df[~df["is_service_fee"]] if exclude_service_fees else df
    if work.empty:
        return pd.DataFrame(columns=["rank", "stock_code", "product_name", "category", "net_sales", "net_units", "orders", "avg_price"])

    agg = (
        work.groupby(["stock_code", "product_name", "category"], as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            net_units=("quantity", "sum"),
            orders=("invoice_no", "nunique"),
            avg_price=("unit_price", "mean"),
        )
        .sort_values("net_sales", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    agg.insert(0, "rank", np.arange(1, len(agg) + 1))
    agg["net_sales"] = agg["net_sales"].round(2)
    agg["avg_price"] = agg["avg_price"].round(2)
    return agg


def get_regional_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate revenue, orders, AOV, units, and revenue share by region."""
    if df.empty:
        return pd.DataFrame(columns=["region", "net_sales", "completed_orders", "net_units", "aov", "share_pct", "return_rate_pct"])

    total_rev = float(df["net_sales"].sum())
    rows: list[dict[str, Any]] = []
    for region_name, grp in df.groupby("region"):
        comp = grp[~grp["is_return"]]
        ret = grp[grp["is_return"]]
        comp_orders = int(comp["invoice_no"].nunique())
        ret_orders = int(ret["invoice_no"].nunique())
        tot_orders = int(grp["invoice_no"].nunique())
        net_sales = float(grp["net_sales"].sum())
        comp_sales = float(comp["net_sales"].sum())

        rows.append({
            "region": region_name,
            "net_sales": round(net_sales, 2),
            "completed_orders": comp_orders,
            "net_units": int(grp["quantity"].sum()),
            "aov": round((comp_sales / comp_orders) if comp_orders else 0.0, 2),
            "share_pct": round((net_sales / total_rev * 100.0) if total_rev else 0.0, 2),
            "return_rate_pct": round((ret_orders / tot_orders * 100.0) if tot_orders else 0.0, 2),
        })

    return pd.DataFrame(rows).sort_values("net_sales", ascending=False).reset_index(drop=True)


def get_category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate revenue, units, and share by category."""
    if df.empty:
        return pd.DataFrame(columns=["category", "net_sales", "net_units", "orders", "share_pct"])

    total_rev = float(df["net_sales"].sum())
    cat_df = (
        df.groupby("category", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            net_units=("quantity", "sum"),
            orders=("invoice_no", "nunique"),
        )
        .sort_values("net_sales", ascending=False)
        .reset_index(drop=True)
    )
    cat_df["net_sales"] = cat_df["net_sales"].round(2)
    cat_df["share_pct"] = np.where(total_rev != 0, (cat_df["net_sales"] / total_rev * 100.0), 0.0).round(2)
    return cat_df


def load_data_quality_artifacts(schema_type: str) -> dict[str, Any]:
    """Load real data quality report & quarantine details from disk without fabricating counts."""
    dq_df = pd.DataFrame()
    quar_df = pd.DataFrame()
    source_note = ""

    if schema_type == "kaggle_online_retail" and KAGGLE_DQ_REPORT_PATH.exists():
        candidate = pd.read_csv(KAGGLE_DQ_REPORT_PATH)
        if not candidate.empty:
            dq_df = candidate
            source_note = str(KAGGLE_DQ_REPORT_PATH)
        if KAGGLE_QUARANTINE_PATH.exists():
            quar_df = pd.read_csv(KAGGLE_QUARANTINE_PATH)
    elif CURATED_QUARANTINE_PATH.exists():
        quar_df = pd.read_csv(CURATED_QUARANTINE_PATH)
        source_note = str(CURATED_QUARANTINE_PATH)
        if not quar_df.empty and "dq_issue_type" in quar_df.columns:
            counts = quar_df["dq_issue_type"].value_counts().reset_index()
            counts.columns = ["metric_name", "record_count"]
            counts["stage"] = "QUARANTINE_AUDIT"
            counts["action_taken"] = "Quarantined / Excluded"
            dq_df = counts

    return {
        "dq_report_df": dq_df,
        "quarantine_df": quar_df,
        "source_note": source_note,
    }


def generate_dynamic_insights(df: pd.DataFrame, currency: str = "$") -> list[dict[str, str]]:
    """Compute actual data-driven insights from the currently filtered dataset."""
    if df.empty:
        return [{"title": "No Matching Transactions", "detail": "Adjust sidebar filters to compute insights."}]

    kpis = calculate_dashboard_kpis(df)
    monthly = get_monthly_trends(df)
    top_prods = get_top_products(df, top_n=10)
    regions = get_regional_performance(df)
    cats = get_category_performance(df)

    insights: list[dict[str, str]] = []

    if not top_prods.empty:
        leader = top_prods.iloc[0]
        top10_sum = float(top_prods["net_sales"].sum())
        top10_share = (top10_sum / kpis["total_net_revenue"] * 100.0) if kpis["total_net_revenue"] else 0.0
        insights.append({
            "title": "Top Product & Revenue Concentration",
            "detail": (
                f"**{leader['product_name']}** (`{leader['stock_code']}`) is the #1 revenue driver at "
                f"**{currency}{leader['net_sales']:,.2f}** ({int(leader['net_units']):,} net units). "
                f"The Top 10 products collectively account for **{top10_share:.1f}%** "
                f"({currency}{top10_sum:,.2f}) of filtered net revenue."
            ),
        })

    if not monthly.empty:
        peak = monthly.loc[monthly["net_sales"].idxmax()]
        trough = monthly.loc[monthly["net_sales"].idxmin()]
        latest = monthly.iloc[-1]
        mom_str = (
            f"with **{latest['mom_growth_pct']:+.2f}%** MoM change"
            if pd.notna(latest["mom_growth_pct"])
            else "(single-month selection)"
        )
        insights.append({
            "title": "Seasonality & Monthly Momentum",
            "detail": (
                f"Peak revenue occurred in **{peak['year_month']}** (**{currency}{peak['net_sales']:,.2f}**), "
                f"while the lowest month was **{trough['year_month']}** (**{currency}{trough['net_sales']:,.2f}**). "
                f"The latest active month (**{latest['year_month']}**) recorded **{currency}{latest['net_sales']:,.2f}** {mom_str}."
            ),
        })

    if not regions.empty:
        top_reg = regions.iloc[0]
        low_reg = regions.iloc[-1]
        insights.append({
            "title": "Regional Market Distribution",
            "detail": (
                f"**{top_reg['region']}** leads all regions with **{currency}{top_reg['net_sales']:,.2f}** "
                f"(**{top_reg['share_pct']:.1f}%** share, AOV **{currency}{top_reg['aov']:,.2f}**). "
                f"Lowest volume region in view is **{low_reg['region']}** at **{currency}{low_reg['net_sales']:,.2f}** "
                f"(**{low_reg['share_pct']:.1f}%** share)."
            ),
        })

    if not cats.empty:
        top_cat = cats.iloc[0]
        insights.append({
            "title": "Category Leadership & Return Profile",
            "detail": (
                f"**{top_cat['category']}** is the top category generating **{currency}{top_cat['net_sales']:,.2f}** "
                f"(**{top_cat['share_pct']:.1f}%** of total revenue). Across the filtered scope, the overall "
                f"return/cancellation rate stands at **{kpis['return_rate_pct']:.2f}%** across "
                f"**{kpis['return_orders']:,}** return transactions."
            ),
        })

    return insights


def _style_plotly(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=16, r=16, t=44, b=16),
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color=SAAS_COLORS["navy"], size=12),
        title_font=dict(size=15, color=SAAS_COLORS["navy"]),
        paper_bgcolor=SAAS_COLORS["bg"],
        plot_bgcolor=SAAS_COLORS["bg"],
        hovermode="x unified" if len(fig.data) > 0 else "closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor=SAAS_COLORS["grid"])
    fig.update_yaxes(gridcolor=SAAS_COLORS["grid"], zerolinecolor=SAAS_COLORS["grid"])
    return fig


def build_monthly_trend_chart(monthly_df: pd.DataFrame, currency: str = "$") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["net_sales"],
            name="Net Revenue",
            mode="lines+markers",
            line=dict(color=SAAS_COLORS["primary"], width=3),
            marker=dict(size=7, color=SAAS_COLORS["primary"]),
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.08)",
            hovertemplate=f"Month: %{{x}}<br>Net Sales: {currency}%{{y:,.2f}}<extra></extra>",
        )
    )
    fig.update_layout(title="Monthly Net Sales Trend", yaxis_title=f"Net Revenue ({currency})", xaxis_title="Year-Month")
    return _style_plotly(fig, height=370)


def build_monthly_orders_aov_chart(monthly_df: pd.DataFrame, currency: str = "$") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=monthly_df["year_month"],
            y=monthly_df["completed_orders"],
            name="Completed Orders",
            marker_color=SAAS_COLORS["sky"],
            opacity=0.85,
            yaxis="y",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["aov"],
            name=f"AOV ({currency})",
            mode="lines+markers",
            line=dict(color=SAAS_COLORS["amber"], width=2.5),
            yaxis="y2",
        )
    )
    fig.update_layout(
        title="Monthly Completed Orders vs. Average Order Value",
        yaxis=dict(title="Completed Orders"),
        yaxis2=dict(title=f"AOV ({currency})", overlaying="y", side="right", showgrid=False),
        xaxis_title="Year-Month",
    )
    return _style_plotly(fig, height=370)


def build_top_products_chart(top_df: pd.DataFrame, currency: str = "$") -> go.Figure:
    plot_df = top_df.iloc[::-1].copy()
    plot_df["short_name"] = plot_df["product_name"].str.slice(0, 36)
    fig = px.bar(
        plot_df,
        x="net_sales",
        y="short_name",
        orientation="h",
        color="category",
        color_discrete_sequence=CATEGORY_PALETTE,
        text=plot_df["net_sales"].map(lambda v: f"{currency}{v:,.0f}"),
        title="Top 10 Merchandise Products by Net Sales",
        hover_data={"product_name": True, "stock_code": True, "net_units": True, "short_name": False},
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        xaxis_title=f"Net Sales ({currency})",
        yaxis_title="",
        hovermode="closest",
    )
    return _style_plotly(fig, height=420)


def build_regional_bar_chart(reg_df: pd.DataFrame, currency: str = "$") -> go.Figure:
    fig = px.bar(
        reg_df,
        x="region",
        y="net_sales",
        color="net_sales",
        color_continuous_scale=["#93C5FD", "#2563EB", "#0F172A"],
        text=reg_df["net_sales"].map(lambda v: f"{currency}{v:,.0f}"),
        title="Net Sales by Region",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Region",
        yaxis_title=f"Net Sales ({currency})",
        hovermode="closest",
    )
    return _style_plotly(fig, height=370)


def build_regional_share_donut(reg_df: pd.DataFrame) -> go.Figure:
    fig = px.pie(
        reg_df,
        names="region",
        values="net_sales",
        hole=0.55,
        color_discrete_sequence=CATEGORY_PALETTE,
        title="Regional Revenue Share (%)",
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(hovermode="closest")
    return _style_plotly(fig, height=370)


def build_category_bar_chart(cat_df: pd.DataFrame, currency: str = "$") -> go.Figure:
    fig = px.bar(
        cat_df,
        x="category",
        y="net_sales",
        color="category",
        color_discrete_sequence=CATEGORY_PALETTE,
        text=cat_df["share_pct"].map(lambda p: f"{p:.1f}%"),
        title="Net Sales & Revenue Share by Category",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        showlegend=False,
        xaxis_title="Category",
        yaxis_title=f"Net Sales ({currency})",
        hovermode="closest",
    )
    return _style_plotly(fig, height=360)

