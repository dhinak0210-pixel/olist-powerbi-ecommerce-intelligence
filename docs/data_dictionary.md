# Data Dictionary — Olist E-Commerce Intelligence Platform

All processed tables live in `data/processed/` as UTF-8 CSVs.

## 1. Dimension Tables

### `Dim_Date` (1,096 rows | Grain: 1 calendar day, 2016-01-01 to 2018-12-31)
| Column | Type | Description |
|---|---|---|
| `date_key` | Int | Primary Key (`YYYYMMDD`) |
| `date` | Date | Calendar date (`YYYY-MM-DD`, marked as Date Table) |
| `year`, `quarter_num`, `quarter`, `year_quarter` | Int / Text | Calendar year & quarter hierarchy |
| `month_num`, `month_name`, `month_short`, `year_month`, `year_month_sort` | Int / Text | Month attributes and numeric sort key |
| `week_of_year`, `day_of_month`, `day_of_week_num`, `day_of_week_name`, `is_weekend` | Int / Text / Bool | Weekly and weekday attributes |

### `Dim_Customers` (96,096 rows | Grain: 1 unique buyer `customer_unique_id`)
| Column | Type | Description |
|---|---|---|
| `customer_unique_id` | Text | Primary Key (persistent buyer ID across repeat orders) |
| `customer_geo_key` | Int | Foreign Key to `Dim_Geography` (from customer's latest order) |
| `customer_city`, `customer_state`, `customer_region` | Text | Normalized city, 2-letter UF state, Brazilian macro-region |
| `first_order_date`, `last_order_date`, `first_purchase_month` | Date / Text | Cohort & recency dates (valid orders only) |
| `total_valid_orders` | Int | Count of recognized orders (`~canceled & ~unavailable`) |
| `has_only_canceled_orders` | Bool | True if all customer orders were canceled/unavailable |
| `lifetime_product_revenue`, `lifetime_freight_revenue`, `lifetime_total_revenue`, `avg_order_value` | Decimal | Historical BRL spend across valid orders |
| `days_since_last_purchase` | Int | Days from `last_order_date` to reference date `2018-09-03` |
| `is_repeat_customer`, `frequency_bucket` | Bool / Text | Repeat flag (`>=2` valid orders) & bucket |
| `value_segment` | Text | `High Value (Top 20%)`, `Medium Value (50-80%)`, `Low Value (Bottom 50%)`, `No Valid Orders` |
| `churn_risk_tier`, `is_churned_proxy`, `is_high_value_at_risk`, `revenue_at_risk` | Text / Bool / Decimal | 180-day churn proxy classification & historical LTV at risk |

### `Dim_Products` (32,951 rows | Grain: 1 product `product_id`)
| Column | Type | Description |
|---|---|---|
| `product_id` | Text | Primary Key |
| `category_name_pt`, `category_name_en`, `category_display_name`, `category_group` | Text | Portuguese slug, English slug, Title-Case display name, macro group |
| `product_name_length`, `product_description_length`, `product_photos_qty` | Int | Listing completeness attributes |
| `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm`, `product_volume_cm3` | Decimal | Physical package dimensions & volume |

### `Dim_Sellers` (3,095 rows | Grain: 1 seller `seller_id`)
| Column | Type | Description |
|---|---|---|
| `seller_id` | Text | Primary Key |
| `seller_geo_key` | Int | Foreign Key to `Dim_Geography` |
| `seller_zip_code_prefix`, `seller_city`, `seller_state`, `seller_region` | Text | Seller location attributes |

### `Dim_Geography` (Grain: 1 unique normalized `(zip_code_prefix, city, state_code)`)
| Column | Type | Description |
|---|---|---|
| `geo_key` | Int | Primary Key |
| `zip_code_prefix`, `city`, `state_code`, `state_name`, `macro_region`, `country` | Text | Standardized Brazilian geography |
| `state_lat`, `state_lon` | Decimal | IBGE state centroid coordinates for map visuals |

---

## 2. Fact Tables

### `Fact_Orders` (99,441 rows | Grain: 1 order `order_id`)
- **Keys:** `order_id` (PK), `customer_unique_id` (FK -> `Dim_Customers`), `customer_geo_key` (FK -> `Dim_Geography`), `order_date_key` (FK -> `Dim_Date`).
- **Status & Revenue:** `order_status`, `order_status_group`, `is_recognized_sale`, `is_delivered`, `order_product_revenue`, `order_freight_value`, `order_total_revenue`, `item_count`.
- **Delivery SLA:** `delivery_days`, `estimated_days`, `delay_days`, `is_on_time`, `delivery_delay_bucket`.
- **Cohort / Frequency:** `customer_order_seq`, `is_new_customer_order`, `is_returning_customer_order`, `cohort_month_date`, `cohort_age_months`.

### `Fact_Order_Items` (112,650 rows | Grain: 1 line item `(order_id, order_item_id)`)
- **Keys:** `order_item_sk` (PK), `order_id` (FK -> `Fact_Orders`), `product_id` (FK -> `Dim_Products`), `seller_id` (FK -> `Dim_Sellers`).
- **Metrics:** `price` (Product Revenue), `freight_value` (Freight Revenue), `total_item_value`, `is_recognized_sale`, `is_delivered`.

### `Fact_Payments` (103,886 rows | Grain: 1 payment sequence `(order_id, payment_sequential)`)
- **Keys:** `payment_sk` (PK), `order_id` (FK -> `Fact_Orders`).
- **Attributes/Metrics:** `payment_type`, `payment_type_display`, `payment_installments`, `payment_value`, `is_recognized_sale`.

### `Fact_Reviews` (99,224 rows | Grain: 1 unique `(order_id, review_id)`)
- **Keys:** `review_sk` (PK), `order_id` (FK -> `Fact_Orders`).
- **Attributes/Metrics:** `review_score` (1–5), `has_comment`, `is_negative_review` (`<=2`), `is_latest_order_review`, `is_recognized_sale`.

### `Fact_Cohort_Retention` (220 rows | Grain: `(cohort_month_date, cohort_age_months)`)
- **Attributes/Metrics:** `cohort_month_date`, `cohort_month_label`, `cohort_age_months`, `calendar_month_date`, `cohort_size`, `active_customers`, `cohort_orders`, `cohort_revenue`, `retention_rate`, `is_complete_period`.
