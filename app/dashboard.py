import datetime
import json
from pathlib import Path
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="FinOpsFlow | Cloud Cost Intelligence",
    page_icon="📊",
    layout="wide",
)

BILLING_PATH = Path("data/parquet/finops_clean.parquet")
ANOMALY_PATH = Path("data/parquet/daily_anomalies.parquet")
KPI_PATH = Path("data/kpis_summary.json")


@st.cache_data
def load_data():
    billing = pd.read_parquet(BILLING_PATH)
    daily = pd.read_parquet(ANOMALY_PATH)
    daily["UsageDate"] = pd.to_datetime(daily["UsageDate"])

    kpis = {}
    if KPI_PATH.exists():
        with open(KPI_PATH, "r", encoding="utf-8") as f:
            kpis = json.load(f)
    return billing, daily, kpis


st.title("📊 FinOpsFlow: Cloud Cost Intelligence & Unit Economics")
st.caption("FOCUS 1.0 billing analytics • DuckDB / Parquet pipeline • IsolationForest anomaly detection")

if not BILLING_PATH.exists() or not ANOMALY_PATH.exists():
    st.error("Missing Parquet datasets. Run `python run_pipeline.py` first.")
    st.stop()

billing, daily, kpis = load_data()

# Sidebar filters
st.sidebar.header("Filters")
providers = sorted(billing["ProviderName"].dropna().unique().tolist()) if "ProviderName" in billing.columns else []
selected_providers = st.sidebar.multiselect("Cloud Provider", providers, default=providers)

min_date = daily["UsageDate"].min().date()
max_date = daily["UsageDate"].max().date()

# Default zoom to September 2024 so the 30-day trend isn't squished by the single March 2024 record
sep_start = datetime.date(2024, 9, 1)
default_start = sep_start if min_date <= sep_start <= max_date else min_date
date_range = st.sidebar.date_input(
    "Date Range",
    value=(default_start, max_date),
    min_value=min_date,
    max_value=max_date,
)

st.sidebar.caption(
    "**Note:** Cloud Provider filter applies to billing KPIs, Provider breakdown, and Top 5 Services. "
    "Date Range filter applies to daily telemetry, unit economics, and anomaly detection."
)

# Apply filters
filtered_billing = billing.copy()
if selected_providers and "ProviderName" in filtered_billing.columns:
    filtered_billing = filtered_billing[filtered_billing["ProviderName"].isin(selected_providers)]

filtered_daily = daily.copy()
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_d, end_d = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    filtered_daily = filtered_daily[(filtered_daily["UsageDate"] >= start_d) & (filtered_daily["UsageDate"] <= end_d)]

# Top KPI Cards
total_cost = filtered_billing["EffectiveCost"].sum()
avg_dau = filtered_daily["DailyActiveUsers"].mean() if not filtered_daily.empty else 0
avg_cpu = filtered_daily["CostPerUser"].mean() if not filtered_daily.empty else 0
avg_cp1k = filtered_daily["CostPer1kRequests"].mean() if not filtered_daily.empty else 0
anomaly_count = int(filtered_daily["IsAnomaly"].sum()) if not filtered_daily.empty else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Effective Cost", f"${total_cost:,.2f}")
c2.metric("Avg Daily Active Users", f"{avg_dau:,.0f}")
c3.metric("Avg Cost / User", f"${avg_cpu:.4f}")
c4.metric("Avg Cost / 1k Requests", f"${avg_cp1k:.4f}")
c5.metric("Anomalous Days", f"{anomaly_count}")

st.divider()

# Row 1: Daily Spend with Anomalies Highlighted & Provider Breakdown
col_left, col_right = st.columns([3, 2])

with col_left:
    st.subheader("Daily Effective Cost & Detected Anomalies")
    fig_trend = go.Figure()
    fig_trend.add_trace(
        go.Scatter(
            x=filtered_daily["UsageDate"],
            y=filtered_daily["DailyEffectiveCost"],
            mode="lines+markers",
            name="Daily Cost",
            line=dict(color="#1f77b4", width=2),
        )
    )
    anoms = filtered_daily[filtered_daily["IsAnomaly"]]
    if not anoms.empty:
        fig_trend.add_trace(
            go.Scatter(
                x=anoms["UsageDate"],
                y=anoms["DailyEffectiveCost"],
                mode="markers",
                name="Anomaly (IsolationForest)",
                marker=dict(color="#d62728", size=11, symbol="x"),
            )
        )
    fig_trend.update_layout(height=360, margin=dict(l=20, r=20, t=20, b=20), yaxis_title="Effective Cost ($)")
    st.plotly_chart(fig_trend, width="stretch")
    st.caption("Showing zoomed-in active billing window by default (Sept 2024). Expand the sidebar Date Range to include the earlier March 2024 record.")

