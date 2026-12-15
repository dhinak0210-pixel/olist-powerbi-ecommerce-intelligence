# DAX Measures Catalog — Olist E-Commerce Intelligence Platform

Total validated measures: **37**

### `Total Revenue` (`Fact_Order_Items` | Folder: `01 - Revenue`)
- **Definition:** Total recognized gross sales (product price + freight), excluding canceled and unavailable orders.
- **Format:** `"R$" #,##0.00`
```dax
Total Revenue =
CALCULATE (
    SUM ( 'Fact_Order_Items'[total_item_value] ),
    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )
)
```

### `Product Revenue` (`Fact_Order_Items` | Folder: `01 - Revenue`)
- **Definition:** Recognized item merchandise revenue excluding freight and canceled/unavailable orders.
- **Format:** `"R$" #,##0.00`
```dax
Product Revenue =
CALCULATE (
    SUM ( 'Fact_Order_Items'[price] ),
    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )
)
```

### `Freight Revenue` (`Fact_Order_Items` | Folder: `01 - Revenue`)
- **Definition:** Recognized shipping/freight charges excluding canceled and unavailable orders.
- **Format:** `"R$" #,##0.00`
```dax
Freight Revenue =
CALCULATE (
    SUM ( 'Fact_Order_Items'[freight_value] ),
    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )
)
```

### `Freight Share %` (`Fact_Order_Items` | Folder: `01 - Revenue`)
- **Definition:** Freight revenue as a percentage of total recognized revenue.
- **Format:** `0.0%`
```dax
Freight Share % =
DIVIDE ( [Freight Revenue], [Total Revenue] )
```

### `Total Items Sold` (`Fact_Order_Items` | Folder: `01 - Revenue`)
- **Definition:** Total line items sold in recognized orders.
- **Format:** `#,##0`
```dax
Total Items Sold =
CALCULATE (
    COUNTROWS ( 'Fact_Order_Items' ),
    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )
)
```

### `Revenue Previous Year` (`Fact_Order_Items` | Folder: `02 - Time Intelligence`)
- **Definition:** Total Revenue for the same period in the prior calendar year; BLANK when current period has no sales.
- **Format:** `"R$" #,##0.00`
```dax
Revenue Previous Year =
VAR _curr = [Total Revenue]
RETURN
    IF (
        NOT ISBLANK ( _curr ),
        CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Dim_Date'[Date] ) )
    )
```

### `Revenue YoY %` (`Fact_Order_Items` | Folder: `02 - Time Intelligence`)
- **Definition:** Year-over-year percentage growth in Total Revenue (guards sparse <R$1,000 launch months in 2016).
- **Format:** `+0.0%;-0.0%;0.0%`
```dax
Revenue YoY % =
VAR _curr = [Total Revenue]
VAR _py = [Revenue Previous Year]
RETURN
    IF (
        NOT ISBLANK ( _curr ) && NOT ISBLANK ( _py ) && _py >= 1000,
        DIVIDE ( _curr - _py, _py )
    )
```

### `2018 vs 2017 YoY %` (`Fact_Order_Items` | Folder: `02 - Time Intelligence`)
- **Definition:** 2018 recognized revenue (Jan 1 - Sep 3) compared to full-year 2017 (+21.19%).
- **Format:** `+0.00%;-0.00%;0.00%`
```dax
2018 vs 2017 YoY % =
CALCULATE ( [Revenue YoY %], 'Dim_Date'[Year] = 2018 )
```

### `Revenue Rank by Category` (`Fact_Order_Items` | Folder: `05 - Product`)
- **Definition:** Dynamic dense rank of product category by Total Revenue across all selected categories.
- **Format:** `0`
```dax
Revenue Rank by Category =
IF (
    ISINSCOPE ( 'Dim_Products'[Category] ) && NOT ISBLANK ( [Total Revenue] ),
    RANK (
        DENSE,
        ALLSELECTED ( 'Dim_Products'[Category], 'Dim_Products'[Category Group] ),
        ORDERBY ( [Total Revenue], DESC )
    )
)
```

