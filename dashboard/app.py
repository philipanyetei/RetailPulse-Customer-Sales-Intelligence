"""RetailPulse interactive dashboard.

Run from the project root:  streamlit run dashboard/app.py
Requires data/processed/*.parquet  (python scripts/run_analysis.py creates them).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from retailpulse import analysis as A  # noqa: E402
from retailpulse.config import CHURN_DAYS, SALES_PARQUET  # noqa: E402
from retailpulse.data import load_processed  # noqa: E402

# ---------------------------------------------------------------- theme
# Fonts and colours follow the EverMart reference template:
# Montserrat for titles/headings, Roboto for body, numbers and charts; teal + teal-grey palette.
INK, INK_2, GRID, AXIS = "#333333", "#616161", "#e6e6e6", "#bdbdbd"
TEAL, TEAL_LIGHT, RED, MUTED = "#00838f", "#8fd3da", "#e53935", "#b2e6ec"
GOOD_TEXT = "#34a853"
SEQ = [[0, "#f0fafb"], [0.15, "#d2eff2"], [0.3, "#b2e6ec"], [0.45, "#80d0d9"],
       [0.6, "#4db8c4"], [0.75, "#1a9aa6"], [0.9, "#00838f"], [1, "#005f67"]]
FONT = "Roboto, Arial, sans-serif"
TITLE_FONT = "Montserrat, Roboto, Arial, sans-serif"
HEADER_GRADIENT = "linear-gradient(180deg, #0f8790 0%, #3d7c81 55%, #646d6e 100%)"
CARD_GRADIENT = "linear-gradient(180deg, #23838a 0%, #456f73 55%, #5f6a6b 100%)"

pio.templates["retailpulse"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=12, color=INK),
    paper_bgcolor="white", plot_bgcolor="white",
    colorway=[TEAL, TEAL_LIGHT, "#00acc1", "#4dd0e1", MUTED, "#006064", "#5f6a6b", RED],
    xaxis=dict(showgrid=False, linecolor=AXIS, tickfont=dict(color=INK_2), title_font=dict(color=INK_2),
               zeroline=False, ticks=""),
    yaxis=dict(gridcolor=GRID, linecolor=AXIS, showline=False, tickfont=dict(color=INK_2),
               title_font=dict(color=INK_2), zeroline=False, ticks=""),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                font=dict(color=INK_2), title_text=""),
    hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(family=FONT, color=INK, size=12)),
    margin=dict(l=10, r=20, t=90, b=10),
    barcornerradius=4, bargap=0.3,
    title=dict(font=dict(family=TITLE_FONT, size=16, color=INK, weight=400), x=0, xanchor="left",
               yref="container", y=1, yanchor="top", pad=dict(t=14)),
))
pio.templates.default = "retailpulse"

st.set_page_config(page_title="RetailPulse | Customer & Sales Intelligence", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&family=Roboto:wght@300;400;500;700&display=swap');
  .stApp {{ background: linear-gradient(180deg, #5a9fa5 0%, #cfe4e7 30%, #e3eff0 100%); }}
  .block-container {{ padding-top: 4.5rem; max-width: 1400px; background: #eeeeee; }}
  html, body, .stApp, p, label, div {{ font-family: {FONT}; }}
  h1, h2, h3 {{ font-family: {TITLE_FONT}; color: {INK}; }}
  .rp-header {{ background: {HEADER_GRADIENT}; padding: 26px 28px 20px; margin: 0 -1rem 1.2rem; }}
  .rp-header .title {{ font-family: {TITLE_FONT}; font-weight: 700; font-size: 1.75rem; color: #ffffff; }}
  .rp-header .sub {{ font-family: {FONT}; font-size: 0.9rem; color: #f1f1f1; margin-top: 4px; }}
  .kpi {{ background: #ffffff; border: 1px solid #dcdcdc; border-radius: 10px;
          box-shadow: 0 2px 4px rgba(0,0,0,0.18); padding: 14px 16px; height: 100%; text-align: center; }}
  .kpi .label {{ font-family: {FONT}; color: {INK_2}; font-size: 0.9rem; font-weight: 400; margin-bottom: 2px; }}
  .kpi .value {{ font-family: {FONT}; color: {INK}; font-size: 1.9rem; font-weight: 300; line-height: 1.2; }}
  .kpi .delta {{ font-family: {FONT}; font-size: 0.8rem; margin-top: 4px; color: {INK_2}; }}
  .kpi .up {{ color: {GOOD_TEXT}; }} .kpi .down {{ color: {RED}; }}
  [data-testid="stColumn"]:nth-child(4n+2) .kpi, [data-testid="stColumn"]:nth-child(4n+3) .kpi {{
      background: {CARD_GRADIENT}; border-color: #9fb3b5; }}
  [data-testid="stColumn"]:nth-child(4n+2) .kpi .label, [data-testid="stColumn"]:nth-child(4n+3) .kpi .label,
  [data-testid="stColumn"]:nth-child(4n+2) .kpi .value, [data-testid="stColumn"]:nth-child(4n+3) .kpi .value,
  [data-testid="stColumn"]:nth-child(4n+2) .kpi .delta, [data-testid="stColumn"]:nth-child(4n+3) .kpi .delta,
  [data-testid="stColumn"]:nth-child(4n+2) .kpi .delta span, [data-testid="stColumn"]:nth-child(4n+3) .kpi .delta span {{
      color: #ffffff; }}
  .note {{ color: {INK_2}; font-size: 0.85rem; }}
  [data-testid="stWidgetLabel"] p {{ color: {INK}; font-family: {FONT}; }}
  div[data-baseweb="select"] > div, div[data-baseweb="input"], div[data-baseweb="input"] > div {{
      background-color: #cdeff3 !important; border-color: #cdeff3 !important; color: {INK}; }}
  [data-testid="stTabs"] button p {{ font-family: {TITLE_FONT}; font-size: 0.95rem; color: {INK}; }}
  [data-testid="stExpander"] summary p {{ font-family: {TITLE_FONT}; color: {INK}; }}
</style>""", unsafe_allow_html=True)


