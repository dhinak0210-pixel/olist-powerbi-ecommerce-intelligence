"""
Generate independent ground-truth KPI & business summary metrics from processed tables.
Used in Stage 3 to cross-validate Power BI DAX measures against Python calculations.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
VALIDATION_DIR = BASE_DIR / "data" / "validation"


def compute_ground_truth(processed_dir: Path = PROCESSED_DIR) -> Dict[str, Any]:
    orders = pd.read_csv(processed_dir / "Fact_Orders.csv")
    items = pd.read_csv(processed_dir / "Fact_Order_Items.csv")
    customers = pd.read_csv(processed_dir / "Dim_Customers.csv")
    products = pd.read_csv(processed_dir / "Dim_Products.csv")
    reviews = pd.read_csv(processed_dir / "Fact_Reviews.csv")
    payments = pd.read_csv(processed_dir / "Fact_Payments.csv")
    cohort = pd.read_csv(processed_dir / "Fact_Cohort_Retention.csv")
    dates = pd.read_csv(processed_dir / "Dim_Date.csv")

    rec_orders = orders[orders["is_recognized_sale"] == True].copy()
    rec_items = items[items["is_recognized_sale"] == True].copy()
    rec_reviews = reviews[reviews["is_recognized_sale"] == True].copy()
    rec_payments = payments[payments["is_recognized_sale"] == True].copy()

    # Core KPIs (matching DAX measure definitions)
    product_revenue = round(float(rec_items["price"].sum()), 2)
    freight_revenue = round(float(rec_items["freight_value"].sum()), 2)
    total_revenue = round(float(rec_items["total_item_value"].sum()), 2)
    total_orders = int(rec_orders["order_id"].nunique())
    unique_customers = int(rec_orders["customer_unique_id"].nunique())
    aov = round(total_revenue / total_orders, 2)

    # Yearly revenue & YoY
    rec_items_dt = rec_items.merge(dates[["date_key", "year", "year_month"]], left_on="order_date_key", right_on="date_key", how="left")
    rev_by_year = rec_items_dt.groupby("year")["total_item_value"].sum().round(2).to_dict()
    rev_2017 = float(rev_by_year.get(2017, 0.0))
    rev_2018 = float(rev_by_year.get(2018, 0.0))
    rev_yoy_2018_pct = round((rev_2018 - rev_2017) / rev_2017 * 100.0, 2) if rev_2017 else None

    # Customer metrics
    valid_customers = customers[customers["total_valid_orders"] > 0]
    repeat_customers = int(valid_customers["is_repeat_customer"].sum())
    repeat_customer_rate = round(repeat_customers / len(valid_customers) * 100.0, 2)
    new_customer_orders = int((rec_orders["is_new_customer_order"] == True).sum())
    returning_customer_orders = int((rec_orders["is_returning_customer_order"] == True).sum())

    # Churn metrics (180-day threshold anchored to 2018-09-03)
    churned_count = int(valid_customers["is_churned_proxy"].sum())
    high_value_at_risk_count = int(valid_customers["is_high_value_at_risk"].sum())
    high_value_churned_count = int(
        valid_customers[
            (valid_customers["value_segment"] == "High Value (Top 20%)")
            & (valid_customers["is_churned_proxy"] == True)
        ].shape[0]
    )
    revenue_at_risk_churned = round(float(valid_customers["revenue_at_risk"].sum()), 2)
    revenue_at_risk_high_value = round(
        float(valid_customers.loc[valid_customers["is_high_value_at_risk"] == True, "lifetime_total_revenue"].sum()),
        2,
    )

    # Delivery & CX metrics
    delivered_orders = rec_orders[rec_orders["is_delivered"] == True]
    avg_delivery_days = round(float(delivered_orders["delivery_days"].dropna().mean()), 2)
    on_time_rate = round(float(delivered_orders["is_on_time"].dropna().mean()) * 100.0, 2)
    avg_review_score = round(float(rec_reviews["review_score"].mean()), 3)

    # Top 10 Categories by Total Revenue
    cat_df = (
        rec_items.merge(products[["product_id", "category_display_name"]], on="product_id", how="left")
        .groupby("category_display_name", as_index=False)
        .agg(
            total_revenue=("total_item_value", "sum"),
            product_revenue=("price", "sum"),
            orders=("order_id", "nunique"),
            items=("order_item_sk", "count"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    cat_df["aov"] = (cat_df["total_revenue"] / cat_df["orders"]).round(2)
    cat_df["total_revenue"] = cat_df["total_revenue"].round(2)
    cat_df["product_revenue"] = cat_df["product_revenue"].round(2)
    cat_df["rank"] = np.arange(1, len(cat_df) + 1)

    # Top 10 States by Total Revenue
    state_df = (
        rec_orders.merge(
            customers[["customer_unique_id", "customer_state"]],
            on="customer_unique_id",
            how="left",
        )
        .groupby("customer_state", as_index=False)
        .agg(
            total_revenue=("order_total_revenue", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    state_df["total_revenue"] = state_df["total_revenue"].round(2)

    # Delay bucket vs review score
    delay_rev = (
        delivered_orders.merge(
            rec_reviews.groupby("order_id", as_index=False)["review_score"].mean(),
            on="order_id",
            how="inner",
        )
        .groupby("delivery_delay_bucket", as_index=False)
        .agg(orders=("order_id", "nunique"), avg_review=("review_score", "mean"))
    )
    delay_rev["avg_review"] = delay_rev["avg_review"].round(3)

    # Cohort retention summary (Month 1, 2, 3 complete periods)
    complete_cohort = cohort[cohort["is_complete_period"] == True]
    cohort_age_summary = (
        complete_cohort[complete_cohort["cohort_age_months"].isin([0, 1, 2, 3, 6])]
        .groupby("cohort_age_months", as_index=False)["retention_rate"]
        .mean()
    )
    cohort_age_summary["retention_pct"] = (cohort_age_summary["retention_rate"] * 100.0).round(3)

    # Payment mix
    pay_mix = (
        rec_payments.groupby("payment_type_display", as_index=False)
        .agg(payment_value=("payment_value", "sum"), orders=("order_id", "nunique"))
        .sort_values("payment_value", ascending=False)
    )
    pay_mix["payment_value"] = pay_mix["payment_value"].round(2)

    summary: Dict[str, Any] = {
        "kpis": {
            "total_revenue": total_revenue,
            "product_revenue": product_revenue,
            "freight_revenue": freight_revenue,
            "total_orders": total_orders,
            "unique_customers_valid": unique_customers,
            "unique_customers_all_dim": int(len(customers)),
            "average_order_value": aov,
            "repeat_customers": repeat_customers,
            "repeat_customer_rate_pct": repeat_customer_rate,
            "new_customer_orders": new_customer_orders,
            "returning_customer_orders": returning_customer_orders,
            "churned_customer_count_180d": churned_count,
            "high_value_at_risk_90plus_count": high_value_at_risk_count,
            "high_value_churned_180plus_count": high_value_churned_count,
            "revenue_at_risk_all_churned_180d": revenue_at_risk_churned,
            "revenue_at_risk_high_value_90plus": revenue_at_risk_high_value,
            "avg_review_score": avg_review_score,
            "avg_delivery_days": avg_delivery_days,
            "on_time_delivery_rate_pct": on_time_rate,
        },
        "revenue_by_year": {str(k): v for k, v in rev_by_year.items()},
        "revenue_yoy_2018_vs_2017_pct": rev_yoy_2018_pct,
        "top_10_categories": cat_df.head(10).to_dict(orient="records"),
        "top_10_states": state_df.head(10).to_dict(orient="records"),
        "delivery_delay_vs_review": delay_rev.to_dict(orient="records"),
        "cohort_avg_retention_complete": cohort_age_summary.to_dict(orient="records"),
        "payment_mix": pay_mix.to_dict(orient="records"),
    }
    return summary


def write_summary(processed_dir: Path = PROCESSED_DIR, validation_dir: Path = VALIDATION_DIR) -> Dict[str, Any]:
    validation_dir.mkdir(parents=True, exist_ok=True)
    summary = compute_ground_truth(processed_dir)

    json_path = validation_dir / "ground_truth_metrics.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    k = summary["kpis"]
    md_lines = [
        "# Olist Ground-Truth Validation Summary (Python)",
        "",
        "## Core Business Metrics (Recognized Sales = Non-Canceled, Non-Unavailable)",
        f"- **Total Revenue (Product + Freight):** R\\$ {k['total_revenue']:,.2f}",
        f"- **Product Revenue:** R\\$ {k['product_revenue']:,.2f}",
        f"- **Freight Revenue:** R\\$ {k['freight_revenue']:,.2f}",
        f"- **Total Recognized Orders:** {k['total_orders']:,}",
        f"- **Average Order Value (AOV):** R\\$ {k['average_order_value']:,.2f}",
        f"- **Unique Customers (Valid Orders):** {k['unique_customers_valid']:,} (All Dim_Customers: {k['unique_customers_all_dim']:,})",
        f"- **Repeat Customer Rate:** {k['repeat_customer_rate_pct']:.2f}% ({k['repeat_customers']:,} repeat buyers)",
        f"- **New vs Returning Orders:** {k['new_customer_orders']:,} New / {k['returning_customer_orders']:,} Returning",
        f"- **Churned Customer Proxy (180+ days since 2018-09-03):** {k['churned_customer_count_180d']:,}",
        f"- **High-Value Customers At Risk (Top 20% LTV, 90+ days):** {k['high_value_at_risk_90plus_count']:,} (R\\$ {k['revenue_at_risk_high_value_90plus']:,.2f})",
        f"- **Revenue at Risk (All 180+d Churned Proxy):** R\\$ {k['revenue_at_risk_all_churned_180d']:,.2f}",
        f"- **Average Review Score:** {k['avg_review_score']:.3f} / 5.0",
        f"- **Average Delivery Days:** {k['avg_delivery_days']:.2f} days",
        f"- **On-Time Delivery Rate:** {k['on_time_delivery_rate_pct']:.2f}%",
        "",
        "## Yearly Revenue",
    ]
    for yr, val in summary["revenue_by_year"].items():
        md_lines.append(f"- **{yr}:** R\\$ {val:,.2f}")
    md_lines.append(f"- **2018 vs 2017 YoY (Full-Year Raw):** {summary['revenue_yoy_2018_vs_2017_pct']}% *(note: 2018 ends 2018-09-03)*")
    md_lines.extend(["", "## Top 5 Categories by Total Revenue"])
    for row in summary["top_10_categories"][:5]:
        md_lines.append(
            f"- #{row['rank']} **{row['category_display_name']}**: R\\$ {row['total_revenue']:,.2f} ({row['orders']:,} orders, AOV R\\$ {row['aov']:,.2f})"
        )

    md_path = validation_dir / "executive_metrics_summary.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    write_summary()
