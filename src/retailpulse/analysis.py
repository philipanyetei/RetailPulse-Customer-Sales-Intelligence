"""Business analyses. Every function takes clean data and returns a DataFrame or dict.

Sections follow the business problems:
1 revenue & sales performance   2 RFM segmentation      3 retention & churn
4 product performance           5 market basket         6 returns & cancellations
7 international markets         8 pricing & order behaviour
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CHURN_DAYS, FULL_FISCAL_YEARS

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _orders(sales: pd.DataFrame) -> pd.DataFrame:
    """One row per invoice."""
    return (sales.groupby("invoice")
            .agg(customer_id=("customer_id", "first"), country=("country", "first"),
                 invoice_date=("invoice_date", "first"), month=("month", "first"),
                 fiscal_year=("fiscal_year", "first"), revenue=("revenue", "sum"),
                 items=("quantity", "sum"), lines=("stock_code", "nunique"))
            .reset_index())


# 1. Revenue & sales performance ------------------------------------------------

def kpis(sales: pd.DataFrame) -> dict:
    orders = sales["invoice"].nunique()
    revenue = sales["revenue"].sum()
    return {
        "revenue": revenue,
        "orders": orders,
        "customers": sales["customer_id"].nunique(),
        "aov": revenue / orders if orders else 0.0,
        "units": int(sales["quantity"].sum()),
        "products": sales["stock_code"].nunique(),
        "countries": sales["country"].nunique(),
    }


def monthly_trend(sales: pd.DataFrame) -> pd.DataFrame:
    m = (sales.groupby("month")
         .agg(revenue=("revenue", "sum"), orders=("invoice", "nunique"),
              customers=("customer_id", "nunique"))
         .reset_index())
    m["aov"] = m["revenue"] / m["orders"]
    m["partial_month"] = m["month"] == sales["month"].max()
    return m


def yoy_drivers(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue = active customers x orders per customer x average order value (known customers only)."""
    known = sales[sales["customer_id"].notna() & sales["fiscal_year"].isin(FULL_FISCAL_YEARS)]
    rows = []
    for fy, g in known.groupby("fiscal_year"):
        customers = g["customer_id"].nunique()
        orders = g["invoice"].nunique()
        revenue = g["revenue"].sum()
        rows.append({"fiscal_year": f"FY{fy}", "revenue": revenue, "customers": customers,
                     "orders": orders, "orders_per_customer": orders / customers,
                     "aov": revenue / orders})
    out = pd.DataFrame(rows).set_index("fiscal_year").T
    out["change_pct"] = (out.iloc[:, 1] / out.iloc[:, 0] - 1) * 100
    return out


def revenue_by_weekday_hour(sales: pd.DataFrame) -> pd.DataFrame:
    p = sales.pivot_table(index="weekday", columns="hour", values="revenue", aggfunc="sum")
    return p.reindex([d for d in WEEKDAYS if d in p.index]).fillna(0)


# 2. Customer segmentation -------------------------------------------------------

SEGMENT_MAP = {
    r"[1-2][1-2]": "Hibernating",
    r"[1-2][3-4]": "At Risk",
    r"[1-2]5": "Can't Lose Them",
    r"3[1-2]": "About to Sleep",
    r"33": "Need Attention",
    r"[3-4][4-5]": "Loyal",
    r"41": "Promising",
    r"51": "New",
    r"[4-5][2-3]": "Potential Loyalists",
    r"5[4-5]": "Champions",
}
SEGMENT_ORDER = ["Champions", "Loyal", "Potential Loyalists", "New", "Promising",
                 "Need Attention", "About to Sleep", "At Risk", "Can't Lose Them", "Hibernating"]


