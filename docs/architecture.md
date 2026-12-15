# Olist E-Commerce Intelligence Platform — Architecture & Design Contract (Stage 1)

## 1. Environment & Tooling Assessment (Ubuntu Linux)

| Capability | Status | Details / Role |
|---|---|---|
| Python Stack | Available | Python 3.14.4, pandas 3.1.0, numpy 2.5.4, pytest 9.1.1 |
| Git / GitHub | Available & Authenticated | `git 2.53.0`, `gh 2.106.1` (`dhinak0210-pixel`) |
| Microsoft Fabric CLI | Available & Authenticated | `fab 1.9.0` logged in as `99240040574@klu.ac.in` |
| Fabric Capacity | Active Trial (`FTL64`) | `Trial-20261125T100819Z-LvZhFy3uhk2HyOrDIM1eew` (Central India); also `PP3` PPU capacity exists |
| Target Workspace | Existing | `E-commerce sales and customer analytics.Workspace` (`69e79523-7d00-4ab7-9e53-f43fd6ff2a8f`), contains `olist_lakehouse.Lakehouse` (`6511abdc-696f-425c-ad48-db5008930b27`) |
| Browser Verification | Available | `node v22.23.5`, `playwright 1.65.2` (for verifying hosted Power BI Service report URL & capturing screenshots) |
| Power BI Desktop | Not Available (Ubuntu) | Windows-only; no local Analysis Services engine or `.pbix` `cache.abf` generator |
| `az` CLI / `dotnet` | Not Installed | Fabric REST API calls can be executed directly via `fab api` |
| `powerbi-report-author` | Not Installed Yet | Free npm package `@microsoft/powerbi-report-authoring-cli` (recommended for Stage 4 PBIR schema validation & `pack`) |

### Deployment Architecture on Ubuntu (Free Tools Only)
Because Power BI Desktop cannot run natively on Ubuntu Linux:
1. **Local Version-Controlled Source of Truth (`powerbi/`):** Author a clean PBIP project (`Olist_Intelligence.pbip`, `.SemanticModel` in TMDL, `.Report` in PBIR JSON + custom theme JSON).
2. **Cloud Data & Semantic Model Execution:** Load cleaned processed tables into Fabric Lakehouse (`olist_lakehouse.Lakehouse` via `fab cp` + Lakehouse table load / Notebook) and create/deploy a Direct Lake (or Lakehouse SQL-backed) Semantic Model (`Olist_Intelligence_Model.SemanticModel`) using Fabric REST APIs via `fab api`. Frame/refresh the model and validate DAX via `executeQueries` REST API against independent Python ground-truth calculations.
3. **Report Deployment & Live Verification:** Deploy `Olist_Intelligence_Report.Report` (PBIR `byConnection` bound to the deployed `SemanticModel`) to the authorized workspace, open the exact Power BI Service report URL (`https://app.powerbi.com/groups/{workspaceId}/reports/{reportId}`) in Playwright/Chrome DevTools, verify interactive pages/slicers, and capture portfolio screenshots.
4. **Access & Licensing Note:** Publishing to the workspace works under the authenticated Microsoft account and active `FTL64` trial capacity. Private sharing with external recruiters requires Pro/PPU or Fabric capacity viewer permissions; `Publish to web` will NOT be used without explicit user approval due to public exposure.

---

## 2. Source Dataset Audit

Located 8 original Kaggle Olist CSVs in `/home/dhina/.local/share/Trash/files/data/raw/`:

