"""
FinOpsFlow - cloud cost dashboard (Streamlit).

Run from the repo root:
    pip install -r app/requirements.txt
    streamlit run app/dashboard.py

Data: the cleaned file produced by clean_focus.py. The app looks for it in
    $FOCUS_DATA_PATH, data/processed/focus_clean.csv, data/clean/focus_clean.csv,
    data/focus_clean.csv, focus_clean.csv
or you can upload it from the sidebar.

Cost basis: BilledCost (default) or ListCost. EffectiveCost is deliberately not
offered because it is rounded to whole dollars for AWS and OCI in this dataset.
"""
from __future__ import annotations

import io
import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

CLOUD_COLORS = {"AWS": "#E8890C", "Azure": "#1F6FEB", "OCI": "#C74634", "Unknown": "#8B93A1"}
NEUTRAL = "#7A8494"
ALERT = "#E5484D"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

GROUP_OPTIONS = {
    "Cloud": "Cloud",
    "Service category": "ServiceCategory",
    "Service": "ServiceName",
    "Region": "RegionNameClean",
    "Sub-account": "SubAccountName",
    "Environment (tag)": "Tag_Environment",
    "Application (tag)": "Tag_Application",
}
MEASURES = {"Billed cost": "BilledCost", "List cost": "ListCost"}

REQUIRED_COLUMNS = [
    "ChargeDate", "ChargeHour", "ChargeDurationHrs", "Cloud", "ChargeCategory",
    "BilledCost", "ListCost", "ServiceName", "ServiceCategory", "RegionNameClean",
    "SubAccountName", "Tag_Environment", "Tag_Application", "Tag_BusinessUnit",
    "CommitmentDiscountId", "Flag_TaggedForAllocation", "Flag_PossibleDuplicate",
]
TEXT_COLUMNS = [
    "Cloud", "ChargeCategory", "ServiceName", "ServiceCategory", "RegionNameClean",
    "SubAccountName", "Tag_Environment", "Tag_Application", "Tag_BusinessUnit",
]

# Streamlit 1.50 replaced use_container_width with width="stretch".
try:
    _NEW_API = tuple(int(p) for p in st.__version__.split(".")[:2]) >= (1, 50)
except Exception:  # pragma: no cover
    _NEW_API = False


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def show(fig: go.Figure) -> None:
    if _NEW_API:
        st.plotly_chart(fig, width="stretch")
    else:
        st.plotly_chart(fig, use_container_width=True)


def table(df: pd.DataFrame, **kwargs) -> None:
    if _NEW_API:
        st.dataframe(df, hide_index=True, width="stretch", **kwargs)
    else:
        st.dataframe(df, hide_index=True, use_container_width=True, **kwargs)


def money(x: float, digits: int = 2) -> str:
    if x is None or pd.isna(x):
        return "-"
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.{digits}f}"


def pct(x: float | None, digits: int = 1) -> str:
    return "-" if x is None or pd.isna(x) else f"{x:.{digits}%}"


def safe_div(a: float, b: float) -> float | None:
    return float(a) / float(b) if b else None


def style(fig: go.Figure, height: int = 380, legend_below: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=36, b=8),
        legend=dict(orientation="h", y=-0.18, x=0, title=None) if legend_below else dict(title=None),
        xaxis_title=None,
    )
    return fig


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #
def find_data_path() -> Path | None:
    env = os.environ.get("FOCUS_DATA_PATH")
    candidates = ([Path(env)] if env else []) + [
        ROOT / "data" / "processed" / "focus_clean.csv",
        ROOT / "data" / "clean" / "focus_clean.csv",
        ROOT / "data" / "focus_clean.csv",
        ROOT / "focus_clean.csv",
        HERE / "focus_clean.csv",
    ]
    return next((p for p in candidates if p.is_file()), None)