def gbp(x: float) -> str:
    a = abs(x)
    if a >= 1e6:
        return f"£{x / 1e6:.2f}M"
    if a >= 1e3:
        return f"£{x / 1e3:.1f}k"
    return f"£{x:,.0f}"


def kpi(col, label: str, value: str, delta: float | None = None, good_when_up: bool = True,
        delta_label: str = "vs previous period"):
    d = ""
    if delta is not None and np.isfinite(delta):
        good = (delta >= 0) == good_when_up
        arrow = "▲" if delta >= 0 else "▼"
        d = f'<div class="delta"><span class="{"up" if good else "down"}">{arrow} {abs(delta):.1f}%</span> {delta_label}</div>'
    col.markdown(f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>{d}</div>',
                 unsafe_allow_html=True)


def show(fig, height=420):
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


# ---------------------------------------------------------------- data
if not SALES_PARQUET.exists():
    st.error("Processed data not found. Run `python scripts/run_analysis.py` from the project root first.")
    st.stop()


@st.cache_data(show_spinner="Loading data ...")
def load():
    return load_processed()


sales_all, cancels_all = load()
min_d, max_d = sales_all["invoice_date"].min().date(), sales_all["invoice_date"].max().date()
countries_all = sales_all.groupby("country")["revenue"].sum().sort_values(ascending=False).index.tolist()

# ---------------------------------------------------------------- header + filters (one row)
st.markdown('<div class="rp-header"><div class="title">RetailPulse · Customer & Sales Intelligence</div>'
            '<div class="sub">UK online gift & homeware wholesaler · Online Retail II dataset · '
            'net merchandise sales (postage, fees and cancellations removed)</div></div>', unsafe_allow_html=True)
st.write("")
f1, f2, f3 = st.columns([1.3, 2.4, 1])
date_range = f1.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
countries = f2.multiselect("Countries", countries_all, placeholder="All countries")
exclude_uk = f3.toggle("Exclude United Kingdom", value=False)

start, end = (date_range if isinstance(date_range, tuple) and len(date_range) == 2 else (min_d, max_d))
start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end) + pd.Timedelta(days=1)


def apply_filters(df: pd.DataFrame, s: pd.Timestamp, e: pd.Timestamp) -> pd.DataFrame:
    m = (df["invoice_date"] >= s) & (df["invoice_date"] < e)
    if countries:
        m &= df["country"].isin(countries)
    if exclude_uk:
        m &= df["country"] != "United Kingdom"
    return df[m]


sales = apply_filters(sales_all, start_ts, end_ts)
cancels = apply_filters(cancels_all, start_ts, end_ts)
if sales.empty:
    st.warning("No sales match these filters.")
    st.stop()

span = end_ts - start_ts
prev_sales = apply_filters(sales_all, start_ts - span, start_ts)
prev_cancels = apply_filters(cancels_all, start_ts - span, start_ts)
has_prev = prev_sales["invoice_date"].min() <= start_ts - span + pd.Timedelta(days=7) if not prev_sales.empty else False