| File | Rows | Cols | Key Observations |
|---|---:|---:|---|
| `olist_orders_dataset.csv` | 99,441 | 8 | 8 statuses (`delivered`: 96,478; `shipped`: 1,107; `canceled`: 625; `unavailable`: 609; `invoiced`: 314; `processing`: 301; `created`: 5; `approved`: 2). Purchase timestamps span `2016-09-04` to `2018-10-17` (valid max = `2018-09-03 09:06:57`). Missing `order_delivered_customer_date`: 2,965. |
| `olist_order_items_dataset.csv` | 112,650 | 7 | Grain: `(order_id, order_item_id)`. 467 canceled/unavailable orders have item rows; 775 orders have no items. |
| `olist_customers_dataset.csv` | 99,441 | 5 | 99,441 `customer_id`s map to **96,096** `customer_unique_id`s (repeat buyers receive a new `customer_id` per order). |
| `olist_order_payments_dataset.csv` | 103,886 | 5 | 2,961 orders have >1 payment row (split payment types / vouchers). Must not be joined 1:N to items. |
| `olist_order_reviews_dataset.csv` | 99,224 | 7 | 547 orders have >1 review row; 814 duplicate `review_id`s across orders. Requires deduplication / order-level aggregation. |
| `olist_products_dataset.csv` | 32,951 | 9 | 610 null `product_category_name`; 2 Portuguese categories missing from translation CSV (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`). |
| `olist_sellers_dataset.csv` | 3,095 | 4 | Distinct `seller_id`, `seller_zip_code_prefix`, `seller_city`, `seller_state`. |
| `product_category_name_translation.csv` | 71 | 2 | Maps Portuguese category names to English. |
| `olist_geolocation_dataset.csv` | *Absent* | — | Not present in source folder; `Dim_Geography` will be built from unique `(zip_code_prefix, city, state)` across customers & sellers plus Brazilian state/region attributes. |

---

## 3. Star Schema Data Model

### Fact Tables
1. **`Fact_Order_Items`** — *Grain: 1 row per order line item `(order_id, order_item_id)`*
   - Keys: `order_item_sk` (PK), `order_id` (FK -> `Fact_Orders`), `customer_unique_id` (FK -> `Dim_Customers`), `product_id` (FK -> `Dim_Products`), `seller_id` (FK -> `Dim_Sellers`), `order_date_key` (FK -> `Dim_Date`), `customer_geo_key` (FK -> `Dim_Geography`)
   - Metrics: `price` (Product Revenue), `freight_value` (Freight Revenue), `total_item_value` (`price + freight_value`), `is_recognized_sale` (boolean: excludes `canceled`/`unavailable`)
   - Purpose: All product, category, seller, freight, and item-level revenue analytics.
2. **`Fact_Orders`** — *Grain: 1 row per order (`order_id`)*
   - Keys: `order_id` (PK), `customer_unique_id` (FK -> `Dim_Customers`), `order_date_key` (FK -> `Dim_Date`), `customer_geo_key` (FK -> `Dim_Geography`)
   - Attributes/Metrics: `order_status`, `is_recognized_sale`, `is_delivered`, `order_purchase_timestamp`, `order_delivered_customer_date`, `order_estimated_delivery_date`, `delivery_days`, `estimated_days`, `delay_days`, `is_on_time`, `order_product_revenue`, `order_freight_value`, `order_total_revenue`, `item_count`, `customer_order_seq` (1 = New, >1 = Returning), `cohort_month_date`, `cohort_age_months`
   - Purpose: Order counts, AOV, delivery SLA, new/returning classification, and cohort/retention tracking without item-grain inflation.
3. **`Fact_Payments`** — *Grain: 1 row per payment installment/sequence `(order_id, payment_sequential)`*
   - Keys: `payment_sk` (PK), `order_id` (FK -> `Fact_Orders`), `order_date_key` (FK -> `Dim_Date`)
   - Attributes/Metrics: `payment_type`, `payment_installments`, `payment_value`, `is_recognized_sale`
   - Purpose: Payment mix and installment analysis isolated from `Fact_Order_Items` to prevent multiplicative revenue joins.
4. **`Fact_Reviews`** — *Grain: 1 row per unique `(order_id, review_id)` (deduplicated)*
   - Keys: `review_sk` (PK), `order_id` (FK -> `Fact_Orders`), `order_date_key` (FK -> `Dim_Date`)
   - Attributes/Metrics: `review_score` (1–5), `has_comment`, `is_negative_review` (`review_score <= 2`), `review_creation_date`
   - Purpose: Customer satisfaction & delivery-delay correlation without distorting revenue or order counts.
5. **`Fact_Cohort_Retention`** (Pre-aggregated / Bridge-Free Analytical Fact) — *Grain: 1 row per `(cohort_month_date, cohort_age_months)`*
   - Attributes/Metrics: `cohort_size`, `active_customers`, `retention_rate`, `cohort_revenue`, `is_complete_period`
   - Purpose: Clean, fast, unambiguous Cohort Retention Matrix (Month 0 .. Month N) handling incomplete observation periods.

### Dimension Tables
1. **`Dim_Customers`** — *Grain: 1 row per `customer_unique_id` (96,096 rows)*
   - Attributes: `customer_unique_id` (PK), `customer_geo_key` (latest/primary), `customer_city`, `customer_state`, `customer_region`, `first_order_date`, `last_order_date`, `first_purchase_month`, `total_valid_orders`, `lifetime_revenue`, `avg_order_value`, `days_since_last_purchase`, `is_repeat_customer`, `value_segment` (`VIP / High`, `Medium`, `Low`), `churn_risk_tier` (`Active`, `At Risk`, `Churned Proxy`), `is_high_value_at_risk`, `revenue_at_risk`
2. **`Dim_Products`** — *Grain: 1 row per `product_id` (32,951 rows)*
   - Attributes: `product_id` (PK), `category_name_pt`, `category_name_en`, `category_group`, `product_weight_g`, `product_photos_qty`, `product_volume_cm3`
3. **`Dim_Sellers`** — *Grain: 1 row per `seller_id` (3,095 rows)*
   - Attributes: `seller_id` (PK), `seller_zip_code_prefix`, `seller_city`, `seller_state`, `seller_region`
4. **`Dim_Geography`** — *Grain: 1 row per unique normalized `(zip_code_prefix, city, state)`*
   - Attributes: `geo_key` (PK), `zip_code_prefix`, `city`, `state_code`, `state_name`, `macro_region` (`Southeast`, `South`, `Northeast`, `Center-West`, `North`), `state_lat`, `state_lon`
5. **`Dim_Date`** — *Grain: 1 row per calendar day (`2016-01-01` to `2018-12-31`, marked as Date Table)*
   - Attributes: `date_key` (PK `YYYYMMDD`), `date`, `year`, `quarter`, `year_quarter`, `month_num`, `month_name`, `month_short`, `year_month`, `year_month_sort`, `week_of_year`, `day_of_week`, `is_weekend`

### Relationship Design Rules
- Single-direction (`1 -> *`) filtering from `Dim_*` to `Fact_*` (no bi-directional or many-to-many relationships).
- `Fact_Orders` (1) -> `Fact_Order_Items` (*), `Fact_Payments` (*), `Fact_Reviews` (*) via `order_id` OR star-only links where `Dim_Date` and `Dim_Customers` filter each fact directly (`Fact_Order_Items` uses `Dim_Products`, `Dim_Sellers`, `Dim_Customers`, `Dim_Date`, `Dim_Geography`; `Fact_Orders` uses `Dim_Customers`, `Dim_Date`, `Dim_Geography`). Keep a single active filter path (avoid ambiguous cycles by keeping `Fact_Order_Items` linked to `Dim_Products`/`Dim_Sellers` and `Fact_Orders` as the order-grain header, or linking `Fact_Order_Items.order_id` -> `Fact_Orders.order_id` (`* -> 1`) and avoiding duplicate active relationships from `Dim_Date`/`Dim_Customers` to `Fact_Order_Items`!). *Chosen clean pattern:* **Star-aligned Snowflake-free / Header-Detail safe design**:
  - `Dim_Date[date]` -> `Fact_Orders[order_date]` (`1 -> *`)
  - `Dim_Customers[customer_unique_id]` -> `Fact_Orders[customer_unique_id]` (`1 -> *`)
  - `Dim_Geography[geo_key]` -> `Fact_Orders[customer_geo_key]` (`1 -> *`)
  - `Fact_Orders[order_id]` -> `Fact_Order_Items[order_id]` (`1 -> *`, single-direction; `Fact_Orders` filters `Fact_Order_Items`)
  - `Fact_Orders[order_id]` -> `Fact_Payments[order_id]` (`1 -> *`, single-direction)
  - `Fact_Orders[order_id]` -> `Fact_Reviews[order_id]` (`1 -> *`, single-direction)
  - `Dim_Products[product_id]` -> `Fact_Order_Items[product_id]` (`1 -> *`)
  - `Dim_Sellers[seller_id]` -> `Fact_Order_Items[seller_id]` (`1 -> *`)
  - `Fact_Cohort_Retention` standalone analytical summary table (or linked to `Dim_Date` via `cohort_month_date` inactive/cohort slicer) so cohort matrix never conflicts with calendar filter context.
  *Why this works:* Zero cycles, zero M:N joins, `Dim_Date`/`Dim_Customers`/`Dim_Geography` propagate cleanly through `Fact_Orders` to items, payments, and reviews without ever multiplying item revenue by payment or review rows!

---

## 4. Core Business Logic

- **Recognized Sales:** Include `delivered`, `shipped`, `invoiced`, `processing`, `created`, `approved`? Specifically: **Exclude `canceled` and `unavailable`** (documented explicitly; also expose `Delivered-Only` toggle/status slicer so executives can view strictly `delivered` vs all non-canceled orders).
- **Product vs Freight Revenue:**
  - `Product Revenue = SUM(Fact_Order_Items[price])` (for recognized orders)
  - `Freight Revenue = SUM(Fact_Order_Items[freight_value])`
  - `Total Revenue = Product Revenue + Freight Revenue` (Gross Merchandise + Shipping Value; both broken out clearly).
- **Distinct Order & Customer Counts:** `DISTINCTCOUNT(Fact_Orders[order_id])`, `DISTINCTCOUNT(Fact_Orders[customer_unique_id])`.
- **Churn Methodology:**
  - Reference Date = Dataset maximum valid order purchase date (`2018-09-03`). Never use `TODAY()`.
  - `Days Since Last Purchase = DATEDIFF(Dim_Customers[last_order_date], DATE(2018, 9, 3), DAY)`.
  - Churned Proxy Threshold = `>= 180 days` inactive; At Risk = `90–179 days`; Active = `< 90 days`.
  - High-Value Customer = Top 20% by lifetime revenue (Pareto / >= 80th percentile) OR `>= 2` valid orders & above-median LTV (exact threshold computed and documented in Stage 2).
  - `Revenue at Risk` = Historical LTV (or annualized run-rate) of High-Value & Churned-Proxy customers — clearly documented as an analytical proxy, not proof of permanent departure.
- **Cohort Analysis:**
  - Cohort = `first_purchase_month` of `customer_unique_id` (valid orders only).
  - `Cohort Age (Months)` = `(Year(order) - Year(first)) * 12 + (Month(order) - Month(first))`.
  - Incomplete observation windows (where `cohort_month + cohort_age > 2018-08` or partial `2018-09`) flagged via `is_complete_period` so trailing drop-offs are not misread as churn.

---

## 5. Eight-Page Dashboard Plan

Theme: **Clean Executive Light** (`#F8FAFC` canvas, `#FFFFFF` cards, `#0F172A` primary navy text, `#1E40AF` / `#2563EB` corporate blue accent, `#0D9488` positive teal, `#DC2626` risk coral, `#D97706` warning amber).

| Page | Title | Key Visuals & Purpose |
|---|---|---|
| 1 | **Executive Overview** | KPI row (Total Revenue, Total Orders, AOV, Unique Customers, Repeat Rate), Revenue & YoY Growth combo trend, Top 10 Categories horizontal bar, Order Status/Region breakdown, global slicers (Year/Month, Category, State) |
| 2 | **Sales Performance** | Monthly Revenue & Revenue PY, YoY Growth %, Orders Trend, AOV Trend, Product vs Freight Revenue split, Payment Type & Installment analysis |
| 3 | **Customer Analytics** | New vs Returning Customers & Revenue over time, Purchase Frequency distribution (`1, 2, 3+` orders), Customer Value Segments (Pareto/LTV tiers), Top metrics |
| 4 | **Customer Retention** | Cohort Retention Matrix (Cohort Month x Month Age heatmap), Monthly Retention Curves, Repeat Customer Rate KPI & trend by state/category |
| 5 | **Product & Category Analysis** | Revenue by Category, Orders by Category, AOV by Category, Avg Review Score vs Revenue scatter/quadrant, Dynamic Category Rank table |
| 6 | **Churn & Customer Risk** | Churn Proxy KPIs (Churned Count, High-Value at Risk, Revenue at Risk), Risk Tier distribution, Days Since Last Purchase histogram, Prioritized High-Value At-Risk Customer action table (with 180-day methodology callout) |
| 7 | **Geographical Analysis** | Brazil State Choropleth/Bubble Map (`state_lat`/`state_lon`), Revenue & Orders by Macro-Region & State, Freight % & Delivery Days by State (underserved expansion opportunities) |
| 8 | **Customer Experience** | Avg Review Score, On-Time Delivery Rate, Avg Delivery Days, Review Score distribution (1–5), Delivery Delay Bucket vs Avg Review Score, Negative Review (1–2★) trend & category drivers |

All 8 pages will share consistent header navigation, top filter bar, clean card hierarchy, report-page tooltips, and drill-through (e.g., Category -> Product/CX detail, State -> Customer/Churn detail).

---

## 6. Stage 1 Open Risks & Mitigations
1. **Missing `olist_geolocation_dataset.csv`:** Mitigated by constructing `Dim_Geography` from customers + sellers zip/city/state and static IBGE Brazilian state centroids/regions.
2. **Incomplete 2016/2018 Boundary Months:** `2016-09`–`2016-12` (sparse) and `2018-09` (only up to Sept 3) must be handled carefully in YoY % and cohort age calculations (`BLANK()` when PY has insufficient/missing periods or flagged as incomplete).
3. **Power BI Service Report URL Verification:** Will target `E-commerce sales and customer analytics.Workspace` using `fab` + Fabric REST APIs without touching existing items unless explicitly approved.
