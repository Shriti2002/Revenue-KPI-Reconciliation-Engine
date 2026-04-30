# Revenue KPI Reconciliation Engine
### Brazilian E-Commerce Analytics · Olist Dataset · 2016–2018
---

## The Problem This Solves

In every company, Finance, Operations, and Fulfillment look at the same data and see different numbers. Finance counts what was billed. Operations counts what was shipped. Fulfillment counts what was delivered. Nobody agrees — and nobody knows exactly where the gap is.

This project builds a reconciliation layer that answers: **where do the numbers diverge, why, and by how much?**

---

## Project Structure

```
olist_project/
├── app.py                          # Streamlit dashboard (5 pages, 12+ charts)
├── load_data.py                    # Data ingestion module
├── data/                           # Raw CSV files (9 Olist datasets)
│   ├── olist_orders_dataset.csv
│   ├── olist_order_items_dataset.csv
│   ├── olist_order_payments_dataset.csv
│   ├── olist_order_reviews_dataset.csv
│   ├── olist_sellers_dataset.csv
│   ├── olist_customers_dataset.csv
│   ├── olist_products_dataset.csv
│   ├── olist_geolocation_dataset.csv
│   └── product_category_name_translation.csv
├── sql/                            # All SQL queries
│   ├── 01_schema_setup.sql         # Table creation and data loading
│   └── SQLQuery1.sql               # All 27 analytical queries
├── docs/                           # Supporting documentation
└── requirements.txt
```

---

## Key Findings

| Metric | Finding |
|---|---|
| System-wide revenue drift | R$2,870 gap between booked vs collected |
| Drift orders flagged | 255 financially unbalanced orders |
| Silent churn customers | 10,461 customers (1★, never returned) |
| At-risk revenue | R$1.57M estimated lost lifetime value |
| Worst late delivery state | AL — 23.9% late rate |
| Best late delivery state | SP — 5.9% late rate |
| Carrier vs seller time | Carrier owns 76% of total delivery time |
| Highest seller monopoly | CDs/DVDs — 1 seller controls 100% of category |
| Boleto approval delay | 7× slower than credit card (1,987 vs 275 min) |
| Repeat purchase rate | 3.1% — structural retention problem |

---

## Dashboard Pages

**Executive Summary** — All KPIs, monthly booked vs collected trend, the 30-second business story

**Revenue Reconciliation** — Drift distribution, over/under-collected orders, payment approval time, full filterable drift table

**Delivery Audit** — Late rate by state, seller vs carrier time split, freight-to-price ratio, delivery distribution

**Review Intelligence** — Score vs delivery gap, installment risk matrix, complaint keywords by category

**Seller Risk** — Category monopoly analysis, geographic concentration, payment mix by state

---

## How to Run

```bash
# 1. Clone the repo
git clone https://github.com/Shriti2002/olist-revenue-reconciliation.git
cd olist-revenue-reconciliation

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download the dataset
# https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
# Place all 9 CSV files inside the /data folder

# 4. Run the dashboard
streamlit run app.py
```

---

## Tech Stack

| Tool | Usage |
|---|---|
| SQL | 27 queries — reconciliation, audit, churn, seller risk |
| Python 3.11 | Data processing and computation |
| Pandas | Multi-table joins, aggregations, drift calculations |
| Streamlit | 5-page interactive dashboard |
| Plotly | 12+ charts — bar, line, bubble, donut, histogram |

---

## The Core SQL Logic

The reconciliation works by comparing two independent aggregations of the same orders:

```sql
-- Booked world (order items)
SELECT order_id,
       SUM(price + freight_value) AS booked_total
FROM order_items
GROUP BY order_id

-- Collected world (payments)
SELECT order_id,
       SUM(payment_value) AS collected_cash
FROM order_payments
GROUP BY order_id

-- Drift = where they don't match
SELECT b.order_id,
       b.booked_total,
       c.collected_cash,
       (c.collected_cash - b.booked_total) AS drift,
       CASE
           WHEN (c.collected_cash - b.booked_total) > 0.5  THEN 'over-collected'
           WHEN (c.collected_cash - b.booked_total) < -0.5 THEN 'under-collected'
           ELSE 'balanced'
       END AS flag
FROM booked b
JOIN collected c ON b.order_id = c.order_id
WHERE ABS(c.collected_cash - b.booked_total) > 0.5
ORDER BY ABS(drift) DESC
```

---

## Dataset

[Olist Brazilian E-Commerce Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) — Kaggle
100,000+ orders from 2016–2018 across 9 relational tables

---

## Author

**Trupti Shriyan**
[github.com/Shriti2002](https://github.com/Shriti2002)