filter_key = (str(start), str(end), tuple(countries), exclude_uk)


@st.cache_data(show_spinner="Scoring customers ...")
def cached_rfm(key):
    return A.rfm(sales)


@st.cache_data(show_spinner="Mining product baskets ...")
def cached_rules(key):
    try:
        return A.basket_rules(sales, min_support=0.008, min_lift=2)
    except Exception:
        return pd.DataFrame(columns=["if_bought", "also_buys", "support", "confidence", "lift"])


@st.cache_data(show_spinner=False)
def cached_cohorts(key):
    return A.cohort_retention(sales)


# ---------------------------------------------------------------- KPI row
k = A.kpis(sales)
kp = A.kpis(prev_sales) if has_prev else None
cancel_rate = -cancels["revenue"].sum() / sales["revenue"].sum() * 100
prev_cancel_rate = (-prev_cancels["revenue"].sum() / prev_sales["revenue"].sum() * 100) if has_prev else None
chg = lambda a, b: (a / b - 1) * 100 if b else None  # noqa: E731

c = st.columns(5)
kpi(c[0], "Net revenue", gbp(k["revenue"]), chg(k["revenue"], kp["revenue"]) if kp else None)
kpi(c[1], "Orders", f"{k['orders']:,}", chg(k["orders"], kp["orders"]) if kp else None)
kpi(c[2], "Active customers", f"{k['customers']:,}", chg(k["customers"], kp["customers"]) if kp else None)
kpi(c[3], "Average order value", f"£{k['aov']:,.0f}", chg(k["aov"], kp["aov"]) if kp else None)
kpi(c[4], "Cancellation rate (value)", f"{cancel_rate:.1f}%",
    (cancel_rate - prev_cancel_rate) / prev_cancel_rate * 100 if prev_cancel_rate else None,
    good_when_up=False)
if not has_prev:
    st.caption("Change vs previous period is shown when the data covers an equal-length period before the selected range.")
st.write("")

tabs = st.tabs(["Overview", "Customers", "Retention", "Products", "Basket", "Returns", "Markets", "Pricing"])

# ---------------------------------------------------------------- 1 Overview
with tabs[0]:
    m = A.monthly_trend(sales)
    fig = go.Figure(go.Scatter(
        x=m["month"], y=m["revenue"], mode="lines+markers", line=dict(color=TEAL, width=2),
        marker=dict(size=7, line=dict(color="white", width=2)), fill="tozeroy",
        fillcolor="rgba(0,131,143,0.08)", customdata=np.stack([m["orders"], m["customers"], m["aov"]], -1),
        hovertemplate="<b>%{x|%b %Y}</b><br>Revenue £%{y:,.0f}<br>Orders %{customdata[0]:,}"
                      "<br>Customers %{customdata[1]:,}<br>AOV £%{customdata[2]:,.0f}<extra></extra>"))
    fig.update_layout(title="Monthly revenue", hovermode="x unified", yaxis_tickprefix="£",
                      yaxis_tickformat="~s")
    fig.update_xaxes(showspikes=True, spikecolor=AXIS, spikethickness=1, spikedash="solid")
    if m["partial_month"].iloc[-1] and m["month"].iloc[-1] == sales_all["month"].max():
        fig.add_annotation(x=m["month"].iloc[-1], y=m["revenue"].iloc[-1], text="partial month",
                           showarrow=False, yshift=14, font=dict(color=INK_2, size=11))
    show(fig, 400)

    left, right = st.columns(2)
    with left:
        heat = A.revenue_by_weekday_hour(sales)
        heat = heat.loc[:, heat.sum() > 0]
        fig = px.imshow(heat, color_continuous_scale=SEQ, aspect="auto",
                        labels=dict(x="Hour", y="", color="Revenue"))
        fig.update_traces(hovertemplate="%{y} %{x}:00<br>£%{z:,.0f}<extra></extra>")
        fig.update_layout(title="When orders are placed (revenue by weekday and hour)",
                          coloraxis_colorbar=dict(tickprefix="£", tickformat="~s", outlinewidth=0))
        show(fig, 360)
    with right:
        drivers = A.yoy_drivers(sales)
        if drivers.shape[1] == 3:
            rows = [("Revenue", "revenue", gbp), ("Active customers", "customers", lambda v: f"{v:,.0f}"),
                    ("Orders per customer", "orders_per_customer", lambda v: f"{v:.2f}"),
                    ("Average order value", "aov", lambda v: f"£{v:,.0f}")]
            y0, y1 = drivers.columns[:2]
            st.markdown(f"**Revenue drivers, {y0} vs {y1}** "
                        f"<span class='note'>(Dec-Nov years, customers with an ID)</span>", unsafe_allow_html=True)
            cc = st.columns(2)
            for i, (lab, key, fmt) in enumerate(rows):
                kpi(cc[i % 2], lab, fmt(drivers.loc[key, y1]), drivers.loc[key, "change_pct"],
                    delta_label=f"vs {y0} ({fmt(drivers.loc[key, y0])})")
                if i % 2 == 1:
                    st.write("")
        else:
            st.info("Select a range that covers both Dec 2009 - Nov 2010 and Dec 2010 - Nov 2011 "
                    "to compare the two full years.")

