"""Modern SaaS-style Sales Performance Dashboard using Streamlit, Pandas, and Plotly."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.dashboard_analytics import (
    apply_dashboard_filters,
    build_category_bar_chart,
    build_monthly_orders_aov_chart,
    build_monthly_trend_chart,
    build_regional_bar_chart,
    build_regional_share_donut,
    build_top_products_chart,
    calculate_dashboard_kpis,
    discover_available_datasets,
    generate_dynamic_insights,
    get_category_performance,
    get_monthly_trends,
    get_regional_performance,
    get_top_products,
    load_data_quality_artifacts,
    load_unified_sales_data,
)


PAGES = [
    "Dashboard Overview",
    "Sales Trends",
    "Product Performance",
    "Regional Performance",
    "Data Quality Report",
    "Business Insights",
]


def inject_saas_styles() -> None:
    """Apply clean SaaS-style typography, cards, spacing, and subtle borders."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F8FAFC;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: #0F172A;
        }
        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        .saas-header {
            background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
            color: #FFFFFF;
            padding: 1.25rem 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
        }
        .saas-header h1 {
            margin: 0;
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #FFFFFF;
        }
        .saas-header p {
            margin: 0.35rem 0 0 0;
            font-size: 0.9rem;
            color: #CBD5E1;
        }
        .kpi-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 3px solid #2563EB;
            border-radius: 10px;
            padding: 1rem 1.1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            height: 100%;
        }
        .kpi-card.emerald { border-top-color: #10B981; }
        .kpi-card.sky     { border-top-color: #0EA5E9; }
        .kpi-card.amber   { border-top-color: #F59E0B; }
        .kpi-card.coral   { border-top-color: #EF4444; }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.5rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
            margin-top: 0.3rem;
        }
        .insight-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #2563EB;
            border-radius: 10px;
            padding: 1rem 1.25rem;
            margin-bottom: 0.85rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }
        .insight-title {
            font-size: 0.98rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.3rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_strip(kpis: dict, currency: str, has_profit: bool) -> None:
    """Render 5 core SaaS KPI cards dynamically calculated from filtered data."""
    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        sub = (
            f"Gross Margin: {kpis['gross_margin_pct']:.2f}%"
            if has_profit
            else f"{kpis['total_rows']:,} line items"
        )
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Total Net Revenue</div>
                <div class="kpi-value">{currency}{kpis['total_net_revenue']:,.2f}</div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""
            <div class="kpi-card emerald">
                <div class="kpi-label">Completed Orders</div>
                <div class="kpi-value">{kpis['completed_orders']:,}</div>
                <div class="kpi-sub">Distinct non-return invoices</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c3:
        st.markdown(
            f"""
            <div class="kpi-card sky">
                <div class="kpi-label">Average Order Value</div>
                <div class="kpi-value">{currency}{kpis['average_order_value']:,.2f}</div>
                <div class="kpi-sub">Net sales per completed order</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c4:
        st.markdown(
            f"""
            <div class="kpi-card amber">
                <div class="kpi-label">Net Units Sold</div>
                <div class="kpi-value">{kpis['net_units_sold']:,}</div>
                <div class="kpi-sub">Units sold less returns</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c5:
        st.markdown(
            f"""
            <div class="kpi-card coral">
                <div class="kpi-label">Return Rate</div>
                <div class="kpi-value">{kpis['return_rate_pct']:.2f}%</div>
                <div class="kpi-sub">{kpis['return_orders']:,} return transactions</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


@st.cache_data(show_spinner=False)
def cached_load_dataset(path_str: str):
    return load_unified_sales_data(Path(path_str))


def render_page_overview(filtered: pd.DataFrame, meta: dict) -> None:
    cur = meta["currency_symbol"]
    kpis = calculate_dashboard_kpis(filtered, has_profit=meta["has_profit"])
    render_kpi_strip(kpis, cur, meta["has_profit"])
    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    monthly_df = get_monthly_trends(filtered)
    top_df = get_top_products(filtered, top_n=10)
    reg_df = get_regional_performance(filtered)
    cat_df = get_category_performance(filtered)

    col1, col2 = st.columns((1.15, 1))
    with col1:
        st.plotly_chart(build_monthly_trend_chart(monthly_df, cur), width="stretch")
    with col2:
        st.plotly_chart(build_regional_bar_chart(reg_df, cur), width="stretch")

    col3, col4 = st.columns((1.25, 1))
    with col3:
        st.plotly_chart(build_top_products_chart(top_df, cur), width="stretch")
    with col4:
        st.plotly_chart(build_category_bar_chart(cat_df, cur), width="stretch")

    st.subheader("Filtered Transactions Preview")
    st.dataframe(filtered.head(100), width="stretch", hide_index=True)


def render_page_sales_trends(filtered: pd.DataFrame, meta: dict) -> None:
    cur = meta["currency_symbol"]
    kpis = calculate_dashboard_kpis(filtered, has_profit=meta["has_profit"])
    render_kpi_strip(kpis, cur, meta["has_profit"])
    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    monthly_df = get_monthly_trends(filtered)
    st.plotly_chart(build_monthly_trend_chart(monthly_df, cur), width="stretch")
    st.plotly_chart(build_monthly_orders_aov_chart(monthly_df, cur), width="stretch")

    col_h, col_dl = st.columns((3, 1))
    with col_h:
        st.subheader("Monthly Sales & MoM Growth Table")
    with col_dl:
        st.download_button(
            "Download Monthly CSV",
            data=monthly_df.to_csv(index=False).encode("utf-8"),
            file_name="monthly_sales_trends.csv",
            mime="text/csv",
            width="stretch",
        )

    display_df = monthly_df.copy()
    display_df["net_sales"] = display_df["net_sales"].map(lambda v: f"{cur}{v:,.2f}")
    display_df["aov"] = display_df["aov"].map(lambda v: f"{cur}{v:,.2f}")
    display_df["mom_growth_pct"] = display_df["mom_growth_pct"].map(
        lambda v: f"{v:+.2f}%" if pd.notna(v) else "—"
    )
    st.dataframe(display_df, width="stretch", hide_index=True)


def render_page_products(filtered: pd.DataFrame, meta: dict) -> None:
    cur = meta["currency_symbol"]
    top_n = st.slider("Number of Top Products to Display", min_value=5, max_value=25, value=10, step=5, key="top_n_slider")
    exclude_fees = st.checkbox("Exclude non-merchandise service/postage codes", value=True, key="exclude_fees_chk")

    top_df = get_top_products(filtered, top_n=top_n, exclude_service_fees=exclude_fees)
    cat_df = get_category_performance(filtered)

    if top_df.empty:
        st.warning("No products match the current filter criteria.")
        return

    col1, col2 = st.columns((1.35, 1))
    with col1:
        st.plotly_chart(build_top_products_chart(top_df, cur), width="stretch")
    with col2:
        st.plotly_chart(build_category_bar_chart(cat_df, cur), width="stretch")

    col_h, col_dl = st.columns((3, 1))
    with col_h:
        st.subheader(f"Top {len(top_df)} Products Ranking Table")
    with col_dl:
        st.download_button(
            "Download Top Products CSV",
            data=top_df.to_csv(index=False).encode("utf-8"),
            file_name="top_products_performance.csv",
            mime="text/csv",
            width="stretch",
        )

    disp = top_df.copy()
    disp["net_sales"] = disp["net_sales"].map(lambda v: f"{cur}{v:,.2f}")
    disp["avg_price"] = disp["avg_price"].map(lambda v: f"{cur}{v:,.2f}")
    st.dataframe(disp, width="stretch", hide_index=True)


def render_page_regions(filtered: pd.DataFrame, meta: dict) -> None:
    cur = meta["currency_symbol"]
    reg_df = get_regional_performance(filtered)

    col1, col2 = st.columns((1.2, 1))
    with col1:
        st.plotly_chart(build_regional_bar_chart(reg_df, cur), width="stretch")
    with col2:
        st.plotly_chart(build_regional_share_donut(reg_df), width="stretch")

    country_df = (
        filtered.groupby(["region", "country"], as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            orders=("invoice_no", "nunique"),
            units=("quantity", "sum"),
        )
        .sort_values("net_sales", ascending=False)
        .head(15)
    )
    country_df["net_sales"] = country_df["net_sales"].round(2)

    col_h, col_dl = st.columns((3, 1))
    with col_h:
        st.subheader("Regional Performance Summary")
    with col_dl:
        st.download_button(
            "Download Regional CSV",
            data=reg_df.to_csv(index=False).encode("utf-8"),
            file_name="regional_performance.csv",
            mime="text/csv",
            width="stretch",
        )

    disp_reg = reg_df.copy()
    disp_reg["net_sales"] = disp_reg["net_sales"].map(lambda v: f"{cur}{v:,.2f}")
    disp_reg["aov"] = disp_reg["aov"].map(lambda v: f"{cur}{v:,.2f}")
    disp_reg["share_pct"] = disp_reg["share_pct"].map(lambda v: f"{v:.2f}%")
    disp_reg["return_rate_pct"] = disp_reg["return_rate_pct"].map(lambda v: f"{v:.2f}%")
    st.dataframe(disp_reg, width="stretch", hide_index=True)

    st.subheader("Top Markets by Country")
    st.dataframe(country_df, width="stretch", hide_index=True)


def render_page_data_quality(filtered: pd.DataFrame, full_df: pd.DataFrame, meta: dict) -> None:
    dq_artifacts = load_data_quality_artifacts(meta["schema_type"])
    dq_df = dq_artifacts["dq_report_df"]
    quar_df = dq_artifacts["quarantine_df"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Clean Dataset Rows", f"{len(full_df):,}")
    c2.metric("Filtered View Rows", f"{len(filtered):,}")
    c3.metric("Quarantined Rows", f"{len(quar_df):,}" if not quar_df.empty else "0")
    c4.metric("Valid Returns Retained", f"{int(full_df['is_return'].sum()):,}")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    if not dq_df.empty:
        col_h, col_dl = st.columns((3, 1))
        with col_h:
            st.subheader("Data Quality Audit Log")
            if dq_artifacts["source_note"]:
                st.caption(f"Source: `{dq_artifacts['source_note']}`")
        with col_dl:
            st.download_button(
                "Download DQ Report CSV",
                data=dq_df.to_csv(index=False).encode("utf-8"),
                file_name="data_quality_summary.csv",
                mime="text/csv",
                width="stretch",
            )

        st.dataframe(dq_df, width="stretch", hide_index=True)

        if {"metric_name", "record_count"}.issubset(dq_df.columns):
            chart_df = dq_df[dq_df["record_count"] > 0].copy()
            if not chart_df.empty:
                fig = px.bar(
                    chart_df,
                    x="metric_name",
                    y="record_count",
                    color="stage" if "stage" in chart_df.columns else None,
                    title="Data Quality Audit Breakdown",
                    template="plotly_white",
                )
                fig.update_layout(height=360, xaxis_tickangle=-30, xaxis_title="", yaxis_title="Record Count")
                st.plotly_chart(fig, width="stretch")
    else:
        st.info("No external Data Quality log found for the active dataset yet.")

    if not quar_df.empty:
        st.subheader("Quarantined Records Sample (First 50)")
        st.dataframe(quar_df.head(50), width="stretch", hide_index=True)

    recon_path = PROJECT_ROOT / "reports" / "reconciliation_report.csv"
    if recon_path.exists():
        st.subheader("Cross-Platform 3-Way Reconciliation (CSV vs. Oracle SQL vs. Power BI)")
        recon_df = pd.read_csv(recon_path)
        st.dataframe(recon_df, width="stretch", hide_index=True)


def render_page_insights(filtered: pd.DataFrame, meta: dict) -> None:
    cur = meta["currency_symbol"]
    kpis = calculate_dashboard_kpis(filtered, has_profit=meta["has_profit"])
    render_kpi_strip(kpis, cur, meta["has_profit"])
    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    st.subheader("Automated Dataset Insights (Calculated Live from Filtered Data)")
    insights = generate_dynamic_insights(filtered, currency=cur)
    for item in insights:
        st.markdown(
            f"""
            <div class="insight-card">
                <div class="insight-title">{item['title']}</div>
                <div>{item['detail']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    insights_df = pd.DataFrame(insights)
    st.download_button(
        "Export Insights Summary CSV",
        data=insights_df.to_csv(index=False).encode("utf-8"),
        file_name="calculated_business_insights.csv",
        mime="text/csv",
    )


def main() -> None:
    st.set_page_config(
        page_title="Sales Performance Dashboard | Retail Analytics",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_saas_styles()

    available = discover_available_datasets()
    if not available:
        st.error(
            "No cleaned sales CSV was found in `data/processed/`. "
            "Place Kaggle's `data.csv` in `data/raw/data.csv` and run `python3 -m src.data_cleaning`, "
            "or run `python3 -m src.pipeline_runner --all`."
        )
        return

    with st.sidebar:
        st.markdown("### 📊 Sales Analytics")
        st.caption("Retail & E-Commerce Performance")

        page = st.radio("Navigation", PAGES, label_visibility="collapsed", key="nav_page")
        st.divider()

        st.markdown("#### Data Source")
        ds_labels = [label for label, _ in available]
        selected_ds_label = st.selectbox("Active Cleaned Dataset", ds_labels, index=0, key="dataset_select")
        selected_path = dict(available)[selected_ds_label]

    with st.spinner("Loading cleaned sales dataset..."):
        try:
            full_df, meta = cached_load_dataset(str(selected_path))
        except Exception as exc:
            st.error(f"Failed to load dataset: {exc}")
            return

    min_dt = full_df["order_date"].min().date()
    max_dt = full_df["order_date"].max().date()
    all_regions = sorted(full_df["region"].dropna().unique().tolist())
    all_categories = sorted(full_df["category"].dropna().unique().tolist())

    with st.sidebar:
        st.markdown("#### Global Filters")

        def _reset_filters() -> None:
            st.session_state["filter_dates"] = (min_dt, max_dt)
            st.session_state["filter_regions"] = all_regions
            st.session_state["filter_categories"] = all_categories

        date_selection = st.date_input(
            "Date Range",
            value=(min_dt, max_dt),
            min_value=min_dt,
            max_value=max_dt,
            key="filter_dates",
        )
        if isinstance(date_selection, tuple) and len(date_selection) == 2:
            start_dt, end_dt = date_selection
        else:
            start_dt = end_dt = date_selection

        selected_regions = st.multiselect("Region", options=all_regions, default=all_regions, key="filter_regions")
        selected_categories = st.multiselect("Category", options=all_categories, default=all_categories, key="filter_categories")
        st.button("Reset All Filters", on_click=_reset_filters, width="stretch", key="reset_filters_btn")

        filtered_df = apply_dashboard_filters(
            full_df,
            start_date=start_dt,
            end_date=end_dt,
            regions=selected_regions,
            categories=selected_categories,
        )

        st.divider()
        st.caption(f"Source: `{meta['source_name']}` ({len(filtered_df):,} / {len(full_df):,} rows)")
        st.download_button(
            "Export Filtered Data (CSV)",
            data=filtered_df.to_csv(index=False).encode("utf-8"),
            file_name="filtered_sales_export.csv",
            mime="text/csv",
            width="stretch",
            disabled=filtered_df.empty,
        )

    st.markdown(
        f"""
        <div class="saas-header">
            <h1>Sales Performance Dashboard — {page}</h1>
            <p>Active Source: {meta['source_name']} &nbsp;|&nbsp; Window: {start_dt} to {end_dt} &nbsp;|&nbsp; Filtered Records: {len(filtered_df):,}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if filtered_df.empty and page != "Data Quality Report":
        st.warning("No sales records match your current Date, Region, and Category filter selection. Broaden your filters in the sidebar.")
        return

    if page == "Dashboard Overview":
        render_page_overview(filtered_df, meta)
    elif page == "Sales Trends":
        render_page_sales_trends(filtered_df, meta)
    elif page == "Product Performance":
        render_page_products(filtered_df, meta)
    elif page == "Regional Performance":
        render_page_regions(filtered_df, meta)
    elif page == "Data Quality Report":
        render_page_data_quality(filtered_df, full_df, meta)
    elif page == "Business Insights":
        render_page_insights(filtered_df, meta)


if __name__ == "__main__":
    main()
