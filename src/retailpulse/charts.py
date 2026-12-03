"""Static report charts (matplotlib) in one consistent house style.

Colour rules: one series = blue; two series = blue + orange (colourblind-safe pair);
de-emphasis = gray; magnitude = single-hue blue ramp; up/down = blue/red.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

INK, INK_2 = "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, RED = "#257de0", "#f47230", "#ec4647"
MUTED = "#bdbdbd"
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SEQ_CMAP = LinearSegmentedColormap.from_list("seq_blue", ["#f4f8fe"] + BLUE_RAMP)


def apply_theme() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "axes.labelcolor": INK_2, "axes.labelsize": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.8,
        "xtick.color": INK_2, "ytick.color": INK_2,
        "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "legend.fontsize": 9.5,
        "lines.linewidth": 2,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.25,
    })


def gbp(x, _=None) -> str:
    a = abs(x)
    if a >= 1e6:
        return f"£{x / 1e6:.1f}M"
    if a >= 1e3:
        return f"£{x / 1e3:.0f}k"
    return f"£{x:,.0f}"


def pct(x, _=None) -> str:
    return f"{x:.0f}%"


def _frame(title: str, subtitle: str, figsize=(11, 5.5), ncols=1, nrows=1, **kw):
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, **kw)
    fig.text(0.0, 1.06, title, fontsize=15, fontweight="bold", color=INK, ha="left", va="bottom",
             transform=fig.transFigure)
    fig.text(0.0, 1.015, subtitle, fontsize=10.5, color=INK_2, ha="left", va="bottom",
             transform=fig.transFigure)
    return fig, axes


def _save(fig, path: Path, source: str = "Source: Online Retail II (UCI), Dec 2009 - Dec 2011") -> Path:
    fig.text(0.0, -0.04, source, fontsize=8.5, color=INK_2, ha="left", transform=fig.transFigure)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def _hbar(ax, labels, values, color=BLUE, fmt=gbp, label_values=True):
    y = np.arange(len(labels))
    ax.barh(y, values, color=color, height=0.62)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    if label_values:
        pad = max(values) * 0.01
        for yi, v in zip(y, values):
            ax.text(v + pad, yi, fmt(v), va="center", fontsize=8.5, color=INK_2)
        ax.set_xlim(0, max(values) * 1.12)


def _short(s: str, n: int = 38) -> str:
    s = str(s).title()
    return s if len(s) <= n else s[: n - 1] + "…"


# 1. Revenue ---------------------------------------------------------------------

def monthly_revenue(m: pd.DataFrame, path: Path) -> Path:
    full = m[~m["partial_month"]]
    fig, ax = _frame("Monthly revenue peaks every November",
                     "Net merchandise revenue by month. Dec 2011 excluded (only 9 days of data).")
    ax.fill_between(full["month"], full["revenue"], color=BLUE, alpha=0.08, linewidth=0)
    ax.plot(full["month"], full["revenue"], color=BLUE, marker="o", markersize=4)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(gbp))
    ax.set_ylim(0, full["revenue"].max() * 1.18)
    ax.grid(axis="x", visible=False)
    for _, r in full.loc[full.groupby(full["month"].dt.year)["revenue"].idxmax()].iterrows():
        if r["month"].month == 11:
            ax.annotate(f"{r['month']:%b %Y}\n{gbp(r['revenue'])}", (r["month"], r["revenue"]),
                        xytext=(0, 10), textcoords="offset points", ha="center",
                        fontsize=9, color=INK, fontweight="bold")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    return _save(fig, path)


def yoy_drivers(d: pd.DataFrame, path: Path) -> Path:
    metrics = [("revenue", "Revenue", gbp), ("customers", "Active customers", lambda x, _=None: f"{x:,.0f}"),
               ("orders_per_customer", "Orders per customer", lambda x, _=None: f"{x:.2f}"),
               ("aov", "Average order value", lambda x, _=None: f"£{x:,.0f}")]
    years = [c for c in d.columns if c.startswith("FY")]
    fig, axes = _frame("What moved revenue between the two full years",
                       f"{years[0]} (Dec 2009 - Nov 2010) vs {years[1]} (Dec 2010 - Nov 2011), customers with an ID",
                       figsize=(12, 4.2), ncols=4)
    for ax, (key, name, fmt) in zip(axes, metrics):
        vals = d.loc[key, years].astype(float).values
        ax.bar([0, 1], vals, color=[MUTED, BLUE], width=0.6)
        ax.set_xticks([0, 1], years)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(False)
        ax.set_title(name, fontsize=11, loc="left", color=INK, pad=14)
        for i, v in enumerate(vals):
            ax.text(i, v, fmt(v), ha="center", va="bottom", fontsize=9.5, color=INK)
        chg = d.loc[key, "change_pct"]
        ax.text(1, vals.max() * 1.13, f"{chg:+.1f}%", ha="center", fontsize=11, fontweight="bold",
                color="#006c10" if chg >= 0 else RED)
        ax.set_ylim(0, vals.max() * 1.28)
    return _save(fig, path)


def weekday_hour_heatmap(p: pd.DataFrame, path: Path) -> Path:
    p = p.loc[:, p.sum() > 0]
    fig, ax = _frame("Orders arrive on weekday mornings and early afternoons",
                     "Revenue by day of week and hour placed. Saturday has almost no orders.",
                     figsize=(11, 4.2))
    im = ax.imshow(p.values, cmap=SEQ_CMAP, aspect="auto")
    ax.set_xticks(range(p.shape[1]), [f"{h:02d}:00" for h in p.columns], fontsize=8.5)
    ax.set_yticks(range(p.shape[0]), p.index)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01, format=mticker.FuncFormatter(gbp))
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=INK_2, labelsize=8.5)
    return _save(fig, path)


# 2. Customers -------------------------------------------------------------------

def rfm_segments(s: pd.DataFrame, path: Path) -> Path:
    fig, ax = _frame("A small group of customers earns most of the revenue",
                     "Share of customers vs share of revenue for each RFM segment", figsize=(11, 6))
    y = np.arange(len(s))
    h = 0.38
    ax.barh(y - h / 2 - 0.01, s["customer_share"], height=h, color=BLUE, label="Share of customers")
    ax.barh(y + h / 2 + 0.01, s["revenue_share"], height=h, color=ORANGE, label="Share of revenue")
    ax.set_yticks(y, s["segment"])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(pct))
    for yi, v in zip(y, s["revenue_share"]):
        ax.text(v + 0.5, yi + h / 2, f"{v:.0f}%", va="center", fontsize=8.5, color=INK_2)
    ax.legend(loc="lower right", ncols=2)
    return _save(fig, path)


def pareto_curves(cust: pd.DataFrame, prod: pd.DataFrame, path: Path) -> Path:
    fig, axes = _frame("Revenue is concentrated in a few customers and products",
                       "Cumulative share of revenue, entities ranked largest first",
                       figsize=(11, 4.6), ncols=2)
    for ax, df, name in zip(axes, [cust, prod], ["customers", "products"]):
        ax.plot(df["entity_share"], df["value_share"], color=BLUE)
        ax.plot([0, 100], [0, 100], color=AXIS, linewidth=1)
        top = float(df.loc[df["entity_share"] <= 20, "value_share"].max())
        ax.axvline(20, color=INK_2, linewidth=0.8)
        ax.scatter([20], [top], color=BLUE, s=40, zorder=3, edgecolor="white", linewidth=2)
        ax.annotate(f"Top 20% of {name}\n= {top:.0f}% of revenue", (20, top), xytext=(14, -38),
                    textcoords="offset points", fontsize=9.5, color=INK, fontweight="bold")
        ax.set_xlabel(f"% of {name}")
        ax.set_ylabel("% of revenue")
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(pct))
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(pct))
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 102)
    return _save(fig, path)


def cohort_heatmap(ret: pd.DataFrame, path: Path, periods: int = 12) -> Path:
    r = ret.drop(columns="cohort_size").loc[:, 1:periods]
    r = r.iloc[:-1]  # drop the last (partial) cohort month
    fig, ax = _frame("Most new customers do not come back the next month",
                     "Share of each monthly cohort that purchased again, by months since first purchase. "
                     "Dec 2009 includes customers active before the data starts.",
                     figsize=(11, 7.5))
    im = ax.imshow(r.values, cmap=SEQ_CMAP, aspect="auto", vmin=0, vmax=np.nanpercentile(r.values, 98))
    ax.set_xticks(range(r.shape[1]), [f"M{c}" for c in r.columns])
    labels = [f"{c:%b %Y}  (n={int(n):,})" for c, n in zip(r.index, ret["cohort_size"].iloc[:-1])]
    ax.set_yticks(range(r.shape[0]), labels, fontsize=8.5)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    thr = np.nanpercentile(r.values, 70)
    for i in range(r.shape[0]):
        for j in range(r.shape[1]):
            v = r.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.5,
                        color="white" if v > thr else INK)
    ax.set_xlabel("Months since first purchase (values are % retained)")
    return _save(fig, path)


def purchase_gap_hist(gaps: pd.Series, churn_days: int, path: Path) -> Path:
    fig, ax = _frame("How long repeat customers wait between orders",
                     "Median days between orders per repeat customer", figsize=(11, 4.6))
    ax.hist(gaps.clip(upper=365), bins=np.arange(0, 370, 10), color=BLUE, rwidth=0.88)
    med = gaps.median()
    share_within = (gaps <= churn_days).mean() * 100
    for x, txt in [(med, f"Median {med:.0f} days"),
                   (churn_days, f"{churn_days}-day churn rule\n({share_within:.0f}% reorder within it)")]:
        ax.axvline(x, color=INK, linewidth=1)
        ax.text(x + 4, ax.get_ylim()[1] * 0.92, txt, fontsize=9, color=INK, va="top")
    ax.set_xlabel("Days between orders (365+ grouped at the right)")
    ax.set_ylabel("Customers")
    ax.grid(axis="x", visible=False)
    return _save(fig, path)


# 4. Products --------------------------------------------------------------------

def top_products(p: pd.DataFrame, path: Path, n: int = 15) -> Path:
    t = p.head(n)
    fig, ax = _frame(f"Top {n} products by revenue",
                     "Net merchandise revenue, Dec 2009 - Dec 2011", figsize=(11, 6))
    _hbar(ax, [_short(d) for d in t["description"]], t["revenue"].values)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(gbp))
    return _save(fig, path)


def product_mix_change(mc: pd.DataFrame, path: Path) -> Path:
    mc = mc.sort_values("change")
    fig, ax = _frame("Biggest product winners and losers year on year",
                     "Change in revenue, FY2011 vs FY2010 (top 10 each way)", figsize=(11, 7))
    colors = [BLUE if v >= 0 else RED for v in mc["change"]]
    y = np.arange(len(mc))
    ax.barh(y, mc["change"], color=colors, height=0.62)
    ax.set_yticks(y, [_short(d) for d in mc["description"]], fontsize=9)
    ax.axvline(0, color=AXIS, linewidth=1)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(gbp))
    for yi, v in zip(y, mc["change"]):
        ax.text(v + (np.sign(v) * mc["change"].abs().max() * 0.01), yi, gbp(v), va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5, color=INK_2)
    lim = mc["change"].abs().max() * 1.2
    ax.set_xlim(-lim, lim)
    return _save(fig, path)


def basket_rules_chart(rules: pd.DataFrame, path: Path, n: int = 12) -> Path:
    t = rules.drop_duplicates(subset=["lift"]).head(n)
    labels = [f"{_short(a, 30)}  →  {_short(b, 30)}" for a, b in zip(t["if_bought"], t["also_buys"])]
    fig, ax = _frame("Products customers buy together",
                     "Strongest product pairs by lift (how many times more likely than chance). "
                     "Label shows confidence.", figsize=(11, 6.5))
    _hbar(ax, labels, t["lift"].values, fmt=lambda v, _=None: f"{v:.0f}x", label_values=False)
    for yi, (v, c) in enumerate(zip(t["lift"], t["confidence"])):
        ax.text(v + t["lift"].max() * 0.01, yi, f"{v:.0f}x · {c:.0%} conf.", va="center",
                fontsize=8.5, color=INK_2)
    ax.set_xlim(0, t["lift"].max() * 1.2)
    ax.set_xlabel("Lift")
    return _save(fig, path)


# 6. Returns ---------------------------------------------------------------------

def cancel_rate_monthly(c: pd.DataFrame, path: Path) -> Path:
    c = c.iloc[:-1]
    fig, ax = _frame("Cancellations as a share of sales value",
                     "Cancelled value as % of ordered value (net sales + cancellations), by month", figsize=(11, 4.6))
    ax.plot(c["month"], c["cancel_rate_pct"], color=BLUE, marker="o", markersize=4)
    avg = c["cancelled_value"].sum() / c["gross_revenue"].sum() * 100
    ax.axhline(avg, color=INK_2, linewidth=0.8)
    ax.text(c["month"].iloc[0], avg, f" Average {avg:.1f}%", va="bottom", fontsize=9, color=INK_2)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_ylim(0, c["cancel_rate_pct"].max() * 1.2)
    ax.grid(axis="x", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    return _save(fig, path)


def top_returned(t: pd.DataFrame, path: Path) -> Path:
    fig, ax = _frame("Products with the most cancelled value",
                     "Value of cancelled lines; label shows cancelled value as % of ordered value",
                     figsize=(11, 6))
    _hbar(ax, [_short(d) for d in t["description"]], t["returned_value"].values, label_values=False)
    for yi, (v, r) in enumerate(zip(t["returned_value"], t["return_rate_pct"])):
        ax.text(v + t["returned_value"].max() * 0.01, yi, f"{gbp(v)} · {r:.0f}%", va="center",
                fontsize=8.5, color=INK_2)
    ax.set_xlim(0, t["returned_value"].max() * 1.2)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(gbp))
    return _save(fig, path)


# 7. Markets ---------------------------------------------------------------------

def international_revenue(c: pd.DataFrame, path: Path, n: int = 12) -> Path:
    uk_share = float(c.loc[c["country"] == "United Kingdom", "revenue_share"].sum())
    t = c[c["country"] != "United Kingdom"].head(n)
    fig, ax = _frame(f"Outside the UK: top {n} markets by revenue",
                     f"The UK accounts for {uk_share:.0f}% of revenue and is left out so the other markets can be compared",
                     figsize=(11, 5.5))
    _hbar(ax, t["country"].tolist(), t["revenue"].values)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(gbp))
    return _save(fig, path)


def country_growth(c: pd.DataFrame, path: Path, min_rev: float = 50000) -> Path:
    t = c[(c["rev_FY2010"] >= min_rev / 2) & (c["revenue"] >= min_rev)].dropna(subset=["growth_pct"])
    t = t.sort_values("growth_pct")
    fig, ax = _frame("Revenue growth by market",
                     f"FY2011 vs FY2010, markets with at least {gbp(min_rev)} revenue", figsize=(11, 6.5))
    y = np.arange(len(t))
    ax.barh(y, t["growth_pct"], color=[BLUE if v >= 0 else RED for v in t["growth_pct"]], height=0.62)
    ax.set_yticks(y, t["country"])
    ax.axvline(0, color=AXIS, linewidth=1)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:+.0f}%"))
    for yi, v in zip(y, t["growth_pct"]):
        ax.text(v + (2 if v >= 0 else -2), yi, f"{v:+.0f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5, color=INK_2)
    span = t["growth_pct"].max() - min(t["growth_pct"].min(), 0)
    ax.set_xlim(min(t["growth_pct"].min(), 0) - span * 0.1, t["growth_pct"].max() + span * 0.1)
    return _save(fig, path)


# 8. Pricing ---------------------------------------------------------------------

def bulk_price_curve(b: pd.DataFrame, path: Path) -> Path:
    fig, ax = _frame("Bigger order lines get lower unit prices",
                     "Average unit price as % of the product's usual price, by quantity on the order line",
                     figsize=(11, 4.6))
    x = np.arange(len(b))
    ax.bar(x, b["price_index"], color=BLUE, width=0.6)
    ax.axhline(100, color=INK_2, linewidth=0.8)
    ax.text(len(b) - 0.5, 101, "Usual price = 100", ha="right", va="bottom", fontsize=9, color=INK_2)
    for xi, v in zip(x, b["price_index"]):
        ax.text(xi, v + 1, f"{v:.0f}", ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(x, b["band"].astype(str))
    ax.set_xlabel("Units on the order line")
    ax.set_ylim(0, max(b["price_index"].max(), 100) * 1.18)
    ax.grid(axis="x", visible=False)
    return _save(fig, path)


def order_value_mix(d: pd.DataFrame, path: Path) -> Path:
    fig, ax = _frame("Large wholesale orders bring in a disproportionate share of revenue",
                     "Share of orders vs share of revenue, by order value", figsize=(11, 4.8))
    x = np.arange(len(d))
    w = 0.38
    ax.bar(x - w / 2 - 0.01, d["order_share"], width=w, color=BLUE, label="Share of orders")
    ax.bar(x + w / 2 + 0.01, d["revenue_share"], width=w, color=ORANGE, label="Share of revenue")
    ax.set_xticks(x, d["band"].astype(str))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(pct))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", ncols=2)
    return _save(fig, path)