# ---------------------------------------------------------------- 2 Customers
with tabs[1]:
    rfm = cached_rfm(filter_key)
    if "R" not in rfm:
        st.info("Not enough identified customers for segmentation.")
    else:
        seg = A.segment_summary(rfm)
        top20 = A.share_from_top(rfm["monetary"])
        c = st.columns(4)
        kpi(c[0], "Identified customers", f"{len(rfm):,}")
        kpi(c[1], "Revenue from top 20% of customers", f"{top20:.0f}%")
        champ = seg.set_index("segment")
        kpi(c[2], "Champions + Loyal share of revenue",
            f"{champ.reindex(['Champions', 'Loyal'])['revenue_share'].sum():.0f}%")
        kpi(c[3], "One-time buyers", f"{(rfm['frequency'] == 1).mean() * 100:.0f}%")
        st.write("")

        fig = go.Figure()
        fig.add_bar(y=seg["segment"], x=seg["customer_share"], orientation="h", name="Share of customers",
                    marker_color=TEAL, hovertemplate="%{y}<br>%{x:.1f}% of customers<extra></extra>")
        fig.add_bar(y=seg["segment"], x=seg["revenue_share"], orientation="h", name="Share of revenue",
                    marker_color=TEAL_LIGHT, hovertemplate="%{y}<br>%{x:.1f}% of revenue<extra></extra>")
        fig.update_layout(title="RFM segments: share of customers vs share of revenue", barmode="group",
                          yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
                          xaxis=dict(ticksuffix="%", showgrid=True, gridcolor=GRID), bargap=0.25, bargroupgap=0.08)
        show(fig, 480)

        st.markdown("**Segment profile and recommended action**")
        actions = {
            "Champions": "Reward; early access to new ranges; ask for referrals",
            "Loyal": "Upsell higher-value lines; loyalty pricing tiers",
            "Potential Loyalists": "Membership offer; recommend best-sellers",
            "New": "Onboarding sequence; second-order incentive",
            "Promising": "Brand awareness; free-shipping threshold",
            "Need Attention": "Limited-time offers based on past purchases",
            "About to Sleep": "Reactivation email with popular products",
            "At Risk": "Personal outreach; win-back discount",
            "Can't Lose Them": "Account manager call; find out why they stopped",
            "Hibernating": "Low-cost re-engagement only; suppress from paid campaigns",
        }
        clv = A.clv_by_segment(rfm).set_index("segment")
        tbl = seg.set_index("segment").join(clv[["historical_clv", "annual_value"]])
        tbl["action"] = tbl.index.map(actions)
        st.dataframe(
            tbl[["customers", "customer_share", "revenue_share", "avg_recency_days", "avg_orders",
                 "historical_clv", "annual_value", "action"]],
            width="stretch",
            column_config={
                "customers": st.column_config.NumberColumn("Customers", format="%d"),
                "customer_share": st.column_config.NumberColumn("% customers", format="%.1f%%"),
                "revenue_share": st.column_config.ProgressColumn("% revenue", format="%.1f%%", min_value=0, max_value=100),
                "avg_recency_days": st.column_config.NumberColumn("Avg days since last order", format="%.0f"),
                "avg_orders": st.column_config.NumberColumn("Avg orders", format="%.1f"),
                "historical_clv": st.column_config.NumberColumn("Avg lifetime revenue", format="£%.0f"),
                "annual_value": st.column_config.NumberColumn("Median revenue / year", format="£%.0f"),
                "action": st.column_config.TextColumn("Recommended action", width="large"),
            })

        with st.expander("Check: K-Means clusters on log R, F, M (unsupervised)"):
            cl = A.kmeans_clusters(rfm)
            st.dataframe(cl, width="stretch", hide_index=True,
                         column_config={"monetary": st.column_config.NumberColumn("Median spend", format="£%.0f"),
                                        "revenue": st.column_config.NumberColumn("Revenue", format="£%.0f"),
                                        "revenue_share": st.column_config.NumberColumn("% revenue", format="%.1f%%")})