### `Total Orders` (`Fact_Orders` | Folder: `03 - Orders & AOV`)
- **Definition:** Distinct count of recognized orders; adapts cleanly when sliced by product, seller, or review score.
- **Format:** `#,##0`
```dax
Total Orders =
IF (
    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
    CALCULATE (
        DISTINCTCOUNT ( 'Fact_Order_Items'[order_id] ),
        KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )
    ),
    IF (
        ISCROSSFILTERED ( 'Fact_Reviews' ),
        CALCULATE (
            DISTINCTCOUNT ( 'Fact_Orders'[order_id] ),
            KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () ),
            TREATAS ( VALUES ( 'Fact_Reviews'[order_id] ), 'Fact_Orders'[order_id] )
        ),
        CALCULATE (
            DISTINCTCOUNT ( 'Fact_Orders'[order_id] ),
            KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () )
        )
    )
)
```

### `Average Order Value` (`Fact_Orders` | Folder: `03 - Orders & AOV`)
- **Definition:** Total recognized revenue divided by distinct recognized orders.
- **Format:** `"R$" #,##0.00`
```dax
Average Order Value =
DIVIDE ( [Total Revenue], [Total Orders] )
```

### `Unique Customers` (`Fact_Orders` | Folder: `04 - Customers`)
- **Definition:** Distinct count of persistent buyers (customer_unique_id) with recognized orders.
- **Format:** `#,##0`
```dax
Unique Customers =
IF (
    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
    CALCULATE (
        DISTINCTCOUNT ( 'Fact_Order_Items'[customer_unique_id] ),
        KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )
    ),
    CALCULATE (
        DISTINCTCOUNT ( 'Fact_Orders'[customer_unique_id] ),
        KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () )
    )
)
```

### `New Customers` (`Fact_Orders` | Folder: `04 - Customers`)
- **Definition:** Distinct customers placing their first recognized order in the selected context.
- **Format:** `#,##0`
```dax
New Customers =
CALCULATE (
    DISTINCTCOUNT ( 'Fact_Orders'[customer_unique_id] ),
    KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () ),
    KEEPFILTERS ( 'Fact_Orders'[is_new_customer_order] = TRUE () )
)
```

### `Returning Customers` (`Fact_Orders` | Folder: `04 - Customers`)
- **Definition:** Distinct customers placing a repeat (2nd+) recognized order in the selected context.
- **Format:** `#,##0`
```dax
Returning Customers =
CALCULATE (
    DISTINCTCOUNT ( 'Fact_Orders'[customer_unique_id] ),
    KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () ),
    KEEPFILTERS ( 'Fact_Orders'[is_returning_customer_order] = TRUE () )
)
```

### `New Customer Revenue` (`Fact_Orders` | Folder: `04 - Customers`)
- **Definition:** Recognized revenue generated by first-time orders.
- **Format:** `"R$" #,##0.00`
```dax
New Customer Revenue =
CALCULATE (
    [Total Revenue],
    KEEPFILTERS ( 'Fact_Orders'[is_new_customer_order] = TRUE () )
)
```

### `Returning Customer Revenue` (`Fact_Orders` | Folder: `04 - Customers`)
- **Definition:** Recognized revenue generated by repeat customer orders.
- **Format:** `"R$" #,##0.00`
```dax
Returning Customer Revenue =
CALCULATE (
    [Total Revenue],
    KEEPFILTERS ( 'Fact_Orders'[is_returning_customer_order] = TRUE () )
)
```

### `Repeat Customers` (`Dim_Customers` | Folder: `04 - Customers`)
- **Definition:** Unique buyers with 2 or more recognized orders across their history.
- **Format:** `#,##0`
```dax
Repeat Customers =
CALCULATE (
    COUNTROWS ( 'Dim_Customers' ),
    KEEPFILTERS ( 'Dim_Customers'[is_repeat_customer] = TRUE () )
)
```

### `Repeat Customer Rate` (`Dim_Customers` | Folder: `04 - Customers`)
- **Definition:** Share of valid-order customers who purchased more than once.
- **Format:** `0.00%`
```dax
Repeat Customer Rate =
VAR _validCustomers =
    CALCULATE (
        COUNTROWS ( 'Dim_Customers' ),
        KEEPFILTERS ( 'Dim_Customers'[total_valid_orders] > 0 )
    )
RETURN
    DIVIDE ( [Repeat Customers], _validCustomers )
```

### `Churned Customer Count` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Valid customers with >=180 days inactivity relative to 2018-09-03 (analytical churn proxy).
- **Format:** `#,##0`
```dax
Churned Customer Count =
CALCULATE (
    COUNTROWS ( 'Dim_Customers' ),
    KEEPFILTERS ( 'Dim_Customers'[is_churned_proxy] = TRUE () )
)
```

