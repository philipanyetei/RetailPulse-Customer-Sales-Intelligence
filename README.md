# RetailPulse: Customer & Sales Intelligence

An end-to-end analysis of two years of transactions (1M+ order lines, Dec 2009 – Dec 2011) from a UK online gift wholesaler. It answers eight business questions about revenue, customers, retention, products, cross-selling, returns, markets and pricing. The project produces a reproducible Python pipeline, report-ready charts and an interactive Streamlit dashboard.

**Findings and recommendations:** [reports/findings.md](reports/findings.md)

<p align="center">
  <img src="docs/screenshots/00_dashboard_overview.png" alt="RetailPulse dashboard overview" width="100%">
</p>
<p align="center"><em>The RetailPulse dashboard: £19.0M of net revenue across 39,251 orders and 5,839 customers, explored through filters, headline KPIs and eight analysis tabs.</em></p>

## Dashboard tour

### Headline KPIs and filters
![Header, filters and KPI cards](docs/screenshots/01_header_filters_kpis.png)
*Every view responds to one row of filters: date range, countries, and a toggle to exclude the UK. The KPI cards show net revenue, orders, active customers, average order value and cancellation rate, with the change against the previous period of the same length.*

### Overview: revenue, timing and growth drivers
![Monthly revenue trend](docs/screenshots/02_overview_monthly_revenue.png)
*Monthly net revenue peaks every November, and September–November brings in 37% of annual revenue. Hover over any month to see orders, customers and AOV.*

![Order timing heatmap and FY revenue drivers](docs/screenshots/03_overview_timing_and_drivers.png)
*Left: orders come in on weekday mornings and early afternoons, with almost none on Saturdays. Right: revenue split into customers × orders per customer × AOV shows that the 2.2% revenue dip came from customers ordering less often (−4.3%), not from losing customers.*

### Customers: RFM segmentation
![RFM segments](docs/screenshots/04_customers_rfm_segments.png)
*RFM scoring sorts customers into 10 behavioural segments. Champions are 14% of customers but earn 52% of revenue, and the top 20% of customers earn 77%.*

![Segment profile and recommended actions](docs/screenshots/05_customers_segment_actions.png)
*Each segment's size, revenue share, recency, order frequency and lifetime value, paired with a recommended marketing action.*

### Retention: cohorts and churn
![Cohort retention heatmap](docs/screenshots/06_retention_cohorts.png)
*Monthly cohort retention: on average only 21% of new customers buy again the next month, and customers acquired at Christmas retain worst.*

![Purchase gaps and win-back list](docs/screenshots/07_retention_winback.png)
*Repeat customers reorder about every 57 days. 653 high-value customers (£2.1M of historical revenue) have gone quiet for 90+ days, and the list downloads as a CSV for the sales team to work through.*

### Products: performance and range
![Top products](docs/screenshots/08_products_top.png)
*Top products ranked by revenue, units or customer reach. 21% of the range (A-class) earns 80% of revenue.*

![Product winners and losers](docs/screenshots/09_products_winners_losers.png)
*Year-on-year winners and losers. The White Hanging Heart T-Light Holder, the number 2 product, lost £55k, while new lines such as the Rabbit Night Light drove most of the growth.*

### Basket: products bought together
![Market basket rules](docs/screenshots/10_basket_pairs.png)
*FP-Growth association rules find products that are bought together far more often than chance (up to 32× lift). These are ready-made bundles and "complete the set" suggestions, and any product can be searched.*

### Returns: cancellations
![Cancellation trend](docs/screenshots/11_returns_trend.png)
*£716k of orders were cancelled, which is 3.6% of ordered value. The monthly trend shows when cancellations spike.*

![Cancelled products and countries](docs/screenshots/12_returns_products_countries.png)
*Products with the most cancelled value, and cancellation rate by country. Spain's 13% is more than three times the UK's.*

### Markets: international opportunity
![World map and top markets](docs/screenshots/13_markets_map.png)
*The UK earns 85% of revenue. Outside the UK, revenue comes from EIRE, the Netherlands, Germany and France, and EIRE and the Netherlands depend on a handful of very large accounts.*

![Market growth](docs/screenshots/14_markets_growth.png)
*Year-on-year growth by market: France (+56%) and Spain (+57%) are growing from broad customer bases, while Denmark fell 61%.*

### Pricing: volume and order value
![Bulk pricing and order value mix](docs/screenshots/15_pricing_bulk_and_order_value.png)
*Left: unit price falls steadily as order quantity rises, from 150% of the usual price for single units to 85% for 100+. Right: orders of £1k+ are 9% of orders but 43% of revenue.*

![Revenue by price band](docs/screenshots/16_pricing_price_bands.png)
*Revenue by unit price band shows which price points carry the business.*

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
├── docs/screenshots/         dashboard screenshots used in this README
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
