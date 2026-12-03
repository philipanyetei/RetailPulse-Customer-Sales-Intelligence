# RetailPulse: findings and recommendations

**Data:** Online Retail II (UCI). Every transaction of a UK online gift and homeware wholesaler, 1 Dec 2009 to 9 Dec 2011. 1,067,371 raw lines; 997,158 net sales lines after cleaning.
**Revenue** means net merchandise revenue: quantity × unit price, excluding postage, fees, vouchers, cancellations and orders that were cancelled in full.
**Years** run December to November: FY2010 is Dec 2009 – Nov 2010 and FY2011 is Dec 2010 – Nov 2011. This lets two complete years be compared like for like.

## Headline numbers

| Metric | Value |
|---|---|
| Net revenue | £19.04M |
| Orders | 39,251 |
| Identified customers | 5,839 |
| Average order value | £485 |
| Countries | 43 (UK = 85% of revenue) |
| Products sold | 4,886 |

---

## 1. Revenue is flat, and fewer repeat orders are why
![](figures/01_monthly_revenue.png)
![](figures/02_yoy_drivers.png)

- Revenue from identified customers fell **2.2%** (£8.15M → £7.97M) between FY2010 and FY2011.
- **Active customers rose 1.4%** and **AOV rose 0.8%**, but **orders per customer fell 4.3%** (4.27 → 4.09). The decline comes from customers ordering less often, not from losing customers or smaller baskets.
- The business is strongly seasonal: **Sep–Nov brings in 37% of revenue**, and November is the peak month in both years (£1.4M–£1.5M).
- Orders come in on weekdays between 10:00 and 16:00. Saturday has almost no orders (£10k in two years), and Sunday trading is about half a weekday.

**Recommendation:** Treat purchase frequency as the main growth lever. Run replenishment reminders timed to each customer's usual reorder cycle (median 57 days), and plan stock, staffing and campaigns so they are fully ready before September.

## 2. 20% of customers earn 77% of revenue
![](figures/04_rfm_segments.png)
![](figures/07_pareto.png)

- **Champions** (14% of customers) earn **52% of revenue**. **Loyal** customers (20%) earn another **28%**. Together that is 34% of customers and 80% of revenue.
- **Hibernating** is the largest segment (26% of customers) but earns only 4% of revenue.
- A K-Means clustering on log-scaled R, F and M finds the same structure independently. One cluster of 1,179 customers (median 13 orders, £4.9k spend) earns 74% of revenue.

**Recommendation:** Give Champions and Loyal customers named account management and early access to new ranges. Keep paid re-engagement spend away from Hibernating customers; email only.

## 3. Retention is the biggest risk
![](figures/05_cohort_retention.png)
![](figures/06_purchase_gaps.png)

- On average, only **21%** of a new monthly cohort buys again in the following month.
- **28%** of customers have bought only once. **51%** have not ordered in the last 90 days.
- **653 customers in the top 40% by spend have lapsed**: £2.12M of historical revenue. The list is in `tables/03_at_risk_customers.csv` and can be downloaded from the dashboard.
- Customers acquired in December 2010 retained worst (9% came back the next month), because many were one-off Christmas buyers.

**Recommendation:** Work through the lapsed high-value list with personal outreach first. Send a second-order offer within 30–45 days of a customer's first purchase, especially for buyers acquired in the Q4 peak.

## 4. A small part of the range earns most of the revenue
![](figures/08_top_products.png)
![](figures/09_product_mix_change.png)

- **A-class:** 1,050 products (21% of the range) earn **80% of revenue**.
- **C-class:** 2,559 products (52% of the range) earn only **5%**.
- 669 products earn 60% or more of their revenue in Sep–Nov. They account for 15% of FY2011 revenue.
- The top sellers are the Regency Cakestand 3 Tier (£323k), White Hanging Heart T-Light Holder (£249k) and Jumbo Bag Red Retrospot (£179k).
- The White Hanging Heart, the number 2 product, lost **£55k (−36%)** year on year. Most of the biggest gainers are new lines (Rabbit Night Light, Spotty Bunting, Jumbo Bag Vintage Doily).