@st.cache_data(show_spinner="Loading billing data...")
def load_data(source, stamp: float = 0.0) -> pd.DataFrame:
    """`source` is a file path or raw bytes; `stamp` busts the cache when the file changes."""
    buf = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else source
    df = pd.read_csv(buf, low_memory=False)
    for col in ("ChargeDate", "ChargePeriodStart"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in df.columns:
        if col.startswith("Flag_"):
            df[col] = df[col].astype(str).str.lower().eq("true")
    for col in TEXT_COLUMNS:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown").astype(str)
    for col in ("BilledCost", "ListCost"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def get_data() -> tuple[pd.DataFrame, str, Path | None] | None:
    st.sidebar.header("Data")
    upload = st.sidebar.file_uploader(
        "Use a different file", type="csv", help="Upload the cleaned focus_clean.csv produced by clean_focus.py."
    )
    log_path = None
    if upload is not None:
        source, stamp, label = upload.getvalue(), 0.0, upload.name
    else:
        path = find_data_path()
        if path is None:
            st.error(
                "No cleaned data file found. Run `python clean_focus.py <raw.csv> data/processed` "
                "or upload `focus_clean.csv` from the sidebar."
            )
            return None
        source, stamp, label = str(path), path.stat().st_mtime, path.name
        log_path = path.parent / "data_quality_log.csv"

    try:
        df = load_data(source, stamp)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not read the file: {exc}")
        return None

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        st.error(
            "This file is missing columns the dashboard needs: "
            + ", ".join(missing)
            + ". Run it through `clean_focus.py` first."
        )
        return None
    if df["ChargeDate"].isna().all():
        st.error("`ChargeDate` has no valid dates.")
        return None
    return df, label, log_path


# --------------------------------------------------------------------------- #
# Filters
# --------------------------------------------------------------------------- #
def _multi(container, label: str, series: pd.Series, key: str) -> list[str]:
    options = sorted(series.dropna().unique().tolist())
    return container.multiselect(label, options, default=options, key=key)


def apply_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, str, str]:
    sb = st.sidebar
    sb.header("Filters")

    measure_label = sb.radio("Cost measure", list(MEASURES), horizontal=True, key="measure")
    measure_col = MEASURES[measure_label]

    dmin, dmax = df["ChargeDate"].min().date(), df["ChargeDate"].max().date()
    picked = sb.date_input("Charge date", value=(dmin, dmax), min_value=dmin, max_value=dmax, key="dates")
    if isinstance(picked, (tuple, list)):
        start, end = (picked[0], picked[-1]) if picked else (dmin, dmax)
    else:
        start = end = picked

    clouds = _multi(sb, "Cloud", df["Cloud"], "f_cloud")
    cats = _multi(sb, "Charge category", df["ChargeCategory"], "f_cat")
    svc_cats = _multi(sb, "Service category", df["ServiceCategory"], "f_svccat")

    with sb.expander("More filters"):
        services = _multi(st, "Service", df["ServiceName"], "f_svc")
        regions = _multi(st, "Region", df["RegionNameClean"], "f_region")
        subs = _multi(st, "Sub-account", df["SubAccountName"], "f_sub")
        envs = _multi(st, "Environment tag", df["Tag_Environment"], "f_env")
        apps = _multi(st, "Application tag", df["Tag_Application"], "f_app")

    drop_dups = sb.checkbox(
        "Exclude possible duplicates",
        value=False,
        help="Rows identical to another row except for their Id. Their dollar impact is tiny in this sample.",
        key="f_dups",
    )

    mask = (df["ChargeDate"] >= pd.Timestamp(start)) & (df["ChargeDate"] <= pd.Timestamp(end))
    for col, chosen in (
        ("Cloud", clouds), ("ChargeCategory", cats), ("ServiceCategory", svc_cats),
        ("ServiceName", services), ("RegionNameClean", regions), ("SubAccountName", subs),
        ("Tag_Environment", envs), ("Tag_Application", apps),
    ):
        if len(chosen) < df[col].nunique():
            mask &= df[col].isin(chosen)
    if drop_dups:
        mask &= ~df["Flag_PossibleDuplicate"]
    return df.loc[mask].copy(), measure_col, measure_label


# --------------------------------------------------------------------------- #
# Calculations (pure functions - no Streamlit calls)
# --------------------------------------------------------------------------- #
def daily_total(f: pd.DataFrame) -> pd.Series:
    s = f.groupby("ChargeDate")["Value"].sum()
    if s.empty:
        return s
    return s.reindex(pd.date_range(s.index.min(), s.index.max()), fill_value=0.0)


def flag_anomalies(s: pd.Series, threshold: float = 3.0) -> pd.Series:
    """Days whose total is more than `threshold` robust (MAD-based) z-scores from the median."""
    if len(s) < 5:
        return s.iloc[0:0]
    med = s.median()
    mad = (s - med).abs().median()
    if mad == 0:
        return s.iloc[0:0]
    z = (s - med) / (1.4826 * mad)
    return s[z.abs() > threshold]


def collapse_top(f: pd.DataFrame, col: str, n: int) -> pd.Series:
    """Keep the n largest values of `col` (by absolute spend), bucket the rest as 'Other'."""
    totals = f.assign(_abs=f["Value"].abs()).groupby(col)["_abs"].sum().sort_values(ascending=False)
    keep = set(totals.head(n).index)
    return f[col].where(f[col].isin(keep), "Other")


def compute_kpis(f: pd.DataFrame) -> dict:
    pos = f["Value"].clip(lower=0)
    usage = f["ChargeCategory"].eq("Usage")
    net = f["Value"].sum()
    gross_usage = pos[usage].sum()
    daily = daily_total(f)

    # Trend delta uses gross usage so lumpy credits cannot swing it.
    usage_daily = pos[usage].groupby(f.loc[usage, "ChargeDate"]).sum().reindex(daily.index, fill_value=0.0)
    wow = None
    if len(usage_daily) >= 14:
        last7, prev7 = usage_daily.iloc[-7:].mean(), usage_daily.iloc[-14:-7].mean()
        wow = safe_div(last7 - prev7, abs(prev7))

    svc = pos[usage].groupby(f.loc[usage, "ServiceName"]).sum().sort_values(ascending=False)
    top_service = (svc.index[0], safe_div(svc.iloc[0], gross_usage)) if len(svc) and gross_usage > 0 else (None, None)

    tagged_share = safe_div(pos[f["Flag_TaggedForAllocation"]].sum(), pos.sum())

    env = f["Tag_Environment"].isin(["dev", "prod"])
    dev_share = safe_div(pos[env & f["Tag_Environment"].eq("dev")].sum(), pos[env].sum())

    list_cost = f["ListCost"].fillna(0.0).clip(lower=0)
    committed = f["CommitmentDiscountId"].notna()
    commit_cov = safe_div(list_cost[committed & usage].sum(), list_cost[usage].sum())

    dups = f["Flag_PossibleDuplicate"]
    return {
        "net": net,
        "gross_usage": gross_usage,
        "negatives": f["Value"].clip(upper=0).sum(),
        "avg_daily": safe_div(gross_usage, len(daily)) or 0.0,
        "wow": wow,
        "top_service": top_service,
        "tagged_share": tagged_share,
        "dev_share": dev_share,
        "commit_cov": commit_cov,
        "dup_rows": int(dups.sum()),
        "dup_abs": f.loc[dups, "Value"].abs().sum(),
        "rows": len(f),
        "days": len(daily),
    }


def provider_summary(f: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cloud, g in f.groupby("Cloud"):
        pos = g["Value"].clip(lower=0)
        rows.append({
            "Cloud": cloud,
            "Rows": len(g),
            "Net spend": g["Value"].sum(),
            "Gross spend": pos.sum(),
            "Credits & reversals": g["Value"].clip(upper=0).sum(),
            "Tagged share": (safe_div(pos[g["Flag_TaggedForAllocation"]].sum(), pos.sum()) or 0.0) * 100,
            "First day": g["ChargeDate"].min().date(),
            "Last day": g["ChargeDate"].max().date(),
        })
    return pd.DataFrame(rows).sort_values("Net spend", ascending=False)


def quality_summary(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    vals = df[value_col].fillna(0.0)
    rows = []
    for col in [c for c in df.columns if c.startswith("Flag_")]:
        m = df[col]
        rows.append({
            "Flag": col.removeprefix("Flag_"),
            "Rows": int(m.sum()),
            "Share of rows": m.mean() * 100,
            "Net amount": vals[m].sum(),
            "Absolute amount": vals[m].abs().sum(),
        })
    return pd.DataFrame(rows).sort_values("Rows", ascending=False)


# --------------------------------------------------------------------------- #
# UI sections
# --------------------------------------------------------------------------- #
def card(label: str, value: str, delta: str | None = None, help: str | None = None,
         delta_color: str = "normal") -> None:
    with st.container(border=True):
        st.metric(label, value, delta=delta, delta_color=delta_color, help=help)


def render_kpis(k: dict, measure_label: str) -> None:
    c = st.columns(5)
    with c[0]:
        card("Net spend", money(k["net"]), help=f"{measure_label}, all selected charge categories, after credits and reversals.")
    with c[1]:
        card("Gross usage", money(k["gross_usage"]), help="Positive usage rows only, before credits and reversals.")
    with c[2]:
        card("Credits and reversals", money(k["negatives"]),
             help="Every negative amount in the selection: promotional credits, Azure reversals, negative adjustments.")
    with c[3]:
        delta = None if k["wow"] is None else f"{k['wow']:+.0%} vs previous 7 days"
        card("Gross usage per day", money(k["avg_daily"]), delta=delta, delta_color="inverse",
             help="Gross usage divided by calendar days in the selection. The delta compares the last 7 days "
                  "with the 7 before, on gross usage, so credits do not distort it.")
    with c[4]:
        name, share = k["top_service"]
        short = "-" if name is None else (name if len(name) <= 22 else name[:21] + "…")
        card("Largest service", short,
             delta=None if share is None else f"{share:.0%} of gross usage", delta_color="off", help=name)

    c = st.columns(5)
    with c[0]:
        card("Dev share of dev+prod", pct(k["dev_share"], 0),
             help="Share of gross spend tagged environment=dev among rows tagged dev or prod.")
    with c[1]:
        card("Allocation tag coverage", pct(k["tagged_share"], 0),
             help="Share of gross spend carrying application, environment and business-unit tags.")
    with c[2]:
        card("Commitment coverage", pct(k["commit_cov"], 1),
             help="List cost on Savings Plan / Reservation rows as a share of list cost of all usage.")
    with c[3]:
        card("Possible duplicates", f"{k['dup_rows']:,}",
             delta=f"{money(k['dup_abs'], 3)} absolute", delta_color="off",
             help="Rows identical to another except Id. Kept in the data; use the sidebar to exclude.")
    with c[4]:
        card("Rows analysed", f"{k['rows']:,}", delta=f"{k['days']} days", delta_color="off")


def tab_trends(f: pd.DataFrame) -> None:
    left, mid, right = st.columns([2, 1, 1])
    group_label = left.selectbox("Break down by", list(GROUP_OPTIONS), key="trend_group")
    top_n = mid.slider("Show top", 3, 15, 6, key="trend_topn", help="Smaller groups are combined into 'Other'.")
    show_avg = right.toggle("7-day average and anomalies", value=True, key="trend_avg")
    col = GROUP_OPTIONS[group_label]

    grouped = f.assign(Group=collapse_top(f, col, top_n))
    colors = CLOUD_COLORS if col == "Cloud" else None
    total = daily_total(f)

    daily = grouped.groupby(["ChargeDate", "Group"], as_index=False)["Value"].sum()
    fig = px.bar(daily, x="ChargeDate", y="Value", color="Group", color_discrete_map=colors,
                 labels={"Value": "USD", "Group": group_label}, title="Daily spend")
    fig.update_layout(barmode="relative")
    if show_avg and len(total):
        fig.add_trace(go.Scatter(x=total.index, y=total.rolling(7, min_periods=1).mean(),
                                 mode="lines", name="7-day average", line=dict(color=NEUTRAL, width=2, dash="dot")))
        anomalies = flag_anomalies(total)
        if len(anomalies):
            fig.add_trace(go.Scatter(x=anomalies.index, y=anomalies.values, mode="markers", name="Anomalous day",
                                     marker=dict(size=12, symbol="diamond-open", line=dict(width=2, color=ALERT))))
    show(style(fig))
    if show_avg:
        a = flag_anomalies(total)
        if len(a):
            st.caption("Anomalous days (robust z-score above 3): " +
                       ", ".join(f"{d:%b %d} ({money(v)})" for d, v in a.items()))

    c1, c2 = st.columns(2)
    with c1:
        pivot = (grouped.pivot_table(index="ChargeDate", columns="Group", values="Value", aggfunc="sum")
                 .reindex(total.index).fillna(0.0).cumsum())
        fig = px.line(pivot, color_discrete_map=colors, title="Cumulative spend",
                      labels={"value": "USD", "Group": group_label, "index": ""})
        show(style(fig, 340))
    with c2:
        by_wd = total.groupby(total.index.day_name()).mean().reindex(WEEKDAYS)
        fig = px.bar(x=by_wd.index, y=by_wd.values, title="Average daily spend by weekday",
                     labels={"x": "", "y": "USD per day"})
        fig.update_traces(marker_color=NEUTRAL)
        show(style(fig, 340))

    hourly_rows = f[f["ChargeDurationHrs"] <= 1.5]
    if len(hourly_rows):
        hourly = hourly_rows.groupby("ChargeHour")["Value"].sum().reindex(range(24), fill_value=0.0)
        fig = px.bar(x=hourly.index, y=hourly.values, title="Spend by hour of day",
                     labels={"x": "Hour (UTC)", "y": "USD"})
        fig.update_traces(marker_color=NEUTRAL)
        show(style(fig, 300))
        st.caption("Hourly-grain rows only; daily-grain rows (mostly Azure) are left out of this chart.")


def tab_providers(f: pd.DataFrame, top_n: int = 10) -> None:
    summary = provider_summary(f)
    c1, c2 = st.columns([1, 2])
    with c1:
        share = f.assign(Pos=f["Value"].clip(lower=0)).groupby("Cloud", as_index=False)["Pos"].sum()
        share = share[share["Pos"] > 0]
        if len(share):
            fig = px.pie(share, names="Cloud", values="Pos", hole=0.55, color="Cloud",
                         color_discrete_map=CLOUD_COLORS, title="Share of gross spend")
            fig.update_traces(textinfo="label+percent")
            show(style(fig, 340, legend_below=False))
    with c2:
        st.markdown("**Cloud summary**")
        table(summary, column_config={
            "Net spend": st.column_config.NumberColumn(format="$%.2f"),
            "Gross spend": st.column_config.NumberColumn(format="$%.2f"),
            "Credits & reversals": st.column_config.NumberColumn(format="$%.2f"),
            "Tagged share": st.column_config.NumberColumn(format="%.1f%%"),
        })

    svc = (f.groupby(["Cloud", "ServiceName"], as_index=False)["Value"].sum()
           .sort_values("Value", ascending=False).head(top_n).sort_values("Value"))
    fig = px.bar(svc, x="Value", y="ServiceName", color="Cloud", orientation="h",
                 color_discrete_map=CLOUD_COLORS, title=f"Top {top_n} services by net spend",
                 labels={"Value": "USD", "ServiceName": ""})
    show(style(fig, 420))

    tree = f.assign(Gross=f["Value"].clip(lower=0))
    tree = tree[tree["Gross"] > 0]
    if len(tree):
        fig = px.treemap(tree, path=[px.Constant("All clouds"), "Cloud", "ServiceCategory", "ServiceName"],
                         values="Gross", color="Cloud",
                         color_discrete_map={**CLOUD_COLORS, "(?)": "#5B6472"},
                         title="Where the money goes: cloud, category, service")
        fig.update_layout(height=460, margin=dict(l=8, r=8, t=36, b=8))
        show(fig)

    c1, c2 = st.columns(2)
    for holder, col, title in ((c1, "RegionNameClean", "Top regions"), (c2, "SubAccountName", "Top sub-accounts")):
        with holder:
            g = (f.groupby([col, "Cloud"], as_index=False)["Value"].sum()
                 .sort_values("Value", ascending=False).head(top_n).sort_values("Value"))
            fig = px.bar(g, x="Value", y=col, color="Cloud", orientation="h", color_discrete_map=CLOUD_COLORS,
                         title=title, labels={"Value": "USD", col: ""})
            show(style(fig, 380))


def tab_allocation(f: pd.DataFrame, top_n: int = 10) -> None:
    pos = f.assign(Gross=f["Value"].clip(lower=0))
    c1, c2 = st.columns(2)
    with c1:
        env = pos.groupby(["Tag_Environment", "Cloud"], as_index=False)["Gross"].sum()
        fig = px.bar(env, x="Tag_Environment", y="Gross", color="Cloud", color_discrete_map=CLOUD_COLORS,
                     title="Gross spend by environment tag", labels={"Gross": "USD", "Tag_Environment": ""})
        show(style(fig, 360))
    with c2:
        cov = pos.assign(Tagged=pos["Gross"].where(pos["Flag_TaggedForAllocation"], 0.0))
        cov = cov.groupby("Cloud", as_index=False)[["Gross", "Tagged"]].sum()
        cov["Share"] = np.where(cov["Gross"] > 0, cov["Tagged"] / cov["Gross"] * 100, 0.0)
        fig = px.bar(cov, x="Cloud", y="Share", color="Cloud", color_discrete_map=CLOUD_COLORS,
                     title="Spend with full allocation tags", labels={"Share": "% of gross spend", "Cloud": ""})
        fig.update_layout(showlegend=False, yaxis_range=[0, 100])
        show(style(fig, 360, legend_below=False))
        st.caption("Full tags means application, environment and business unit are all present. "
                   "Azure rows are usually tagged with a different scheme, which is why coverage reads low.")

    c1, c2 = st.columns(2)
    for holder, col, title in ((c1, "Tag_Application", "Top applications"), (c2, "Tag_BusinessUnit", "Top business units")):
        with holder:
            g = (pos.groupby(col, as_index=False)["Gross"].sum().sort_values("Gross", ascending=False)
                 .head(top_n).sort_values("Gross"))
            fig = px.bar(g, x="Gross", y=col, orientation="h", title=title, labels={"Gross": "USD", col: ""})
            fig.update_traces(marker_color=NEUTRAL)
            show(style(fig, 380))


def tab_quality(df: pd.DataFrame, f: pd.DataFrame, measure_col: str, log_path: Path | None) -> None:
    st.markdown("**Row flags in the full file** (set by `clean_focus.py`; flagged rows are kept, not deleted)")
    table(quality_summary(df, measure_col), column_config={
        "Share of rows": st.column_config.NumberColumn(format="%.1f%%"),
        "Net amount": st.column_config.NumberColumn(format="$%.3f"),
        "Absolute amount": st.column_config.NumberColumn(format="$%.3f"),
    })
    if log_path is not None and log_path.is_file():
        st.markdown("**Cleaning log**")
        table(pd.read_csv(log_path))

    st.markdown("**Filtered rows**")
    cols = ["ChargePeriodStart", "Cloud", "ServiceName", "ChargeCategory", "RegionNameClean", "SubAccountName",
            "Tag_Environment", "Tag_Application", "Value"]
    cols = [c for c in cols if c in f.columns]
    table(f[cols].sort_values("Value", key=lambda s: s.abs(), ascending=False).head(500),
          column_config={"Value": st.column_config.NumberColumn("Cost", format="$%.4f")})
    st.download_button("Download filtered rows (CSV)", f.drop(columns="Value").to_csv(index=False).encode("utf-8"),
                       file_name="focus_filtered.csv", mime="text/csv")


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
def coverage_notice(df: pd.DataFrame) -> None:
    span = df.groupby("Cloud")["ChargeDate"].agg(["min", "max"])
    if len(span) > 1 and (span["min"].nunique() > 1 or span["max"].nunique() > 1):
        parts = [f"{cloud}: {r['min']:%b %d} to {r['max']:%b %d}" for cloud, r in span.iterrows()]
        st.info("Clouds cover different date ranges (" + "; ".join(parts) +
                "). Trend lines and per-day averages across clouds are not like-for-like.")


def main() -> None:
    st.set_page_config(page_title="FinOpsFlow", page_icon="💸", layout="wide")

    loaded = get_data()
    if loaded is None:
        return
    df, label, log_path = loaded

    f, measure_col, measure_label = apply_filters(df)
    st.title("FinOpsFlow cloud costs")
    if f.empty:
        st.warning("No rows match the current filters. Widen the date range or reselect some options.")
        return
    f = f.assign(Value=f[measure_col].fillna(0.0))

    currency = df["BillingCurrency"].dropna().unique().tolist() if "BillingCurrency" in df.columns else ["USD"]
    st.caption(
        f"{label} | {len(f):,} of {len(df):,} rows | {f['ChargeDate'].min():%b %d, %Y} to "
        f"{f['ChargeDate'].max():%b %d, %Y} | {measure_label} in {', '.join(currency) or 'USD'}"
    )
    coverage_notice(df)

    render_kpis(compute_kpis(f), measure_label)

    t1, t2, t3, t4 = st.tabs(["Spend trends", "Providers", "Allocation", "Data quality"])
    with t1:
        tab_trends(f)
    with t2:
        tab_providers(f)
    with t3:
        tab_allocation(f)
    with t4:
        tab_quality(df, f, measure_col, log_path)


if __name__ == "__main__":
    main()