# ---------------------------------------------------------------- 3 Retention
with tabs[2]:
    rfm = cached_rfm(filter_key)
    gaps = A.purchase_gaps(sales)
    cohorts = cached_cohorts(filter_key)
    c = st.columns(4)
    m1 = cohorts[1].iloc[:-1].mean() if 1 in cohorts.columns else np.nan
    kpi(c[0], "Avg month-1 retention", f"{m1:.0f}%" if np.isfinite(m1) else "n/a")
    kpi(c[1], "Median days between orders", f"{gaps.median():.0f}" if len(gaps) else "n/a")
    kpi(c[2], f"Customers inactive > {CHURN_DAYS} days", f"{(rfm['recency'] > CHURN_DAYS).mean() * 100:.0f}%")
    risk = A.at_risk_customers(rfm, top_n=500) if "M" in rfm else pd.DataFrame()
    kpi(c[3], "High-value customers lapsed", f"{len(risk):,}  ·  {gbp(risk['monetary'].sum()) if len(risk) else '£0'}")
    st.write("")

    r = cohorts.drop(columns="cohort_size").loc[:, 0:12]
    r.index = [f"{d:%b %Y} (n={int(n):,})" for d, n in zip(r.index, cohorts["cohort_size"])]
    z = r.copy()
    z[0] = np.nan  # month 0 is always 100%; keep it out of the colour scale
    fig = go.Figure(go.Heatmap(
        z=z.values, x=[f"M{i}" for i in r.columns], y=r.index, colorscale=SEQ,
        text=np.where(np.isnan(r.values), "", np.vectorize(lambda v: f"{v:.0f}")(np.nan_to_num(r.values))),
        texttemplate="%{text}", textfont=dict(size=10), xgap=2, ygap=2,
        hovertemplate="Cohort %{y}<br>%{x}: %{z:.1f}% retained<extra></extra>",
        colorbar=dict(ticksuffix="%", outlinewidth=0)))
    fig.update_layout(title="Cohort retention: % of each first-purchase month that bought again",
                      yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"))
    show(fig, 640)

    left, right = st.columns([1, 1])
    with left:
        fig = go.Figure(go.Histogram(x=gaps.clip(upper=365), xbins=dict(start=0, end=370, size=10),
                                     marker_color=TEAL, hovertemplate="%{x} days<br>%{y} customers<extra></extra>"))
        fig.add_vline(x=CHURN_DAYS, line=dict(color=INK, width=1),
                      annotation_text=f"{CHURN_DAYS}-day churn rule", annotation_position="top right")
        fig.update_layout(title="Median days between orders (repeat customers)", bargap=0.1,
                          xaxis_title="Days (365+ grouped)", yaxis_title="Customers")
        show(fig, 380)
    with right:
        st.markdown("**High-value customers who have stopped buying** <span class='note'>"
                    f"(top 40% by spend, no order in {CHURN_DAYS}+ days)</span>", unsafe_allow_html=True)
        st.dataframe(risk, width="stretch", hide_index=True, height=330,
                     column_config={"customer_id": st.column_config.NumberColumn("Customer", format="%d"),
                                    "recency": st.column_config.NumberColumn("Days inactive"),
                                    "frequency": st.column_config.NumberColumn("Orders"),
                                    "monetary": st.column_config.NumberColumn("Lifetime revenue", format="£%.0f")})
        st.download_button("Download win-back list (CSV)", risk.to_csv(index=False), "win_back_list.csv")

# ---------------------------------------------------------------- 4 Products
with tabs[3]:
    products = A.product_performance(sales)
    abc = A.abc_summary(products).set_index("abc_class")
    c = st.columns(4)
    kpi(c[0], "Products sold", f"{len(products):,}")
    if "A" in abc.index:
        kpi(c[1], "A-class products (80% of revenue)", f"{abc.loc['A', 'products']:,}  ·  {abc.loc['A', 'product_share']:.0f}% of range")
    if "C" in abc.index:
        kpi(c[2], "C-class tail (last 5% of revenue)", f"{abc.loc['C', 'products']:,}  ·  {abc.loc['C', 'product_share']:.0f}% of range")
    kpi(c[3], "Revenue from top 20% of products", f"{A.share_from_top(products['revenue']):.0f}%")
    st.write("")

    n = st.slider("Number of products", 5, 30, 15)
    rank_by = st.radio("Rank by", ["revenue", "units", "customers"], horizontal=True,
                       format_func=str.capitalize)
    t = products.nlargest(n, rank_by)
    fig = go.Figure(go.Bar(
        y=t["description"].str.title(), x=t[rank_by], orientation="h", marker_color=TEAL,
        customdata=np.stack([t["revenue"], t["units"], t["customers"], t["abc_class"]], -1),
        hovertemplate="<b>%{y}</b><br>Revenue £%{customdata[0]:,.0f}<br>Units %{customdata[1]:,}"
                      "<br>Customers %{customdata[2]:,}<br>Class %{customdata[3]}<extra></extra>"))
    fig.update_layout(title=f"Top {n} products by {rank_by}", yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
                      xaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="£" if rank_by == "revenue" else "",
                                 tickformat="~s"))
    show(fig, max(380, 26 * n + 80))

    mix = A.product_mix_change(sales)
    if {2010, 2011}.issubset(mix.columns):
        mix = mix.sort_values("change")
        fig = go.Figure(go.Bar(
            y=mix["description"].str.title(), x=mix["change"], orientation="h",
            marker_color=[TEAL if v >= 0 else RED for v in mix["change"]],
            customdata=np.stack([mix[2010], mix[2011]], -1),
            hovertemplate="<b>%{y}</b><br>FY2010 £%{customdata[0]:,.0f}<br>FY2011 £%{customdata[1]:,.0f}"
                          "<br>Change £%{x:,.0f}<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=AXIS, width=1))
        fig.update_layout(title="Biggest winners and losers, FY2011 vs FY2010",
                          yaxis=dict(gridcolor="rgba(0,0,0,0)"),
                          xaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="£", tickformat="~s"))
        show(fig, 560)

    with st.expander("Seasonal products (≥60% of FY2011 revenue earned Sep-Nov)"):
        s = A.seasonal_products(sales)
        st.dataframe(s[s["seasonal"]].head(100), width="stretch", hide_index=True,
                     column_config={"revenue": st.column_config.NumberColumn("FY2011 revenue", format="£%.0f"),
                                    "peak_rev": st.column_config.NumberColumn("Sep-Nov revenue", format="£%.0f"),
                                    "peak_share": st.column_config.NumberColumn("% in Sep-Nov", format="%.0f%%")})

# ---------------------------------------------------------------- 5 Basket
with tabs[4]:
    rules = cached_rules(filter_key)
    basket = A.basket_size_trend(sales)
    c = st.columns(3)
    kpi(c[0], "Product pairs found (lift ≥ 2)", f"{len(rules):,}")
    kpi(c[1], "Avg distinct products per order", f"{basket['avg_distinct_products'].mean():.1f}")
    kpi(c[2], "Avg units per order", f"{basket['avg_units'].mean():.0f}")
    st.write("")
    if rules.empty:
        st.info("Not enough orders in this selection to find reliable product pairs.")
    else:
        q = st.text_input("Find pairs for a product", placeholder="e.g. LUNCH BAG, CAKE STAND, LANTERN")
        view = rules
        if q:
            mask = (rules["if_bought"].str.contains(q.upper(), regex=False)
                    | rules["also_buys"].str.contains(q.upper(), regex=False))
            view = rules[mask]
        top = view.head(15)
        fig = go.Figure(go.Bar(
            y=(top["if_bought"].str.title() + "  →  " + top["also_buys"].str.title()), x=top["lift"],
            orientation="h", marker_color=TEAL,
            customdata=np.stack([top["confidence"] * 100, top["support"] * 100], -1),
            hovertemplate="<b>%{y}</b><br>Lift %{x:.1f}x<br>Confidence %{customdata[0]:.0f}%"
                          "<br>In %{customdata[1]:.1f}% of orders<extra></extra>"))
        fig.update_layout(title="Strongest product pairs (lift = times more likely than chance)",
                          yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
                          xaxis=dict(showgrid=True, gridcolor=GRID, ticksuffix="x"))
        show(fig, max(360, 30 * len(top) + 90))
        st.dataframe(view, width="stretch", hide_index=True,
                     column_config={"support": st.column_config.NumberColumn("Support", format="%.3f"),
                                    "confidence": st.column_config.NumberColumn("Confidence", format="%.2f"),
                                    "lift": st.column_config.NumberColumn("Lift", format="%.1f")})

# ---------------------------------------------------------------- 6 Returns
with tabs[5]:
    cs = A.cancellation_summary(sales, cancels) if len(cancels) else None
    c = st.columns(3)
    kpi(c[0], "Cancelled value", gbp(cs["cancelled_value"]) if cs else "£0")
    kpi(c[1], "Cancelled as % of ordered value", f"{cs['cancel_rate_value_pct']:.1f}%" if cs else "0%")
    kpi(c[2], "Invoices that are cancellations", f"{cs['cancel_rate_invoice_pct']:.1f}%" if cs else "0%")
    st.write("")
    if cs:
        cm = A.cancellation_monthly(sales, cancels)
        fig = go.Figure(go.Scatter(x=cm["month"], y=cm["cancel_rate_pct"], mode="lines+markers",
                                   line=dict(color=TEAL, width=2), marker=dict(size=7, line=dict(color="white", width=2)),
                                   customdata=cm["cancelled_value"],
                                   hovertemplate="<b>%{x|%b %Y}</b><br>%{y:.1f}% of sales value"
                                                 "<br>£%{customdata:,.0f} cancelled<extra></extra>"))
        fig.update_layout(title="Cancellation rate by month (% of ordered value)", yaxis_ticksuffix="%",
                          hovermode="x unified")
        show(fig, 360)
        left, right = st.columns(2)
        with left:
            tr = A.top_returned_products(sales, cancels, min_sold_value=1000)
            fig = go.Figure(go.Bar(y=tr["description"].str.title(), x=tr["returned_value"], orientation="h",
                                   marker_color=TEAL, customdata=tr["return_rate_pct"],
                                   hovertemplate="<b>%{y}</b><br>£%{x:,.0f} cancelled"
                                                 "<br>%{customdata:.0f}% of ordered value<extra></extra>"))
            fig.update_layout(title="Products with the most cancelled value",
                              yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
                              xaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="£", tickformat="~s"))
            show(fig, 500)
        with right:
            st.markdown("**Cancellation rate by country** <span class='note'>(countries with £10k+ sales)</span>",
                        unsafe_allow_html=True)
            st.dataframe(A.cancellation_by_country(sales, cancels, min_sales=10000), width="stretch",
                         hide_index=True, height=460,
                         column_config={"sold_value": st.column_config.NumberColumn("Sales", format="£%.0f"),
                                        "returned_value": st.column_config.NumberColumn("Cancelled", format="£%.0f"),
                                        "return_rate_pct": st.column_config.ProgressColumn(
                                            "Cancel rate", format="%.1f%%", min_value=0, max_value=20)})