**Recommendation:** Review the C-class tail for delisting or clearance. Protect stock of A-class lines before the peak. Find out why the White Hanging Heart is declining (price, competition or substitution).

## 5. Some products are almost always bought together
![](figures/10_basket_rules.png)

- An average order has **25 distinct products**, typical of wholesale baskets.
- FP-Growth found **478 product pairs** with lift ≥ 3. The strongest are colour or design variants of the same item. For example, 77% of orders with Red Spotty Paper Cups also have the matching Plates (lift 27.5×). Pink and Blue Polkadot Cups go together at 32×.

**Recommendation:** Sell these pairs as bundles or "complete the set" packs, and add them to the site as "frequently bought together" suggestions. The full rule list is in `tables/05_basket_rules.csv`.

## 6. Cancellations are 3.6% of ordered value
![](figures/11_cancellation_rate.png)
![](figures/12_top_returned_products.png)

- **£716k cancelled**, which is **3.6% of ordered value** and **16% of invoices**. Many of these invoices are small corrections.
- **Spain has a 13% cancellation rate**, more than three times the UK's 3.7%. Denmark (6%) and France (5.6%) are also above average.
- Some products are cancelled far more often than average: Fairy Cake Flannel (26%), White Cherry Lights (28%), Colour Glass Star T-Light Holder (15%).
- Data note: 6,180 sales lines worth £602k were cancelled in full by an exact matching cancellation and are excluded from net revenue. Without this step, two cancelled bulk orders (Paper Craft Little Birdie, Medium Ceramic Storage Jar) would wrongly appear among the top products.

**Recommendation:** Look into the Spanish accounts and the high-cancellation products. Check whether product descriptions, packaging or delivery are the cause.

## 7. Revenue depends heavily on the UK
![](figures/13_international_revenue.png)
![](figures/14_country_growth.png)

- The UK accounts for 85% of revenue. The largest markets outside the UK are EIRE (£606k, only 3 customers), Netherlands (£546k, 22 customers), Germany (£380k) and France (£296k).
- **France grew 56%** and **Spain 57%**, both with broad customer bases (93 and 38 customers). **Australia grew 363%**, but from a small base of 15 customers. The UK was flat (−0.3%).
- **Denmark fell 61%**, EIRE fell 26% and Sweden fell 24%. EIRE and the Netherlands each depend on a handful of very large accounts.

**Recommendation:** Put European expansion effort into France and Germany, which already have many customers and are growing. Assign account managers to the few accounts that make up most of the EIRE and Netherlands revenue.

## 8. Buyers already get bulk discounts
![](figures/15_bulk_pricing.png)
![](figures/16_order_value_mix.png)

- Unit price falls steadily as order-line quantity grows. Single units sell at **150%** of a product's usual price; lines of 100+ units sell at **85%**.
- Orders of **£1k or more are 9% of orders but 43% of revenue**. Orders under £250 are 43% of orders but only 11% of revenue.

**Recommendation:** Publish clear volume price tiers, and set a minimum order value or a free-delivery threshold around £250. This would move small orders up toward the wholesale bands.

---

## Method

| Problem | Python tools |
|---|---|
| Cleaning and reconciling cancellations | pandas (matching each cancellation to the sale it reverses) |
| Revenue trend and YoY drivers | pandas (revenue split into customers × orders per customer × AOV) |
| Customer segmentation | RFM quintile scoring (pandas `qcut`) plus K-Means (scikit-learn) as a check |
| Retention and churn | Monthly cohort matrix, gaps between purchases, 90-day churn rule |
| Product performance | ABC / Pareto analysis, seasonality share, YoY mix change |
| Market basket | FP-Growth and association rules (mlxtend) |
| Charts and dashboard | matplotlib (static report charts), Plotly and Streamlit (interactive dashboard) |

**Limitations**
- 22% of sales lines have no Customer ID. They count toward revenue but not toward customer analyses.
- Recency and the 90-day churn rule are measured from 9 Dec 2011.
- The Dec 2009 cohort includes customers who were already buying before the data starts.
- The data has no product cost, so the analysis covers revenue, not margin.