with col_right:
    st.subheader("Spend by Cloud Provider")
    if "ProviderName" in filtered_billing.columns and not filtered_billing.empty:
        prov_df = (
            filtered_billing.groupby("ProviderName", as_index=False)["EffectiveCost"]
            .sum()
            .sort_values("EffectiveCost", ascending=False)
        )
        fig_prov = px.bar(prov_df, x="ProviderName", y="EffectiveCost", color="ProviderName", text_auto=".2f")
        fig_prov.update_layout(height=360, showlegend=False, margin=dict(l=20, r=20, t=20, b=20), yaxis_title="Effective Cost ($)")
        st.plotly_chart(fig_prov, width="stretch")
    else:
        st.info("No provider breakdown available for the current filter.")

# Row 2: Unit Economics & Top 5 Services
col_a, col_b = st.columns([2, 3])

with col_a:
    st.subheader("Unit Economics Trend (Cost / User)")
    fig_unit = px.line(filtered_daily, x="UsageDate", y="CostPerUser", markers=True)
    fig_unit.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20), yaxis_title="Cost per User ($)")
    st.plotly_chart(fig_unit, width="stretch")

with col_b:
    st.subheader("Top 5 Costliest Services")
    if "ServiceName" in filtered_billing.columns and not filtered_billing.empty:
        svc_df = (
            filtered_billing.groupby("ServiceName", as_index=False)["EffectiveCost"]
            .sum()
            .sort_values("EffectiveCost", ascending=False)
            .head(5)
            .sort_values("EffectiveCost", ascending=True)
        )
        fig_svc = px.bar(svc_df, x="EffectiveCost", y="ServiceName", orientation="h", text_auto=".2f")
        fig_svc.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20), xaxis_title="Effective Cost ($)", yaxis_title="")
        st.plotly_chart(fig_svc, width="stretch")
    else:
        st.info("Service-level column (`ServiceName`) not found in billing dataset.")

st.divider()

# Row 3: Clean Flagged Anomalies Table + Export
st.subheader("Flagged Anomalous Days")
if not anoms.empty:
    display_df = anoms[["UsageDate", "DailyEffectiveCost", "DailyActiveUsers", "CostPerUser", "AnomalyScore"]].copy()
    display_df = display_df.sort_values("UsageDate")
    display_df["UsageDate"] = display_df["UsageDate"].dt.strftime("%Y-%m-%d")
    display_df["DailyEffectiveCost"] = display_df["DailyEffectiveCost"].round(2)
    display_df["CostPerUser"] = display_df["CostPerUser"].round(4)
    display_df["AnomalyScore"] = display_df["AnomalyScore"].round(4)

    st.dataframe(display_df, width="stretch", hide_index=True)
    csv_bytes = display_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Anomaly Report (CSV)",
        data=csv_bytes,
        file_name="finops_anomalies.csv",
        mime="text/csv",
    )
else:
    st.success("No anomalies detected in the selected date range.")

st.info(
    "**FinOps Insight:** Negative net `DailyEffectiveCost` on flagged days typically reflects cloud billing credits, "
    "refunds, or committed-use discounts applied on those dates—reviewing these spikes helps distinguish real spend "
    "anomalies from scheduled billing adjustments."
)
st.markdown("---")
st.subheader("DuckDB OLAP Analytics: Provider & Credit Drilldown")

parquet_path = Path("data/parquet/finops_clean.parquet")
drilldown_sql_path = Path("sql/provider_drilldown.sql")
monthly_sql_path = Path("sql/monthly_spend_trends.sql")

if parquet_path.exists() and drilldown_sql_path.exists():
    con = duckdb.connect()
    try:
        drilldown_stmts = [
            s.strip() for s in drilldown_sql_path.read_text(encoding="utf-8").split(";") if s.strip()
        ]
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Provider Cost & Credit Summary**")
            if len(drilldown_stmts) >= 1:
                provider_df = con.execute(drilldown_stmts[0]).df()
                st.dataframe(provider_df, width="stretch", hide_index=True)

                st.markdown("**Provider Net EffectiveCost Chart**")
                cost_col = next(
                    (c for c in provider_df.columns if "cost" in c.lower()), None
                )
                provider_col = next(
                    (c for c in provider_df.columns if "provider" in c.lower()), None
                )
                if cost_col and provider_col:
                    fig_provider = px.bar(
                        provider_df,
                        x=provider_col,
                        y=cost_col,
                        color=provider_col,
                        text_auto=".2f",
                        title="Net EffectiveCost by Cloud Provider ($)",
                    )
                    st.plotly_chart(fig_provider, width="stretch")

        with col2:
            st.markdown("**Top 10 Services by EffectiveCost**")
            if len(drilldown_stmts) >= 2:
                services_df = con.execute(drilldown_stmts[1]).df()
                st.dataframe(services_df, width="stretch", hide_index=True)

        if monthly_sql_path.exists():
            monthly_stmts = [
                s.strip() for s in monthly_sql_path.read_text(encoding="utf-8").split(";") if s.strip()
            ]
            if len(monthly_stmts) >= 1:
                st.markdown("**Monthly Spend & Credits/Refunds Summary**")
                monthly_df = con.execute(monthly_stmts[0]).df()
                st.dataframe(monthly_df, width="stretch", hide_index=True)
    finally:
        con.close()
else:
    st.info("Run the pipeline first so `data/parquet/finops_clean.parquet` and SQL files are available.")