### `High Value At Risk Count` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Top 20% LTV customers who have been inactive for 90+ days relative to 2018-09-03.
- **Format:** `#,##0`
```dax
High Value At Risk Count =
CALCULATE (
    COUNTROWS ( 'Dim_Customers' ),
    KEEPFILTERS ( 'Dim_Customers'[is_high_value_at_risk] = TRUE () )
)
```

### `Revenue at Risk` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Historical lifetime revenue of customers in the 180+ day churned-proxy tier.
- **Format:** `"R$" #,##0.00`
```dax
Revenue at Risk =
CALCULATE (
    SUM ( 'Dim_Customers'[revenue_at_risk] ),
    KEEPFILTERS ( 'Dim_Customers'[is_churned_proxy] = TRUE () )
)
```

### `High Value Revenue at Risk` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Historical lifetime revenue of Top 20% LTV customers who are 90+ days inactive.
- **Format:** `"R$" #,##0.00`
```dax
High Value Revenue at Risk =
CALCULATE (
    SUM ( 'Dim_Customers'[lifetime_total_revenue] ),
    KEEPFILTERS ( 'Dim_Customers'[is_high_value_at_risk] = TRUE () )
)
```

### `Avg Days Since Last Purchase` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Mean recency in days relative to dataset reference date 2018-09-03.
- **Format:** `#,##0.0`
```dax
Avg Days Since Last Purchase =
CALCULATE (
    AVERAGE ( 'Dim_Customers'[days_since_last_purchase] ),
    KEEPFILTERS ( 'Dim_Customers'[total_valid_orders] > 0 )
)
```

### `Days Inactive` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Days since last valid purchase (for customer-level win-back tables).
- **Format:** `#,##0`
```dax
Days Inactive =
MIN ( 'Dim_Customers'[days_since_last_purchase] )
```

### `Customer Orders` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Total valid orders placed by the customer.
- **Format:** `#,##0`
```dax
Customer Orders =
SUM ( 'Dim_Customers'[total_valid_orders] )
```

### `Customer Lifetime Revenue` (`Dim_Customers` | Folder: `06 - Churn Risk`)
- **Definition:** Total historical recognized spend (product + freight) by the customer.
- **Format:** `"R$" #,##0.00`
```dax
Customer Lifetime Revenue =
SUM ( 'Dim_Customers'[lifetime_total_revenue] )
```

### `Average Delivery Days` (`Fact_Orders` | Folder: `07 - Customer Experience`)
- **Definition:** Average calendar days from purchase timestamp to customer delivery across delivered orders.
- **Format:** `#,##0.00`
```dax
Average Delivery Days =
IF (
    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
    CALCULATE (
        AVERAGE ( 'Fact_Orders'[delivery_days] ),
        KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),
        TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )
    ),
    CALCULATE (
        AVERAGE ( 'Fact_Orders'[delivery_days] ),
        KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () )
    )
)
```

### `On-Time Delivery Rate` (`Fact_Orders` | Folder: `07 - Customer Experience`)
- **Definition:** Percentage of delivered orders arriving on or before estimated delivery date.
- **Format:** `0.00%`
```dax
On-Time Delivery Rate =
VAR _deliveredOnTime =
    IF (
        ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
        CALCULATE (
            COUNTROWS ( 'Fact_Orders' ),
            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),
            KEEPFILTERS ( 'Fact_Orders'[is_on_time] = 1 ),
            TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )
        ),
        CALCULATE (
            COUNTROWS ( 'Fact_Orders' ),
            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),
            KEEPFILTERS ( 'Fact_Orders'[is_on_time] = 1 )
        )
    )
VAR _deliveredTotal =
    IF (
        ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
        CALCULATE (
            COUNTROWS ( 'Fact_Orders' ),
            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),
            KEEPFILTERS ( NOT ISBLANK ( 'Fact_Orders'[is_on_time] ) ),
            TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )
        ),
        CALCULATE (
            COUNTROWS ( 'Fact_Orders' ),
            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),
            KEEPFILTERS ( NOT ISBLANK ( 'Fact_Orders'[is_on_time] ) )
        )
    )
RETURN
    DIVIDE ( _deliveredOnTime, _deliveredTotal )
```

