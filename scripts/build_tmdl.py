"""
Builds the complete Direct Lake TMDL Semantic Model in:
  powerbi/model/Olist_Intelligence.SemanticModel/
and exports a human-readable DAX measure catalog to:
  powerbi/measures/dax_measures.md
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "powerbi" / "model" / "Olist_Intelligence.SemanticModel"
DEF_DIR = MODEL_DIR / "definition"
TABLES_DIR = DEF_DIR / "tables"
MEASURES_DOC = BASE_DIR / "powerbi" / "measures" / "dax_measures.md"

WORKSPACE_ID = "69e79523-7d00-4ab7-9e53-f43fd6ff2a8f"
LAKEHOUSE_ID = "6511abdc-696f-425c-ad48-db5008930b27"
SHARED_EXPR_NAME = "DirectLake - Olist Lakehouse"


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def qid(name: str) -> str:
    return f"'{name}'" if any(c in name for c in " -%()") else name


def col_block(
    name: str,
    dtype: str,
    source_col: str,
    hidden: bool = False,
    summarize: str = "none",
    fmt: str | None = None,
    sort_by: str | None = None,
    data_cat: str | None = None,
    is_key: bool = False,
    desc: str | None = None,
) -> str:
    lines: List[str] = []
    if desc:
        lines.append(f"\t/// {desc}")
    lines.append(f"\tcolumn {qid(name)}")
    lines.append(f"\t\tdataType: {dtype}")
    if is_key:
        lines.append("\t\tisKey")
    if hidden:
        lines.append("\t\tisHidden")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if data_cat:
        lines.append(f"\t\tdataCategory: {data_cat}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    lines.append(f"\t\tsourceColumn: {source_col}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: {qid(sort_by)}")
    return "\n".join(lines)


def measure_block(
    name: str,
    expr: str,
    fmt: str,
    folder: str,
    desc: str,
) -> str:
    expr_lines = expr.strip().splitlines()
    lines = [f"\t/// {desc}"]
    if len(expr_lines) == 1:
        lines.append(f"\tmeasure {qid(name)} = {expr_lines[0]}")
    else:
        lines.append(f"\tmeasure {qid(name)} =")
        for el in expr_lines:
            lines.append(f"\t\t\t{el}")
    lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tdisplayFolder: {folder}")
    return "\n".join(lines)


def partition_block(table_name: str, entity_name: str) -> str:
    return (
        f"\tpartition {table_name} = entity\n"
        f"\t\tmode: directLake\n"
        f"\t\tsource\n"
        f"\t\t\tentityName: {entity_name}\n"
        f"\t\t\texpressionSource: '{SHARED_EXPR_NAME}'"
    )


def build_model() -> None:
    pbism = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {"qnaEnabled": True},
    }
    write_utf8(MODEL_DIR / "definition.pbism", json.dumps(pbism, indent=2))
    write_utf8(DEF_DIR / "database.tmdl", "database Olist_Intelligence_Model\n\tcompatibilityLevel: 1702")

    expr_tmdl = (
        f"expression '{SHARED_EXPR_NAME}' =\n"
        f"\t\tlet\n"
        f"\t\t    Source = AzureStorage.DataLake(\"https://onelake.dfs.fabric.microsoft.com/{WORKSPACE_ID}/{LAKEHOUSE_ID}\", [HierarchicalNavigation=true])\n"
        f"\t\tin\n"
        f"\t\t    Source"
    )
    write_utf8(DEF_DIR / "expressions.tmdl", expr_tmdl)

    tables = [
        "Dim_Date",
        "Dim_Geography",
        "Dim_Products",
        "Dim_Sellers",
        "Dim_Customers",
        "Fact_Orders",
        "Fact_Order_Items",
        "Fact_Payments",
        "Fact_Reviews",
        "Fact_Cohort_Retention",
    ]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "",
    ] + [f"ref table {t}" for t in tables]
    write_utf8(DEF_DIR / "model.tmdl", "\n".join(model_lines))

    rels = [
        ("Fact_Orders_to_Dim_Date", "Fact_Orders.order_date", "Dim_Date.Date"),
        ("Fact_Orders_to_Dim_Customers", "Fact_Orders.customer_unique_id", "Dim_Customers.'Customer ID'"),
        ("Fact_Orders_to_Dim_Geography", "Fact_Orders.customer_geo_key", "Dim_Geography.geo_key"),
        ("Fact_Order_Items_to_Fact_Orders", "Fact_Order_Items.order_id", "Fact_Orders.order_id"),
        ("Fact_Order_Items_to_Dim_Products", "Fact_Order_Items.product_id", "Dim_Products.product_id"),
        ("Fact_Order_Items_to_Dim_Sellers", "Fact_Order_Items.seller_id", "Dim_Sellers.'Seller ID'"),
        ("Fact_Payments_to_Fact_Orders", "Fact_Payments.order_id", "Fact_Orders.order_id"),
        ("Fact_Reviews_to_Fact_Orders", "Fact_Reviews.order_id", "Fact_Orders.order_id"),
    ]
    write_utf8(
        DEF_DIR / "relationships.tmdl",
        "\n\n".join(f"relationship '{r}'\n\tfromColumn: {fc}\n\ttoColumn: {tc}" for r, fc, tc in rels),
    )

    measures_meta: List[Tuple[str, str, str, str, str, str]] = [
        (
            "Fact_Order_Items",
            "Total Revenue",
            "CALCULATE (\n    SUM ( 'Fact_Order_Items'[total_item_value] ),\n    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "01 - Revenue",
            "Total recognized gross sales (product price + freight), excluding canceled and unavailable orders.",
        ),
        (
            "Fact_Order_Items",
            "Product Revenue",
            "CALCULATE (\n    SUM ( 'Fact_Order_Items'[price] ),\n    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "01 - Revenue",
            "Recognized item merchandise revenue excluding freight and canceled/unavailable orders.",
        ),
        (
            "Fact_Order_Items",
            "Freight Revenue",
            "CALCULATE (\n    SUM ( 'Fact_Order_Items'[freight_value] ),\n    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "01 - Revenue",
            "Recognized shipping/freight charges excluding canceled and unavailable orders.",
        ),
        (
            "Fact_Order_Items",
            "Freight Share %",
            "DIVIDE ( [Freight Revenue], [Total Revenue] )",
            "0.0%",
            "01 - Revenue",
            "Freight revenue as a percentage of total recognized revenue.",
        ),
        (
            "Fact_Order_Items",
            "Total Items Sold",
            "CALCULATE (\n    COUNTROWS ( 'Fact_Order_Items' ),\n    KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )\n)",
            "#,##0",
            "01 - Revenue",
            "Total line items sold in recognized orders.",
        ),
        (
            "Fact_Order_Items",
            "Revenue Previous Year",
            "VAR _curr = [Total Revenue]\nRETURN\n    IF (\n        NOT ISBLANK ( _curr ),\n        CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Dim_Date'[Date] ) )\n    )",
            "\"R$\" #,##0.00",
            "02 - Time Intelligence",
            "Total Revenue for the same period in the prior calendar year; BLANK when current period has no sales.",
        ),
        (
            "Fact_Order_Items",
            "Revenue YoY %",
            "VAR _curr = [Total Revenue]\nVAR _py = [Revenue Previous Year]\nRETURN\n    IF (\n        NOT ISBLANK ( _curr ) && NOT ISBLANK ( _py ) && _py >= 1000,\n        DIVIDE ( _curr - _py, _py )\n    )",
            "+0.0%;-0.0%;0.0%",
            "02 - Time Intelligence",
            "Year-over-year percentage growth in Total Revenue (guards sparse <R$1,000 launch months in 2016).",
        ),
        (
            "Fact_Order_Items",
            "2018 vs 2017 YoY %",
            "CALCULATE ( [Revenue YoY %], 'Dim_Date'[Year] = 2018 )",
            "+0.00%;-0.00%;0.00%",
            "02 - Time Intelligence",
            "2018 recognized revenue (Jan 1 - Sep 3) compared to full-year 2017 (+21.19%).",
        ),
        (
            "Fact_Order_Items",
            "Revenue Rank by Category",
            "IF (\n    ISINSCOPE ( 'Dim_Products'[Category] ) && NOT ISBLANK ( [Total Revenue] ),\n    RANK (\n        DENSE,\n        ALLSELECTED ( 'Dim_Products'[Category], 'Dim_Products'[Category Group] ),\n        ORDERBY ( [Total Revenue], DESC )\n    )\n)",
            "0",
            "05 - Product",
            "Dynamic dense rank of product category by Total Revenue across all selected categories.",
        ),
        (
            "Fact_Orders",
            "Total Orders",
            "IF (\n    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n    CALCULATE (\n        DISTINCTCOUNT ( 'Fact_Order_Items'[order_id] ),\n        KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )\n    ),\n    IF (\n        ISCROSSFILTERED ( 'Fact_Reviews' ),\n        CALCULATE (\n            DISTINCTCOUNT ( 'Fact_Orders'[order_id] ),\n            KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () ),\n            TREATAS ( VALUES ( 'Fact_Reviews'[order_id] ), 'Fact_Orders'[order_id] )\n        ),\n        CALCULATE (\n            DISTINCTCOUNT ( 'Fact_Orders'[order_id] ),\n            KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () )\n        )\n    )\n)",
            "#,##0",
            "03 - Orders & AOV",
            "Distinct count of recognized orders; adapts cleanly when sliced by product, seller, or review score.",
        ),
        (
            "Fact_Orders",
            "Average Order Value",
            "DIVIDE ( [Total Revenue], [Total Orders] )",
            "\"R$\" #,##0.00",
            "03 - Orders & AOV",
            "Total recognized revenue divided by distinct recognized orders.",
        ),
        (
            "Fact_Orders",
            "Unique Customers",
            "IF (\n    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n    CALCULATE (\n        DISTINCTCOUNT ( 'Fact_Order_Items'[customer_unique_id] ),\n        KEEPFILTERS ( 'Fact_Order_Items'[is_recognized_sale] = TRUE () )\n    ),\n    CALCULATE (\n        DISTINCTCOUNT ( 'Fact_Orders'[customer_unique_id] ),\n        KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () )\n    )\n)",
            "#,##0",
            "04 - Customers",
            "Distinct count of persistent buyers (customer_unique_id) with recognized orders.",
        ),
        (
            "Fact_Orders",
            "New Customers",
            "CALCULATE (\n    DISTINCTCOUNT ( 'Fact_Orders'[customer_unique_id] ),\n    KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () ),\n    KEEPFILTERS ( 'Fact_Orders'[is_new_customer_order] = TRUE () )\n)",
            "#,##0",
            "04 - Customers",
            "Distinct customers placing their first recognized order in the selected context.",
        ),
        (
            "Fact_Orders",
            "Returning Customers",
            "CALCULATE (\n    DISTINCTCOUNT ( 'Fact_Orders'[customer_unique_id] ),\n    KEEPFILTERS ( 'Fact_Orders'[is_recognized_sale] = TRUE () ),\n    KEEPFILTERS ( 'Fact_Orders'[is_returning_customer_order] = TRUE () )\n)",
            "#,##0",
            "04 - Customers",
            "Distinct customers placing a repeat (2nd+) recognized order in the selected context.",
        ),
        (
            "Fact_Orders",
            "New Customer Revenue",
            "CALCULATE (\n    [Total Revenue],\n    KEEPFILTERS ( 'Fact_Orders'[is_new_customer_order] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "04 - Customers",
            "Recognized revenue generated by first-time orders.",
        ),
        (
            "Fact_Orders",
            "Returning Customer Revenue",
            "CALCULATE (\n    [Total Revenue],\n    KEEPFILTERS ( 'Fact_Orders'[is_returning_customer_order] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "04 - Customers",
            "Recognized revenue generated by repeat customer orders.",
        ),
        (
            "Dim_Customers",
            "Repeat Customers",
            "CALCULATE (\n    COUNTROWS ( 'Dim_Customers' ),\n    KEEPFILTERS ( 'Dim_Customers'[is_repeat_customer] = TRUE () )\n)",
            "#,##0",
            "04 - Customers",
            "Unique buyers with 2 or more recognized orders across their history.",
        ),
        (
            "Dim_Customers",
            "Repeat Customer Rate",
            "VAR _validCustomers =\n    CALCULATE (\n        COUNTROWS ( 'Dim_Customers' ),\n        KEEPFILTERS ( 'Dim_Customers'[total_valid_orders] > 0 )\n    )\nRETURN\n    DIVIDE ( [Repeat Customers], _validCustomers )",
            "0.00%",
            "04 - Customers",
            "Share of valid-order customers who purchased more than once.",
        ),
        (
            "Dim_Customers",
            "Churned Customer Count",
            "CALCULATE (\n    COUNTROWS ( 'Dim_Customers' ),\n    KEEPFILTERS ( 'Dim_Customers'[is_churned_proxy] = TRUE () )\n)",
            "#,##0",
            "06 - Churn Risk",
            "Valid customers with >=180 days inactivity relative to 2018-09-03 (analytical churn proxy).",
        ),
        (
            "Dim_Customers",
            "High Value At Risk Count",
            "CALCULATE (\n    COUNTROWS ( 'Dim_Customers' ),\n    KEEPFILTERS ( 'Dim_Customers'[is_high_value_at_risk] = TRUE () )\n)",
            "#,##0",
            "06 - Churn Risk",
            "Top 20% LTV customers who have been inactive for 90+ days relative to 2018-09-03.",
        ),
        (
            "Dim_Customers",
            "Revenue at Risk",
            "CALCULATE (\n    SUM ( 'Dim_Customers'[revenue_at_risk] ),\n    KEEPFILTERS ( 'Dim_Customers'[is_churned_proxy] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "06 - Churn Risk",
            "Historical lifetime revenue of customers in the 180+ day churned-proxy tier.",
        ),
        (
            "Dim_Customers",
            "High Value Revenue at Risk",
            "CALCULATE (\n    SUM ( 'Dim_Customers'[lifetime_total_revenue] ),\n    KEEPFILTERS ( 'Dim_Customers'[is_high_value_at_risk] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "06 - Churn Risk",
            "Historical lifetime revenue of Top 20% LTV customers who are 90+ days inactive.",
        ),
        (
            "Dim_Customers",
            "Avg Days Since Last Purchase",
            "CALCULATE (\n    AVERAGE ( 'Dim_Customers'[days_since_last_purchase] ),\n    KEEPFILTERS ( 'Dim_Customers'[total_valid_orders] > 0 )\n)",
            "#,##0.0",
            "06 - Churn Risk",
            "Mean recency in days relative to dataset reference date 2018-09-03.",
        ),
        (
            "Dim_Customers",
            "Days Inactive",
            "MIN ( 'Dim_Customers'[days_since_last_purchase] )",
            "#,##0",
            "06 - Churn Risk",
            "Days since last valid purchase (for customer-level win-back tables).",
        ),
        (
            "Dim_Customers",
            "Customer Orders",
            "SUM ( 'Dim_Customers'[total_valid_orders] )",
            "#,##0",
            "06 - Churn Risk",
            "Total valid orders placed by the customer.",
        ),
        (
            "Dim_Customers",
            "Customer Lifetime Revenue",
            "SUM ( 'Dim_Customers'[lifetime_total_revenue] )",
            "\"R$\" #,##0.00",
            "06 - Churn Risk",
            "Total historical recognized spend (product + freight) by the customer.",
        ),
        (
            "Fact_Orders",
            "Average Delivery Days",
            "IF (\n    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n    CALCULATE (\n        AVERAGE ( 'Fact_Orders'[delivery_days] ),\n        KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),\n        TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )\n    ),\n    CALCULATE (\n        AVERAGE ( 'Fact_Orders'[delivery_days] ),\n        KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () )\n    )\n)",
            "#,##0.00",
            "07 - Customer Experience",
            "Average calendar days from purchase timestamp to customer delivery across delivered orders.",
        ),
        (
            "Fact_Orders",
            "On-Time Delivery Rate",
            "VAR _deliveredOnTime =\n    IF (\n        ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n        CALCULATE (\n            COUNTROWS ( 'Fact_Orders' ),\n            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),\n            KEEPFILTERS ( 'Fact_Orders'[is_on_time] = 1 ),\n            TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )\n        ),\n        CALCULATE (\n            COUNTROWS ( 'Fact_Orders' ),\n            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),\n            KEEPFILTERS ( 'Fact_Orders'[is_on_time] = 1 )\n        )\n    )\nVAR _deliveredTotal =\n    IF (\n        ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n        CALCULATE (\n            COUNTROWS ( 'Fact_Orders' ),\n            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),\n            KEEPFILTERS ( NOT ISBLANK ( 'Fact_Orders'[is_on_time] ) ),\n            TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )\n        ),\n        CALCULATE (\n            COUNTROWS ( 'Fact_Orders' ),\n            KEEPFILTERS ( 'Fact_Orders'[is_delivered] = TRUE () ),\n            KEEPFILTERS ( NOT ISBLANK ( 'Fact_Orders'[is_on_time] ) )\n        )\n    )\nRETURN\n    DIVIDE ( _deliveredOnTime, _deliveredTotal )",
            "0.00%",
            "07 - Customer Experience",
            "Percentage of delivered orders arriving on or before estimated delivery date.",
        ),
        (
            "Fact_Reviews",
            "Reviewed Orders",
            "CALCULATE (\n    DISTINCTCOUNT ( 'Fact_Reviews'[order_id] ),\n    KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () )\n)",
            "#,##0",
            "07 - Customer Experience",
            "Distinct recognized orders with a customer review.",
        ),
        (
            "Fact_Reviews",
            "Average Review Score",
            "IF (\n    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n    CALCULATE (\n        AVERAGE ( 'Fact_Reviews'[Review Score] ),\n        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),\n        TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )\n    ),\n    CALCULATE (\n        AVERAGE ( 'Fact_Reviews'[Review Score] ),\n        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () )\n    )\n)",
            "0.000",
            "07 - Customer Experience",
            "Mean customer review score (1-5) for recognized orders.",
        ),
        (
            "Fact_Reviews",
            "Negative Review Count",
            "IF (\n    ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n    CALCULATE (\n        COUNTROWS ( 'Fact_Reviews' ),\n        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),\n        KEEPFILTERS ( 'Fact_Reviews'[is_negative_review] = TRUE () ),\n        TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )\n    ),\n    CALCULATE (\n        COUNTROWS ( 'Fact_Reviews' ),\n        KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),\n        KEEPFILTERS ( 'Fact_Reviews'[is_negative_review] = TRUE () )\n    )\n)",
            "#,##0",
            "07 - Customer Experience",
            "Count of 1-star and 2-star reviews on recognized orders (supports category & seller filtering).",
        ),
        (
            "Fact_Reviews",
            "Negative Review Rate",
            "VAR _totalRev =\n    IF (\n        ISCROSSFILTERED ( 'Dim_Products' ) || ISCROSSFILTERED ( 'Dim_Sellers' ),\n        CALCULATE (\n            COUNTROWS ( 'Fact_Reviews' ),\n            KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () ),\n            TREATAS ( VALUES ( 'Fact_Order_Items'[order_id] ), 'Fact_Orders'[order_id] )\n        ),\n        CALCULATE (\n            COUNTROWS ( 'Fact_Reviews' ),\n            KEEPFILTERS ( 'Fact_Reviews'[is_recognized_sale] = TRUE () )\n        )\n    )\nRETURN\n    IF (\n        NOT ISBLANK ( [Total Orders] ),\n        DIVIDE ( [Negative Review Count], _totalRev )\n    )",
            "0.00%",
            "07 - Customer Experience",
            "Share of reviews rated 1 or 2 stars (respects category & seller context).",
        ),
        (
            "Fact_Payments",
            "Payment Value",
            "CALCULATE (\n    SUM ( 'Fact_Payments'[payment_value] ),\n    KEEPFILTERS ( 'Fact_Payments'[is_recognized_sale] = TRUE () )\n)",
            "\"R$\" #,##0.00",
            "08 - Payments",
            "Total payment transaction value for recognized orders (isolated grain).",
        ),
        (
            "Fact_Payments",
            "Avg Installments",
            "CALCULATE (\n    AVERAGE ( 'Fact_Payments'[payment_installments] ),\n    KEEPFILTERS ( 'Fact_Payments'[is_recognized_sale] = TRUE () )\n)",
            "0.0",
            "08 - Payments",
            "Mean payment installment count across recognized payment rows.",
        ),
        (
            "Fact_Cohort_Retention",
            "Customer Retention Rate",
            "DIVIDE (\n    SUM ( 'Fact_Cohort_Retention'[active_customers] ),\n    SUM ( 'Fact_Cohort_Retention'[cohort_size] )\n)",
            "0.00%",
            "09 - Cohort Retention",
            "Cohort active customers divided by original cohort size for the selected cohort month and age.",
        ),
        (
            "Fact_Cohort_Retention",
            "Cohort Active Customers",
            "SUM ( 'Fact_Cohort_Retention'[active_customers] )",
            "#,##0",
            "09 - Cohort Retention",
            "Sum of active customer-month observations across cohort cells.",
        ),
        (
            "Fact_Cohort_Retention",
            "Month-1 Retention Rate",
            "CALCULATE (\n    [Customer Retention Rate],\n    KEEPFILTERS ( 'Fact_Cohort_Retention'[Cohort Age (Months)] = 1 ),\n    KEEPFILTERS ( 'Fact_Cohort_Retention'[is_complete_period] = TRUE () )\n)",
            "0.00%",
            "09 - Cohort Retention",
            "Average retention rate 1 month after first purchase across complete cohorts (0.48%).",
        ),
    ]

    measures_by_table: dict[str, List[str]] = {t: [] for t in tables}
    for tbl, mname, mexpr, mfmt, mfolder, mdesc in measures_meta:
        measures_by_table[tbl].append(measure_block(mname, mexpr, mfmt, mfolder, mdesc))

    table_defs = {
        "Dim_Date": (
            "/// Calendar dimension at daily grain (2016-01-01 to 2018-12-31).",
            "table Dim_Date\n\tdataCategory: Time",
            [
                col_block("date_key", "int64", "date_key", hidden=True),
                col_block("Date", "dateTime", "date", is_key=True, fmt="yyyy-mm-dd"),
                col_block("Year", "int64", "year", fmt="0"),
                col_block("quarter_num", "int64", "quarter_num", hidden=True),
                col_block("Quarter", "string", "quarter", sort_by="quarter_num"),
                col_block("Year Quarter", "string", "year_quarter"),
                col_block("month_num", "int64", "month_num", hidden=True),
                col_block("Month Name", "string", "month_name", sort_by="month_num"),
                col_block("Month Short", "string", "month_short", sort_by="month_num"),
                col_block("Month", "dateTime", "year_month", fmt="yyyy-MM"),
                col_block("year_month_sort", "int64", "year_month_sort", hidden=True),
                col_block("week_of_year", "int64", "week_of_year", hidden=True),
                col_block("day_of_month", "int64", "day_of_month", hidden=True),
                col_block("day_of_week_num", "int64", "day_of_week_num", hidden=True),
                col_block("Day of Week", "string", "day_of_week_name", sort_by="day_of_week_num"),
                col_block("Is Weekend", "boolean", "is_weekend"),
            ],
            "bi_dim_date",
        ),
        "Dim_Geography": (
            "/// Deduplicated Brazilian customer & seller geography with IBGE state centroids.",
            "table Dim_Geography",
            [
                col_block("geo_key", "int64", "geo_key", hidden=True, is_key=True),
                col_block("Zip Prefix", "int64", "zip_code_prefix", data_cat="PostalCode"),
                col_block("City", "string", "city", data_cat="City"),
                col_block("UF", "string", "state_code", data_cat="StateOrProvince"),
                col_block("State Name", "string", "state_name", data_cat="StateOrProvince"),
                col_block("Region", "string", "macro_region", data_cat="Continent"),
                col_block("Country", "string", "country", data_cat="Country"),
                col_block("state_lat", "double", "state_lat", hidden=True),
                col_block("state_lon", "double", "state_lon", hidden=True),
            ],
            "bi_dim_geography",
        ),
        "Dim_Products": (
            "/// Product catalog with English-translated categories and macro groupings.",
            "table Dim_Products",
            [
                col_block("product_id", "string", "product_id", hidden=True, is_key=True),
                col_block("category_name_pt", "string", "category_name_pt", hidden=True),
                col_block("category_name_en", "string", "category_name_en", hidden=True),
                col_block("Category", "string", "category_display_name"),
                col_block("Category Group", "string", "category_group"),
                col_block("product_name_length", "int64", "product_name_length", hidden=True),
                col_block("product_description_length", "int64", "product_description_length", hidden=True),
                col_block("product_photos_qty", "int64", "product_photos_qty", hidden=True),
                col_block("product_weight_g", "double", "product_weight_g", hidden=True),
                col_block("product_length_cm", "double", "product_length_cm", hidden=True),
                col_block("product_height_cm", "double", "product_height_cm", hidden=True),
                col_block("product_width_cm", "double", "product_width_cm", hidden=True),
                col_block("product_volume_cm3", "double", "product_volume_cm3", hidden=True),
            ],
            "bi_dim_products",
        ),
        "Dim_Sellers": (
            "/// Marketplace sellers (3,095 distinct seller accounts).",
            "table Dim_Sellers",
            [
                col_block("Seller ID", "string", "seller_id", is_key=True),
                col_block("seller_geo_key", "int64", "seller_geo_key", hidden=True),
                col_block("seller_zip_code_prefix", "int64", "seller_zip_code_prefix", hidden=True),
                col_block("Seller City", "string", "seller_city"),
                col_block("Seller State", "string", "seller_state"),
                col_block("Seller Region", "string", "seller_region"),
            ],
            "bi_dim_sellers",
        ),
        "Dim_Customers": (
            "/// Persistent customer dimension at customer_unique_id grain (96,096 buyers) with LTV and 180-day churn proxy.",
            "table Dim_Customers",
            [
                col_block("Customer ID", "string", "customer_unique_id", is_key=True),
                col_block("customer_geo_key", "int64", "customer_geo_key", hidden=True),
                col_block("City", "string", "customer_city"),
                col_block("State", "string", "customer_state"),
                col_block("Region", "string", "customer_region"),
                col_block("First Purchase", "dateTime", "first_order_date", fmt="yyyy-mm-dd"),
                col_block("Last Purchase", "dateTime", "last_order_date", fmt="yyyy-mm-dd"),
                col_block("First Purchase Month", "dateTime", "first_purchase_month", fmt="yyyy-MM"),
                col_block("total_valid_orders", "int64", "total_valid_orders", hidden=True),
                col_block("has_only_canceled_orders", "boolean", "has_only_canceled_orders", hidden=True),
                col_block("lifetime_product_revenue", "double", "lifetime_product_revenue", hidden=True),
                col_block("lifetime_freight_revenue", "double", "lifetime_freight_revenue", hidden=True),
                col_block("lifetime_total_revenue", "double", "lifetime_total_revenue", hidden=True),
                col_block("avg_order_value", "double", "avg_order_value", hidden=True),
                col_block("days_since_last_purchase", "double", "days_since_last_purchase", hidden=True),
                col_block("is_repeat_customer", "boolean", "is_repeat_customer", hidden=True),
                col_block("Purchase Frequency", "string", "frequency_bucket"),
                col_block("Value Segment", "string", "value_segment"),
                col_block("Risk Tier", "string", "churn_risk_tier"),
                col_block("is_churned_proxy", "boolean", "is_churned_proxy", hidden=True),
                col_block("is_high_value_at_risk", "boolean", "is_high_value_at_risk", hidden=True),
                col_block("revenue_at_risk", "double", "revenue_at_risk", hidden=True),
            ],
            "bi_dim_customers",
        ),
        "Fact_Orders": (
            "/// Order header fact table at 1-row-per-order grain (99,441 rows).",
            "table Fact_Orders",
            [
                col_block("order_id", "string", "order_id", is_key=True, hidden=True),
                col_block("customer_id", "string", "customer_id", hidden=True),
                col_block("customer_unique_id", "string", "customer_unique_id", hidden=True),
                col_block("customer_geo_key", "int64", "customer_geo_key", hidden=True),
                col_block("Order Status", "string", "order_status"),
                col_block("Status Group", "string", "order_status_group"),
                col_block("is_recognized_sale", "boolean", "is_recognized_sale", hidden=True),
                col_block("is_delivered", "boolean", "is_delivered", hidden=True),
                col_block("order_date_key", "int64", "order_date_key", hidden=True),
                col_block("order_date", "dateTime", "order_date", hidden=True, fmt="yyyy-mm-dd"),
                col_block("order_purchase_timestamp", "dateTime", "order_purchase_timestamp", hidden=True),
                col_block("order_approved_at", "dateTime", "order_approved_at", hidden=True),
                col_block("order_delivered_carrier_date", "dateTime", "order_delivered_carrier_date", hidden=True),
                col_block("order_delivered_customer_date", "dateTime", "order_delivered_customer_date", hidden=True),
                col_block("order_estimated_delivery_date", "dateTime", "order_estimated_delivery_date", hidden=True),
                col_block("delivery_days", "double", "delivery_days", hidden=True),
                col_block("estimated_days", "double", "estimated_days", hidden=True),
                col_block("delay_days", "double", "delay_days", hidden=True),
                col_block("is_on_time", "double", "is_on_time", hidden=True),
                col_block("Delivery SLA Bucket", "string", "delivery_delay_bucket"),
                col_block("order_product_revenue", "double", "order_product_revenue", hidden=True),
                col_block("order_freight_value", "double", "order_freight_value", hidden=True),
                col_block("order_total_revenue", "double", "order_total_revenue", hidden=True),
                col_block("item_count", "int64", "item_count", hidden=True),
                col_block("customer_order_seq", "double", "customer_order_seq", hidden=True),
                col_block("is_new_customer_order", "boolean", "is_new_customer_order", hidden=True),
                col_block("is_returning_customer_order", "boolean", "is_returning_customer_order", hidden=True),
                col_block("cohort_month_date", "dateTime", "cohort_month_date", hidden=True),
                col_block("cohort_age_months", "double", "cohort_age_months", hidden=True),
            ],
            "bi_fact_orders",
        ),
        "Fact_Order_Items": (
            "/// Order line-item fact table at (order_id, order_item_id) grain (112,650 rows).",
            "table Fact_Order_Items",
            [
                col_block("order_item_sk", "int64", "order_item_sk", hidden=True, is_key=True),
                col_block("order_id", "string", "order_id", hidden=True),
                col_block("order_item_id", "int64", "order_item_id", hidden=True),
                col_block("product_id", "string", "product_id", hidden=True),
                col_block("seller_id", "string", "seller_id", hidden=True),
                col_block("customer_unique_id", "string", "customer_unique_id", hidden=True),
                col_block("order_date_key", "int64", "order_date_key", hidden=True),
                col_block("order_date", "dateTime", "order_date", hidden=True),
                col_block("shipping_limit_date", "dateTime", "shipping_limit_date", hidden=True),
                col_block("price", "double", "price", hidden=True),
                col_block("freight_value", "double", "freight_value", hidden=True),
                col_block("total_item_value", "double", "total_item_value", hidden=True),
                col_block("is_recognized_sale", "boolean", "is_recognized_sale", hidden=True),
                col_block("is_delivered", "boolean", "is_delivered", hidden=True),
            ],
            "bi_fact_order_items",
        ),
        "Fact_Payments": (
            "/// Payment sequence fact table (103,886 rows) kept separate from order items to avoid revenue duplication.",
            "table Fact_Payments",
            [
                col_block("payment_sk", "int64", "payment_sk", hidden=True, is_key=True),
                col_block("order_id", "string", "order_id", hidden=True),
                col_block("order_date_key", "int64", "order_date_key", hidden=True),
                col_block("payment_sequential", "int64", "payment_sequential", hidden=True),
                col_block("payment_type", "string", "payment_type", hidden=True),
                col_block("Payment Method", "string", "payment_type_display"),
                col_block("payment_installments", "int64", "payment_installments", hidden=True),
                col_block("payment_value", "double", "payment_value", hidden=True),
                col_block("is_recognized_sale", "boolean", "is_recognized_sale", hidden=True),
            ],
            "bi_fact_payments",
        ),
        "Fact_Reviews": (
            "/// Deduplicated review fact table at (order_id, review_id) grain (99,224 rows).",
            "table Fact_Reviews",
            [
                col_block("review_sk", "int64", "review_sk", hidden=True, is_key=True),
                col_block("review_id", "string", "review_id", hidden=True),
                col_block("order_id", "string", "order_id", hidden=True),
                col_block("order_date_key", "int64", "order_date_key", hidden=True),
                col_block("Review Score", "int64", "review_score"),
                col_block("has_comment", "boolean", "has_comment", hidden=True),
                col_block("is_negative_review", "boolean", "is_negative_review", hidden=True),
                col_block("is_latest_order_review", "boolean", "is_latest_order_review", hidden=True),
                col_block("review_creation_date", "dateTime", "review_creation_date", hidden=True),
                col_block("review_answer_timestamp", "dateTime", "review_answer_timestamp", hidden=True),
                col_block("is_recognized_sale", "boolean", "is_recognized_sale", hidden=True),
            ],
            "bi_fact_reviews",
        ),
        "Fact_Cohort_Retention": (
            "/// Pre-aggregated monthly cohort retention matrix (cohort_month_date x cohort_age_months).",
            "table Fact_Cohort_Retention",
            [
                col_block("cohort_month_date", "dateTime", "cohort_month_date", hidden=True),
                col_block("Cohort Month", "dateTime", "cohort_month_label", fmt="yyyy-MM"),
                col_block("Cohort Age (Months)", "double", "cohort_age_months", fmt="0"),
                col_block("calendar_month_date", "dateTime", "calendar_month_date", hidden=True),
                col_block("cohort_size", "int64", "cohort_size", hidden=True),
                col_block("active_customers", "int64", "active_customers", hidden=True),
                col_block("cohort_orders", "int64", "cohort_orders", hidden=True),
                col_block("cohort_revenue", "double", "cohort_revenue", hidden=True),
                col_block("retention_rate", "double", "retention_rate", hidden=True),
                col_block("is_complete_period", "boolean", "is_complete_period", hidden=True),
            ],
            "bi_fact_cohort_retention",
        ),
    }

    for tname, (tdesc, header, cols, entity) in table_defs.items():
        parts = [tdesc, header]
        if measures_by_table[tname]:
            parts.append("")
            parts.append("\n\n".join(measures_by_table[tname]))
        parts.append("")
        parts.append("\n\n".join(cols))
        parts.append("")
        parts.append(partition_block(tname, entity))
        write_utf8(TABLES_DIR / f"{tname}.tmdl", "\n".join(parts))

    md = [
        "# DAX Measures Catalog — Olist E-Commerce Intelligence Platform",
        "",
        f"Total validated measures: **{len(measures_meta)}**",
        "",
    ]
    for tbl, mname, mexpr, mfmt, mfolder, mdesc in measures_meta:
        md.extend([
            f"### `{mname}` (`{tbl}` | Folder: `{mfolder}`)",
            f"- **Definition:** {mdesc}",
            f"- **Format:** `{mfmt}`",
            "```dax",
            f"{mname} =",
            mexpr,
            "```",
            "",
        ])
    write_utf8(MEASURES_DOC, "\n".join(md))
    print(f"Built TMDL semantic model ({len(tables)} tables, {len(measures_meta)} measures) at {MODEL_DIR}")


if __name__ == "__main__":
    build_model()
