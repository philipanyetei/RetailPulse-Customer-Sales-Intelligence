# RetailPulse: Customer & Sales Intelligence

An end-to-end analysis of two years of transactions (1M+ order lines, Dec 2009 – Dec 2011) from a UK online gift wholesaler. It answers eight business questions about revenue, customers, retention, products, cross-selling, returns, markets and pricing. The project produces a reproducible Python pipeline, report-ready charts and an interactive Streamlit dashboard.

**Findings and recommendations:** [reports/findings.md](reports/findings.md)

![Monthly revenue](reports/figures/01_monthly_revenue.png)

## Business questions

| # | Problem | Analysis |
|---|---|---|
| 1 | What drives revenue, and how seasonal is it? | Monthly trend; YoY split into customers × orders per customer × AOV; weekday × hour heatmap |
| 2 | Which customers matter most? | RFM segmentation (10 segments), K-Means check, Pareto |
| 3 | Are customers coming back? | Monthly cohort retention, gaps between purchases, 90-day churn, lapsed high-value list |
| 4 | Which products drive the business? | ABC classification, top products, seasonal lines, YoY product winners and losers |
| 5 | What do customers buy together? | FP-Growth association rules (support, confidence, lift) |
| 6 | How much do cancellations cost? | Cancellation rate by month, product and country |
| 7 | Where should we grow outside the UK? | Revenue, customers, AOV and growth by country |
| 8 | How does order size affect price and revenue? | Bulk price curve, order value mix, price bands |

## Project structure

```
├── data/
│   ├── raw/                  online_retail_II.csv (not committed)
│   └── processed/            sales.parquet, cancellations.parquet (generated)
├── src/retailpulse/
│   ├── config.py             paths and business rules (non-product codes, churn window, fiscal year)
│   ├── data.py               load, clean, match cancellations to sales, write parquet
│   ├── analysis.py           one function per business question, all return DataFrames
│   └── charts.py             matplotlib house style and report charts
├── scripts/
│   └── run_analysis.py       pipeline: clean → analyse → save tables, charts, key metrics
├── dashboard/
│   └── app.py                Streamlit + Plotly interactive dashboard
├── reports/
│   ├── figures/              16 report charts (PNG)
│   ├── tables/               result tables (CSV) + key_metrics.json
│   └── findings.md           business findings and recommendations
├── .streamlit/config.toml    dashboard theme
└── requirements.txt
```

## Getting started

```bash
pip install -r requirements.txt

# 1. Put online_retail_II.csv in data/raw/
#    (UCI Machine Learning Repository: "Online Retail II")

# 2. Clean the data and run every analysis (about 1-2 minutes)
python scripts/run_analysis.py --rebuild

# 3. Open the dashboard
streamlit run dashboard/app.py
```

## Dashboard

There are filters for date range and countries, and a toggle to exclude the UK. Every chart and KPI updates with the filters. The KPI cards compare against the previous period of the same length.

| Tab | Contents |
|---|---|
| Overview | Monthly revenue, weekday × hour heatmap, FY revenue drivers |
| Customers | RFM segments, segment profile with recommended action, K-Means check |
| Retention | Cohort heatmap, gaps between purchases, downloadable win-back list |
| Products | Top-N by revenue, units or customers; YoY winners and losers; seasonal lines |
| Basket | Product-pair search, strongest associations |
| Returns | Cancellation rate trend, by product and by country |
| Markets | World map, top international markets, growth by country |
| Pricing | Bulk price curve, order value mix, price bands |

## Cleaning rules

| Rule | Lines affected |
|---|---|
| Exact duplicate rows removed | 34,335 |
| Cancellations (invoice starts with `C`) moved to a separate table | 19,104 |
| Bad-debt adjustments (invoice starts with `A`) removed | 6 |
| Non-merchandise codes removed (POST, DOT, M, BANK CHARGES, AMAZONFEE, gift vouchers, TEST…) | 5,821 |
| Zero or negative price or quantity removed | — |
| Sales lines cancelled in full by an exactly matching cancellation removed (£602k) | 6,180 |
| One canonical description per stock code | — |

Lines without a Customer ID (22%) count toward revenue and product analyses but not toward customer analyses.

## Tools

pandas · NumPy · PyArrow · scikit-learn (K-Means) · mlxtend (FP-Growth) · matplotlib · Plotly · Streamlit
