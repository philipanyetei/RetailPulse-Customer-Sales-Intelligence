"""End-to-end pipeline: clean data -> run every analysis -> save tables, charts and key metrics.

Usage:  python scripts/run_analysis.py            (reuses data/processed if present)
        python scripts/run_analysis.py --rebuild  (re-clean the raw CSV first)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from retailpulse import analysis as A  # noqa: E402
from retailpulse import charts as C  # noqa: E402
from retailpulse.config import (  # noqa: E402
    CHURN_DAYS, FIGURES_DIR, SALES_PARQUET, TABLES_DIR,
)
from retailpulse.data import build_processed, load_processed  # noqa: E402


def main(rebuild: bool) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    if rebuild or not SALES_PARQUET.exists():
        print("Cleaning raw data ...")
        quality = build_processed()
        quality.to_csv(TABLES_DIR / "00_data_quality.csv", index=False)
        print(quality.to_string(index=False))
    sales, cancels = load_processed()
    C.apply_theme()
    fig = lambda name: FIGURES_DIR / name  # noqa: E731
    tab = lambda df, name: df.to_csv(TABLES_DIR / name, index=False)  # noqa: E731
    metrics: dict = {}

    print("1. Revenue & sales performance")
    metrics["kpis"] = A.kpis(sales)
    monthly = A.monthly_trend(sales); tab(monthly, "01_monthly_trend.csv")
    drivers = A.yoy_drivers(sales); drivers.to_csv(TABLES_DIR / "01_yoy_drivers.csv")
    metrics["yoy"] = drivers.round(2).to_dict()
    heat = A.revenue_by_weekday_hour(sales); heat.to_csv(TABLES_DIR / "01_weekday_hour.csv")
    C.monthly_revenue(monthly, fig("01_monthly_revenue.png"))
    C.yoy_drivers(drivers, fig("02_yoy_drivers.png"))
    C.weekday_hour_heatmap(heat, fig("03_weekday_hour_heatmap.png"))
    full = monthly[~monthly["partial_month"]].copy()
    full["m"] = full["month"].dt.month
    metrics["sep_nov_share_pct"] = float(full.loc[full["m"].isin([9, 10, 11]), "revenue"].sum()
                                         / full["revenue"].sum() * 100)

    print("2. Customer segmentation")
    rfm = A.rfm(sales); tab(rfm, "02_rfm_customers.csv")
    seg = A.segment_summary(rfm); tab(seg, "02_segment_summary.csv")
    clusters = A.kmeans_clusters(rfm); tab(clusters, "02_kmeans_clusters.csv")
    cust_rev = sales.groupby("customer_id")["revenue"].sum()
    metrics["top20_customer_revenue_share"] = A.share_from_top(cust_rev)
    metrics["segments"] = seg.set_index("segment")[["customers", "customer_share", "revenue_share"]].round(1).to_dict("index")
    C.rfm_segments(seg, fig("04_rfm_segments.png"))

    print("3. Retention & churn")
    cohorts = A.cohort_retention(sales); cohorts.to_csv(TABLES_DIR / "03_cohort_retention.csv")
    gaps = A.purchase_gaps(sales)
    at_risk = A.at_risk_customers(rfm); tab(at_risk, "03_at_risk_customers.csv")
    clv = A.clv_by_segment(rfm); tab(clv, "03_clv_by_segment.csv")
    metrics.update(A.repeat_purchase_stats(rfm))
    metrics["median_days_between_orders"] = float(gaps.median())
    metrics["month1_retention_avg_pct"] = float(cohorts[1].iloc[:-1].mean())
    metrics["at_risk_value_customers"] = int(((rfm["M"] >= 4) & rfm["churned"]).sum())
    metrics["at_risk_value_revenue"] = float(rfm.loc[(rfm["M"] >= 4) & rfm["churned"], "monetary"].sum())
    C.cohort_heatmap(cohorts, fig("05_cohort_retention.png"))
    C.purchase_gap_hist(gaps, CHURN_DAYS, fig("06_purchase_gaps.png"))

    print("4. Product performance")
    products = A.product_performance(sales); tab(products, "04_product_performance.csv")
    abc = A.abc_summary(products); tab(abc, "04_abc_summary.csv")
    seasonal = A.seasonal_products(sales); tab(seasonal, "04_seasonal_products.csv")
    mix = A.product_mix_change(sales); tab(mix, "04_product_mix_change.csv")
    metrics["abc"] = abc.set_index("abc_class")[["products", "product_share", "revenue_share"]].round(1).to_dict("index")
    metrics["top20_product_revenue_share"] = A.share_from_top(products["revenue"])
    metrics["seasonal_products"] = int(seasonal["seasonal"].sum())
    metrics["seasonal_revenue_share_pct"] = float(seasonal.loc[seasonal["seasonal"], "revenue"].sum()
                                                  / seasonal["revenue"].sum() * 100)
    C.pareto_curves(A.pareto(cust_rev), A.pareto(products["revenue"]), fig("07_pareto.png"))
    C.top_products(products, fig("08_top_products.png"))
    C.product_mix_change(mix, fig("09_product_mix_change.png"))

    print("5. Market basket (FP-Growth)")
    rules = A.basket_rules(sales); tab(rules, "05_basket_rules.csv")
    basket = A.basket_size_trend(sales); tab(basket, "05_basket_size_trend.csv")
    metrics["basket_rules_found"] = len(rules)
    metrics["avg_distinct_products_per_order"] = float(basket["avg_distinct_products"].mean())
    C.basket_rules_chart(rules, fig("10_basket_rules.png"))

    print("6. Returns & cancellations")
    cm = A.cancellation_monthly(sales, cancels); tab(cm, "06_cancellation_monthly.csv")
    tr = A.top_returned_products(sales, cancels); tab(tr, "06_top_returned_products.csv")
    cc = A.cancellation_by_country(sales, cancels); tab(cc, "06_cancellation_by_country.csv")
    metrics["cancellations"] = A.cancellation_summary(sales, cancels)
    C.cancel_rate_monthly(cm, fig("11_cancellation_rate.png"))
    C.top_returned(tr, fig("12_top_returned_products.png"))

    print("7. International markets")
    countries = A.country_summary(sales); tab(countries, "07_country_summary.csv")
    metrics["uk_revenue_share_pct"] = float(countries.loc[countries["country"] == "United Kingdom", "revenue_share"].sum())
    C.international_revenue(countries, fig("13_international_revenue.png"))
    C.country_growth(countries, fig("14_country_growth.png"))

    print("8. Pricing & order behaviour")
    bulk = A.bulk_price_curve(sales); tab(bulk, "08_bulk_price_curve.csv")
    ov = A.order_value_distribution(sales); tab(ov, "08_order_value_distribution.csv")
    pb = A.price_band_revenue(sales); tab(pb, "08_price_band_revenue.csv")
    C.bulk_price_curve(bulk, fig("15_bulk_pricing.png"))
    C.order_value_mix(ov, fig("16_order_value_mix.png"))

    with open(TABLES_DIR / "key_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2, default=float)
    print(f"\nDone. Figures -> {FIGURES_DIR}\nTables  -> {TABLES_DIR}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true")
    main(parser.parse_args().rebuild)