### `Reviewed Orders` (`Fact_Reviews` | Folder: `07 - Customer Experience`)
- **Definition:** Distinct recognized orders with a customer review.
- **Format:** `#,##0`
```dax
Reviewed Orders =
CALCULATE (
    DISTINCTCOUNT ( 'Fact_Reviews'[order_id] ),
    KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () )
)
```

### `Average Review Score` (`Fact_Reviews` | Folder: `07 - Customer Experience`)
- **Definition:** Mean customer review score (1-5) for recognized orders.
- **Format:** `0.000`
```dax
Average Review Score =
IF (
    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
    CALCULATE (
        AVERAGE ( 'Fact_Reviews'[Review Score] ),
        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),
        TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )
    ),
    CALCULATE (
        AVERAGE ( 'Fact_Reviews'[Review Score] ),
        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () )
    )
)
```

### `Negative Review Count` (`Fact_Reviews` | Folder: `07 - Customer Experience`)
- **Definition:** Count of 1-star and 2-star reviews on recognized orders (supports category & seller filtering).
- **Format:** `#,##0`
```dax
Negative Review Count =
IF (
    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
    CALCULATE (
        COUNTROWS ( 'Fact_Reviews' ),
        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),
        KEEPFILTERS ( 'Fact_Reviews'[is_negative_review] = TRUE () ),
        TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )
    ),
    CALCULATE (
        COUNTROWS ( 'Fact_Reviews' ),
        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),
        KEEPFILTERS ( 'Fact_Reviews'[is_negative_review] = TRUE () )
    )
)
```

### `Negative Review Rate` (`Fact_Reviews` | Folder: `07 - Customer Experience`)
- **Definition:** Share of reviews rated 1 or 2 stars (respects category & seller context).
- **Format:** `0.00%`
```dax
Negative Review Rate =
VAR _totalRev =
    IF (
        ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),
        CALCULATE (
            COUNTROWS ( 'Fact_Reviews' ),
            KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),
            TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )
        ),
        CALCULATE (
            COUNTROWS ( 'Fact_Reviews' ),
            KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () )
        )
    )
RETURN
    IF (
        NOT ISBLANK ( [Total Orders] ),
        DIVIDE ( [Negative Review Count], _totalRev )
    )
```

### `Payment Value` (`Fact_Payments` | Folder: `08 - Payments`)
- **Definition:** Total payment transaction value for recognized orders (isolated grain).
- **Format:** `"R$" #,##0.00`
```dax
Payment Value =
CALCULATE (
    SUM ( 'Fact_Payments'[payment_value] ),
    KEEPFILTERS ( 'Fact_Payments'[is_recognized_sale] = TRUE () )
)
```

### `Avg Installments` (`Fact_Payments` | Folder: `08 - Payments`)
- **Definition:** Mean payment installment count across recognized payment rows.
- **Format:** `0.0`
```dax
Avg Installments =
CALCULATE (
    AVERAGE ( 'Fact_Payments'[payment_installments] ),
    KEEPFILTERS ( 'Fact_Payments'[is_recognized_sale] = TRUE () )
)
```

### `Customer Retention Rate` (`Fact_Cohort_Retention` | Folder: `09 - Cohort Retention`)
- **Definition:** Cohort active customers divided by original cohort size for the selected cohort month and age.
- **Format:** `0.00%`
```dax
Customer Retention Rate =
DIVIDE (
    SUM ( 'Fact_Cohort_Retention'[active_customers] ),
    SUM ( 'Fact_Cohort_Retention'[cohort_size] )
)
```

### `Cohort Active Customers` (`Fact_Cohort_Retention` | Folder: `09 - Cohort Retention`)
- **Definition:** Sum of active customer-month observations across cohort cells.
- **Format:** `#,##0`
```dax
Cohort Active Customers =
SUM ( 'Fact_Cohort_Retention'[active_customers] )
```

### `Month-1 Retention Rate` (`Fact_Cohort_Retention` | Folder: `09 - Cohort Retention`)
- **Definition:** Average retention rate 1 month after first purchase across complete cohorts (0.48%).
- **Format:** `0.00%`
```dax
Month-1 Retention Rate =
CALCULATE (
    [Customer Retention Rate],
    KEEPFILTERS ( 'Fact_Cohort_Retention'[Cohort Age (Months)] = 1 ),
    KEEPFILTERS ( 'Fact_Cohort_Retention'[is_complete_period] = TRUE () )
)
```