def rfm(sales: pd.DataFrame, snapshot: pd.Timestamp | None = None) -> pd.DataFrame:
    known = sales[sales["customer_id"].notna()]
    snapshot = snapshot or known["invoice_date"].max() + pd.Timedelta(days=1)
    r = (known.groupby("customer_id")
         .agg(last_purchase=("invoice_date", "max"), first_purchase=("invoice_date", "min"),
              frequency=("invoice", "nunique"), monetary=("revenue", "sum"),
              country=("country", "first"))
         .reset_index())
    r["recency"] = (snapshot - r["last_purchase"]).dt.days
    r["tenure_days"] = (snapshot - r["first_purchase"]).dt.days
    if len(r) < 5:
        r["segment"] = "Unscored"
        return r
    r["R"] = pd.qcut(r["recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    r["F"] = pd.qcut(r["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    r["M"] = pd.qcut(r["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    r["segment"] = (r["R"].astype(str) + r["F"].astype(str)).replace(SEGMENT_MAP, regex=True)
    r["churned"] = r["recency"] > CHURN_DAYS
    return r


def segment_summary(rfm_df: pd.DataFrame) -> pd.DataFrame:
    s = (rfm_df.groupby("segment")
         .agg(customers=("customer_id", "count"), revenue=("monetary", "sum"),
              avg_recency_days=("recency", "mean"), avg_orders=("frequency", "mean"),
              avg_revenue=("monetary", "mean"))
         .reindex([x for x in SEGMENT_ORDER if x in rfm_df["segment"].unique()]))
    s["customer_share"] = s["customers"] / s["customers"].sum() * 100
    s["revenue_share"] = s["revenue"] / s["revenue"].sum() * 100
    return s.reset_index()


def kmeans_clusters(rfm_df: pd.DataFrame, k: int = 4, seed: int = 42) -> pd.DataFrame:
    """Unsupervised check on the rule-based segments: K-Means on log-scaled R, F, M."""
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    X = np.log1p(rfm_df[["recency", "frequency", "monetary"]].clip(lower=0))
    labels = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(
        StandardScaler().fit_transform(X))
    out = rfm_df.assign(cluster=labels)
    prof = (out.groupby("cluster")
            .agg(customers=("customer_id", "count"), recency=("recency", "median"),
                 frequency=("frequency", "median"), monetary=("monetary", "median"),
                 revenue=("monetary", "sum")))
    prof["revenue_share"] = prof["revenue"] / prof["revenue"].sum() * 100
    return prof.sort_values("monetary", ascending=False).reset_index()


def pareto(values: pd.Series) -> pd.DataFrame:
    """Cumulative share of total for entities sorted largest first."""
    v = values.sort_values(ascending=False).reset_index(drop=True)
    return pd.DataFrame({
        "entity_share": (np.arange(1, len(v) + 1) / len(v)) * 100,
        "value_share": v.cumsum() / v.sum() * 100,
    })


def share_from_top(values: pd.Series, top_pct: float = 20) -> float:
    p = pareto(values)
    return float(p.loc[p["entity_share"] <= top_pct, "value_share"].max())


# 3. Retention & churn ------------------------------------------------------------

def cohort_retention(sales: pd.DataFrame) -> pd.DataFrame:
    known = sales[sales["customer_id"].notna()][["customer_id", "month"]].drop_duplicates()
    first = known.groupby("customer_id")["month"].min().rename("cohort")
    known = known.join(first, on="customer_id")
    known["period"] = ((known["month"].dt.year - known["cohort"].dt.year) * 12
                       + (known["month"].dt.month - known["cohort"].dt.month))
    counts = known.pivot_table(index="cohort", columns="period", values="customer_id",
                               aggfunc="nunique")
    retention = counts.div(counts[0], axis=0) * 100
    retention.insert(0, "cohort_size", counts[0])
    return retention


def repeat_purchase_stats(rfm_df: pd.DataFrame) -> dict:
    return {
        "one_time_share": float((rfm_df["frequency"] == 1).mean() * 100),
        "churned_share": float(rfm_df["churned"].mean() * 100),
    }


def purchase_gaps(sales: pd.DataFrame) -> pd.Series:
    """Median days between consecutive orders, per repeat customer."""
    o = (sales[sales["customer_id"].notna()]
         .groupby(["customer_id", "invoice"])["invoice_date"].min()
         .reset_index().sort_values(["customer_id", "invoice_date"]))
    o["gap"] = o.groupby("customer_id")["invoice_date"].diff().dt.days
    return o.dropna(subset=["gap"]).groupby("customer_id")["gap"].median()


def at_risk_customers(rfm_df: pd.DataFrame, top_n: int = 50) -> pd.DataFrame:
    """Customers in the top 40% by spend who have stopped buying."""
    valuable = rfm_df["M"] >= 4
    return (rfm_df[valuable & rfm_df["churned"]]
            .sort_values("monetary", ascending=False)
            .head(top_n)[["customer_id", "country", "segment", "recency", "frequency", "monetary"]])


def clv_by_segment(rfm_df: pd.DataFrame) -> pd.DataFrame:
    """Historical value plus a simple annualised value (revenue / tenure in years)."""
    r = rfm_df.assign(tenure_years=(rfm_df["tenure_days"].clip(lower=90) / 365))
    r["annual_value"] = r["monetary"] / r["tenure_years"]
    return (r.groupby("segment")
            .agg(customers=("customer_id", "count"), historical_clv=("monetary", "mean"),
                 annual_value=("annual_value", "median"))
            .reindex([x for x in SEGMENT_ORDER if x in r["segment"].unique()])
            .reset_index())


# 4. Product performance ---------------------------------------------------------

def product_performance(sales: pd.DataFrame) -> pd.DataFrame:
    p = (sales.groupby(["stock_code", "description"])
         .agg(revenue=("revenue", "sum"), units=("quantity", "sum"),
              orders=("invoice", "nunique"), customers=("customer_id", "nunique"),
              avg_price=("price", "median"))
         .reset_index().sort_values("revenue", ascending=False))
    cum = p["revenue"].cumsum() / p["revenue"].sum() * 100
    p["abc_class"] = np.select([cum <= 80, cum <= 95], ["A", "B"], "C")
    return p.reset_index(drop=True)


def abc_summary(products: pd.DataFrame) -> pd.DataFrame:
    s = products.groupby("abc_class").agg(products=("stock_code", "count"), revenue=("revenue", "sum"))
    s["product_share"] = s["products"] / s["products"].sum() * 100
    s["revenue_share"] = s["revenue"] / s["revenue"].sum() * 100
    return s.reset_index()


def seasonal_products(sales: pd.DataFrame, threshold: float = 60) -> pd.DataFrame:
    """Share of each product's FY2011 revenue earned in Sep-Nov (the pre-Christmas peak)."""
    fy = sales[sales["fiscal_year"] == FULL_FISCAL_YEARS[-1]]
    peak = fy["invoice_date"].dt.month.isin([9, 10, 11])
    t = (fy.assign(peak_rev=fy["revenue"].where(peak, 0))
         .groupby(["stock_code", "description"])
         .agg(revenue=("revenue", "sum"), peak_rev=("peak_rev", "sum")).reset_index())
    t["peak_share"] = t["peak_rev"] / t["revenue"] * 100
    t["seasonal"] = t["peak_share"] >= threshold
    return t.sort_values("revenue", ascending=False)


def product_mix_change(sales: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    a, b = FULL_FISCAL_YEARS
    p = (sales[sales["fiscal_year"].isin([a, b])]
         .pivot_table(index="description", columns="fiscal_year", values="revenue",
                      aggfunc="sum", fill_value=0))
    p["change"] = p[b] - p[a]
    p = p.sort_values("change")
    return pd.concat([p.head(n), p.tail(n)]).reset_index()


# 5. Market basket ---------------------------------------------------------------

def basket_rules(sales: pd.DataFrame, top_products: int = 300,
                 min_support: float = 0.01, min_lift: float = 3) -> pd.DataFrame:
    from mlxtend.frequent_patterns import association_rules, fpgrowth

    top = sales.groupby("stock_code")["invoice"].nunique().nlargest(top_products).index
    lines = sales[sales["stock_code"].isin(top)][["invoice", "stock_code"]].drop_duplicates()
    basket = (lines.assign(v=True)
              .pivot_table(index="invoice", columns="stock_code", values="v",
                           aggfunc="any", fill_value=False).astype(bool))
    itemsets = fpgrowth(basket, min_support=min_support, use_colnames=True, max_len=2)
    try:
        rules = association_rules(itemsets, num_itemsets=len(basket), metric="lift",
                                  min_threshold=min_lift)
    except TypeError:
        rules = association_rules(itemsets, metric="lift", min_threshold=min_lift)

    names = sales.drop_duplicates("stock_code").set_index("stock_code")["description"]
    label = lambda s: " + ".join(names.get(c, c) for c in sorted(s))
    rules["if_bought"] = rules["antecedents"].apply(label)
    rules["also_buys"] = rules["consequents"].apply(label)
    # A->B and B->A share the same lift; keep the direction with the higher confidence.
    rules["pair"] = rules.apply(lambda r: frozenset(r["antecedents"] | r["consequents"]), axis=1)
    rules = rules.sort_values("confidence", ascending=False).drop_duplicates("pair")
    return (rules[["if_bought", "also_buys", "support", "confidence", "lift"]]
            .sort_values(["lift", "confidence"], ascending=False).reset_index(drop=True))


def basket_size_trend(sales: pd.DataFrame) -> pd.DataFrame:
    o = _orders(sales)
    return o.groupby("month").agg(avg_distinct_products=("lines", "mean"),
                                  avg_units=("items", "mean")).reset_index()


# 6. Returns & cancellations -----------------------------------------------------

# Cancellation rate = cancelled value / (net sales + cancelled value): the share of ordered value
# that was cancelled. Net sales already exclude lines reversed in full (see data.matched_reversals).

def cancellation_monthly(sales: pd.DataFrame, cancels: pd.DataFrame) -> pd.DataFrame:
    net = sales.groupby("month")["revenue"].sum()
    lost = -cancels.groupby("month")["revenue"].sum()
    out = pd.DataFrame({"net_revenue": net, "cancelled_value": lost}).fillna(0)
    out["gross_revenue"] = out["net_revenue"] + out["cancelled_value"]
    out["cancel_rate_pct"] = out["cancelled_value"] / out["gross_revenue"] * 100
    return out.reset_index()


def cancellation_summary(sales: pd.DataFrame, cancels: pd.DataFrame) -> dict:
    lost = float(-cancels["revenue"].sum())
    return {
        "cancelled_value": lost,
        "cancel_rate_value_pct": lost / (sales["revenue"].sum() + lost) * 100,
        "cancelled_invoices": int(cancels["invoice"].nunique()),
        "cancel_rate_invoice_pct": float(cancels["invoice"].nunique()
                                         / (cancels["invoice"].nunique() + sales["invoice"].nunique()) * 100),
    }


def top_returned_products(sales: pd.DataFrame, cancels: pd.DataFrame, n: int = 15,
                          min_sold_value: float = 5000) -> pd.DataFrame:
    sold = sales.groupby(["stock_code", "description"])["revenue"].sum().rename("sold_value")
    ret = (-cancels.groupby(["stock_code", "description"])["revenue"].sum()).rename("returned_value")
    t = pd.concat([sold, ret], axis=1).fillna(0).reset_index()
    t["return_rate_pct"] = t["returned_value"] / (t["sold_value"] + t["returned_value"]).replace(0, np.nan) * 100
    return t[t["sold_value"] >= min_sold_value].sort_values("returned_value", ascending=False).head(n)


def cancellation_by_country(sales: pd.DataFrame, cancels: pd.DataFrame, min_sales: float = 50000) -> pd.DataFrame:
    sold = sales.groupby("country")["revenue"].sum().rename("sold_value")
    ret = (-cancels.groupby("country")["revenue"].sum()).rename("returned_value")
    t = pd.concat([sold, ret], axis=1).fillna(0)
    t["return_rate_pct"] = t["returned_value"] / (t["sold_value"] + t["returned_value"]) * 100
    return t[t["sold_value"] >= min_sales].sort_values("return_rate_pct", ascending=False).reset_index()


# 7. International markets -------------------------------------------------------

def country_summary(sales: pd.DataFrame) -> pd.DataFrame:
    a, b = FULL_FISCAL_YEARS
    c = (sales.groupby("country")
         .agg(revenue=("revenue", "sum"), orders=("invoice", "nunique"),
              customers=("customer_id", "nunique")))
    c["aov"] = c["revenue"] / c["orders"]
    c["revenue_per_customer"] = c["revenue"] / c["customers"].replace(0, np.nan)
    fy = sales[sales["fiscal_year"].isin([a, b])].pivot_table(
        index="country", columns="fiscal_year", values="revenue", aggfunc="sum", fill_value=0)
    c[f"rev_FY{a}"] = fy[a]
    c[f"rev_FY{b}"] = fy[b]
    c["growth_pct"] = (fy[b] / fy[a].replace(0, np.nan) - 1) * 100
    c["revenue_share"] = c["revenue"] / c["revenue"].sum() * 100
    return c.sort_values("revenue", ascending=False).reset_index()


# 8. Pricing & order behaviour ---------------------------------------------------

QTY_BANDS = [0, 1, 5, 11, 23, 47, 99, np.inf]
QTY_LABELS = ["1", "2-5", "6-11", "12-23", "24-47", "48-99", "100+"]


def bulk_price_curve(sales: pd.DataFrame) -> pd.DataFrame:
    """Unit price relative to the product's median price, by quantity on the line."""
    med = sales.groupby("stock_code")["price"].transform("median")
    t = sales.assign(price_index=sales["price"] / med * 100,
                     band=pd.cut(sales["quantity"], QTY_BANDS, labels=QTY_LABELS))
    return (t.groupby("band", observed=True)
            .agg(price_index=("price_index", "mean"), lines=("invoice", "size"),
                 revenue=("revenue", "sum")).reset_index())


def order_value_distribution(sales: pd.DataFrame) -> pd.DataFrame:
    o = _orders(sales)
    bins = [0, 100, 250, 500, 1000, 2500, 5000, np.inf]
    labels = ["<£100", "£100-250", "£250-500", "£500-1k", "£1k-2.5k", "£2.5k-5k", "£5k+"]
    o["band"] = pd.cut(o["revenue"], bins, labels=labels)
    d = o.groupby("band", observed=False).agg(orders=("invoice", "count"), revenue=("revenue", "sum"))
    d["order_share"] = d["orders"] / d["orders"].sum() * 100
    d["revenue_share"] = d["revenue"] / d["revenue"].sum() * 100
    return d.reset_index()


def price_band_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    bins = [0, 1, 2, 3, 5, 10, np.inf]
    labels = ["<£1", "£1-2", "£2-3", "£3-5", "£5-10", "£10+"]
    t = sales.assign(band=pd.cut(sales["price"], bins, labels=labels))
    d = t.groupby("band", observed=False).agg(revenue=("revenue", "sum"), units=("quantity", "sum"))
    d["revenue_share"] = d["revenue"] / d["revenue"].sum() * 100
    return d.reset_index()
