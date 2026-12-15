# Analytical Methodology — Olist E-Commerce Intelligence Platform

## 1. Recognized Sales & Order Status Treatment
- **Included as Recognized Sales (`is_recognized_sale = TRUE`):** `delivered` (96,478), `shipped` (1,107), `invoiced` (314), `processing` (301), `created` (5), `approved` (2) — totaling **98,207 valid orders**.
- **Excluded (`is_recognized_sale = FALSE`):** `canceled` (625) and `unavailable` (609) — totaling 1,234 orders (including 467 canceled/unavailable orders that still retain item rows in `olist_order_items_dataset.csv`).
- **Product vs. Freight Revenue:** Product revenue (`price`) and freight revenue (`freight_value`) are tracked separately on `Fact_Order_Items` and summed for Gross Order Value (`Total Revenue = Product Revenue + Freight Revenue`).

## 2. Anti-Double-Counting Grain Rules
- **Customer Identity:** Olist generates a new `customer_id` per order (`99,441` rows) for `96,096` distinct buyers (`customer_unique_id`). All customer counts, retention, cohorts, and churn use `customer_unique_id`.
- **Payments & Reviews Isolation:** `2,961` orders have split payments and `547` orders have multiple reviews. Keeping `Fact_Payments` and `Fact_Reviews` as separate fact tables linked downstream of `Fact_Orders` (`1 -> *`) ensures payment or review cardinality never multiplies `Fact_Order_Items` revenue.

## 3. Churn Risk Proxy Methodology
- **Reference Date:** Anchored to the dataset's maximum valid purchase date (**`2018-09-03`**). Using `TODAY()` (2026) would falsely classify 100% of historical 2016–2018 Olist buyers as churned; using `2018-10-17` would anchor to sparse trailing canceled/created records.
- **Inactivity Thresholds:**
  - `Active (<90d)`: `< 90` days since last valid purchase.
  - `At Risk (90-179d)`: `90–179` days since last valid purchase.
  - `Churned Proxy (180+d)`: `>= 180` days since last valid purchase.
- **High-Value Segmentation:** Top 20% (`>= 80th percentile`) of valid-order buyers by `lifetime_total_revenue`.
- **Analytical Disclaimer:** Because Olist is a marketplace where most customers purchase once, `Churned Proxy` and `Revenue at Risk` represent historical LTV of inactive customers as an **analytical proxy for re-engagement targeting**, not confirmed permanent defection.

## 4. Cohort Retention Methodology
- **Cohort Assignment:** `first_purchase_month` (`YYYY-MM`) of each customer's first recognized order.
- **Cohort Age vs. Calendar Month:** `cohort_age_months = (order_year - cohort_year) * 12 + (order_month - cohort_month)`.
- **Incomplete Observation Periods:** Since valid orders end on `2018-09-03`, any cohort-age cell landing in `2018-09` or later has `is_complete_period = FALSE` so partial-month drops are not misinterpreted as retention collapse.

## 5. Delivery SLA & Review Score Correlation
- **Delivery Days:** `(order_delivered_customer_date - order_purchase_timestamp)` in fractional days, measured across `delivered` orders with valid timestamps.
- **On-Time Rate:** `order_delivered_customer_date (date) <= order_estimated_delivery_date (date)`.