# ---------------------------------------------------------------- 7 Markets
with tabs[6]:
    cs = A.country_summary(sales)
    intl = cs[cs["country"] != "United Kingdom"]
    c = st.columns(4)
    kpi(c[0], "Countries", f"{len(cs)}")
    uk = cs.loc[cs["country"] == "United Kingdom", "revenue_share"].sum()
    kpi(c[1], "UK share of revenue", f"{uk:.0f}%")
    if len(intl):
        kpi(c[2], "Largest market outside the UK", intl.iloc[0]["country"])
        best = intl[intl["customers"] >= 5].sort_values("revenue_per_customer", ascending=False)
        if len(best):
            kpi(c[3], "Highest revenue per customer (5+ customers)",
                f"{best.iloc[0]['country']} · {gbp(best.iloc[0]['revenue_per_customer'])}")
    st.write("")
    left, right = st.columns([1.3, 1])
    with left:
        mp = intl if len(intl) else cs
        fig = px.choropleth(mp, locations="country", locationmode="country names", color="revenue",
                            color_continuous_scale=SEQ, hover_name="country",
                            hover_data={"country": False, "revenue": ":,.0f", "customers": True, "aov": ":,.0f"})
        fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                        lataxis_range=[-50, 80], landcolor="#d9d9d9", showcountries=True, countrycolor="white")
        fig.update_layout(title="Revenue by country (UK excluded so other markets show)",
                          coloraxis_colorbar=dict(tickprefix="£", tickformat="~s", outlinewidth=0, title=""))
        show(fig, 440)
    with right:
        t = intl.head(12)
        fig = go.Figure(go.Bar(y=t["country"], x=t["revenue"], orientation="h", marker_color=TEAL,
                               customdata=np.stack([t["customers"], t["aov"]], -1),
                               hovertemplate="<b>%{y}</b><br>£%{x:,.0f}<br>%{customdata[0]} customers"
                                             "<br>AOV £%{customdata[1]:,.0f}<extra></extra>"))
        fig.update_layout(title="Top 12 markets outside the UK",
                          yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
                          xaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="£", tickformat="~s"))
        show(fig, 440)

    g = cs[(cs["rev_FY2010"] >= 10000) & (cs["rev_FY2011"] > 0)].dropna(subset=["growth_pct"]).sort_values("growth_pct")
    if len(g):
        fig = go.Figure(go.Bar(y=g["country"], x=g["growth_pct"], orientation="h",
                               marker_color=[TEAL if v >= 0 else RED for v in g["growth_pct"]],
                               customdata=np.stack([g["rev_FY2010"], g["rev_FY2011"]], -1),
                               hovertemplate="<b>%{y}</b><br>%{x:+.0f}%<br>FY2010 £%{customdata[0]:,.0f}"
                                             "<br>FY2011 £%{customdata[1]:,.0f}<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=AXIS, width=1))
        fig.update_layout(title="Revenue growth FY2011 vs FY2010 (markets with £10k+ in FY2010)",
                          yaxis=dict(gridcolor="rgba(0,0,0,0)"),
                          xaxis=dict(showgrid=True, gridcolor=GRID, ticksuffix="%"))
        show(fig, max(360, 24 * len(g) + 90))

    st.dataframe(cs, width="stretch", hide_index=True,
                 column_config={"revenue": st.column_config.NumberColumn("Revenue", format="£%.0f"),
                                "aov": st.column_config.NumberColumn("AOV", format="£%.0f"),
                                "revenue_per_customer": st.column_config.NumberColumn("Revenue / customer", format="£%.0f"),
                                "rev_FY2010": st.column_config.NumberColumn("FY2010", format="£%.0f"),
                                "rev_FY2011": st.column_config.NumberColumn("FY2011", format="£%.0f"),
                                "growth_pct": st.column_config.NumberColumn("Growth", format="%.0f%%"),
                                "revenue_share": st.column_config.NumberColumn("% revenue", format="%.1f%%")})

# ---------------------------------------------------------------- 8 Pricing
with tabs[7]:
    left, right = st.columns(2)
    with left:
        b = A.bulk_price_curve(sales)
        fig = go.Figure(go.Bar(x=b["band"].astype(str), y=b["price_index"], marker_color=TEAL,
                               customdata=np.stack([b["lines"], b["revenue"]], -1),
                               hovertemplate="%{x} units<br>Price index %{y:.0f}<br>%{customdata[0]:,} lines"
                                             "<br>£%{customdata[1]:,.0f} revenue<extra></extra>"))
        fig.add_hline(y=100, line=dict(color=INK_2, width=1), annotation_text="usual price = 100",
                      annotation_position="top right")
        fig.update_layout(title="Unit price vs quantity on the order line (100 = product's usual price)",
                          xaxis_title="Units on the line")
        show(fig, 400)
    with right:
        ov = A.order_value_distribution(sales)
        fig = go.Figure()
        fig.add_bar(x=ov["band"].astype(str), y=ov["order_share"], name="Share of orders", marker_color=TEAL,
                    hovertemplate="%{x}<br>%{y:.1f}% of orders<extra></extra>")
        fig.add_bar(x=ov["band"].astype(str), y=ov["revenue_share"], name="Share of revenue", marker_color=TEAL_LIGHT,
                    hovertemplate="%{x}<br>%{y:.1f}% of revenue<extra></extra>")
        fig.update_layout(title="Order value: share of orders vs share of revenue", barmode="group",
                          yaxis_ticksuffix="%", bargroupgap=0.08)
        show(fig, 400)
    pb = A.price_band_revenue(sales)
    fig = go.Figure(go.Bar(x=pb["band"].astype(str), y=pb["revenue"], marker_color=TEAL,
                           customdata=np.stack([pb["revenue_share"], pb["units"]], -1),
                           hovertemplate="%{x}<br>£%{y:,.0f} (%{customdata[0]:.0f}%)"
                                         "<br>%{customdata[1]:,} units<extra></extra>"))
    fig.update_layout(title="Revenue by unit price band", yaxis=dict(tickprefix="£", tickformat="~s"),
                      xaxis_title="Unit price")
    show(fig, 360)

st.markdown('<div class="note" style="margin-top:2rem">Source: Online Retail II (UCI Machine Learning Repository), '
            "1 Dec 2009 - 9 Dec 2011. Revenue = quantity × unit price on non-cancelled merchandise lines.</div>",
            unsafe_allow_html=True)
