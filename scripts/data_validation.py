"""
Data quality and star-schema integrity validator for processed Olist tables.
Writes `data/validation/validation_report.json` and raises on critical errors.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
VALIDATION_DIR = BASE_DIR / "data" / "validation"


def validate_processed_data(processed_dir: Path = PROCESSED_DIR, validation_dir: Path = VALIDATION_DIR) -> Dict[str, Any]:
    validation_dir.mkdir(parents=True, exist_ok=True)

    dim_date = pd.read_csv(processed_dir / "Dim_Date.csv")
    dim_geo = pd.read_csv(processed_dir / "Dim_Geography.csv")
    dim_products = pd.read_csv(processed_dir / "Dim_Products.csv")
    dim_sellers = pd.read_csv(processed_dir / "Dim_Sellers.csv")
    dim_customers = pd.read_csv(processed_dir / "Dim_Customers.csv")
    fact_orders = pd.read_csv(processed_dir / "Fact_Orders.csv")
    fact_items = pd.read_csv(processed_dir / "Fact_Order_Items.csv")
    fact_payments = pd.read_csv(processed_dir / "Fact_Payments.csv")
    fact_reviews = pd.read_csv(processed_dir / "Fact_Reviews.csv")
    fact_cohort = pd.read_csv(processed_dir / "Fact_Cohort_Retention.csv")

    checks: List[Dict[str, Any]] = []

    def add_check(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    # 1. Primary Key uniqueness
    pk_specs = [
        ("Dim_Date.date_key", dim_date["date_key"]),
        ("Dim_Geography.geo_key", dim_geo["geo_key"]),
        ("Dim_Products.product_id", dim_products["product_id"]),
        ("Dim_Sellers.seller_id", dim_sellers["seller_id"]),
        ("Dim_Customers.customer_unique_id", dim_customers["customer_unique_id"]),
        ("Fact_Orders.order_id", fact_orders["order_id"]),
        ("Fact_Order_Items.order_item_sk", fact_items["order_item_sk"]),
        ("Fact_Payments.payment_sk", fact_payments["payment_sk"]),
        ("Fact_Reviews.review_sk", fact_reviews["review_sk"]),
    ]
    for name, s in pk_specs:
        dups = int(s.duplicated().sum())
        nulls = int(s.isna().sum())
        add_check(f"PK unique & non-null: {name}", dups == 0 and nulls == 0, f"dups={dups}, nulls={nulls}")

    # 2. Foreign Key referential integrity
    fk_specs = [
        ("Fact_Orders.order_date_key -> Dim_Date", fact_orders["order_date_key"], dim_date["date_key"]),
        ("Fact_Orders.customer_unique_id -> Dim_Customers", fact_orders["customer_unique_id"], dim_customers["customer_unique_id"]),
        ("Fact_Orders.customer_geo_key -> Dim_Geography", fact_orders["customer_geo_key"], dim_geo["geo_key"]),
        ("Fact_Order_Items.order_id -> Fact_Orders", fact_items["order_id"], fact_orders["order_id"]),
        ("Fact_Order_Items.product_id -> Dim_Products", fact_items["product_id"], dim_products["product_id"]),
        ("Fact_Order_Items.seller_id -> Dim_Sellers", fact_items["seller_id"], dim_sellers["seller_id"]),
        ("Fact_Payments.order_id -> Fact_Orders", fact_payments["order_id"], fact_orders["order_id"]),
        ("Fact_Reviews.order_id -> Fact_Orders", fact_reviews["order_id"], fact_orders["order_id"]),
    ]
    for name, child, parent in fk_specs:
        orphans = int((~child.isin(set(parent))).sum())
        add_check(f"FK integrity: {name}", orphans == 0, f"orphans={orphans}")

    # 3. Revenue anti-duplication reconciliation
    rec_items = fact_items[fact_items["is_recognized_sale"] == True]
    rec_orders = fact_orders[fact_orders["is_recognized_sale"] == True]
    item_prod_rev = round(float(rec_items["price"].sum()), 2)
    order_prod_rev = round(float(rec_orders["order_product_revenue"].sum()), 2)
    item_tot_rev = round(float(rec_items["total_item_value"].sum()), 2)
    order_tot_rev = round(float(rec_orders["order_total_revenue"].sum()), 2)
    add_check(
        "Revenue reconciliation (Items == Orders for recognized sales)",
        abs(item_prod_rev - order_prod_rev) < 0.05 and abs(item_tot_rev - order_tot_rev) < 0.05,
        f"items_prod={item_prod_rev}, orders_prod={order_prod_rev}, items_tot={item_tot_rev}, orders_tot={order_tot_rev}",
    )

    # 4. Canceled & unavailable excluded from recognized sales
    bad_rec = int(fact_orders[fact_orders["order_status"].isin(["canceled", "unavailable"]) & (fact_orders["is_recognized_sale"] == True)].shape[0])
    add_check("Canceled/unavailable excluded from is_recognized_sale", bad_rec == 0, f"violations={bad_rec}")

    # 5. Category translation completeness
    null_cats = int(dim_products["category_name_en"].isna().sum() + dim_products["category_display_name"].isna().sum())
    add_check("All product categories translated/mapped", null_cats == 0, f"null_categories={null_cats}")

    # 6. Cohort Month 0 retention == 1.0
    m0 = fact_cohort[fact_cohort["cohort_age_months"] == 0]
    m0_bad = int((m0["retention_rate"] != 1.0).sum())
    add_check("Cohort Month 0 retention == 100%", m0_bad == 0 and len(m0) > 0, f"cohorts={len(m0)}, non_100pct={m0_bad}")

    # 7. Churn reference date check (max valid date == 2018-09-03)
    max_valid_date = str(rec_orders["order_date"].max())
    min_days = int(dim_customers.loc[dim_customers["total_valid_orders"] > 0, "days_since_last_purchase"].min())
    add_check(
        "Churn reference date anchored to 2018-09-03 (min days_since_last_purchase == 0)",
        max_valid_date == "2018-09-03" and min_days == 0,
        f"max_valid_date={max_valid_date}, min_days_since_last_purchase={min_days}",
    )

    all_passed = all(c["passed"] for c in checks)
    report = {
        "all_passed": all_passed,
        "total_checks": len(checks),
        "passed_checks": sum(1 for c in checks if c["passed"]),
        "table_row_counts": {
            "Dim_Date": len(dim_date),
            "Dim_Geography": len(dim_geo),
            "Dim_Products": len(dim_products),
            "Dim_Sellers": len(dim_sellers),
            "Dim_Customers": len(dim_customers),
            "Fact_Orders": len(fact_orders),
            "Fact_Order_Items": len(fact_items),
            "Fact_Payments": len(fact_payments),
            "Fact_Reviews": len(fact_reviews),
            "Fact_Cohort_Retention": len(fact_cohort),
        },
        "checks": checks,
    }
    out_path = validation_dir / "validation_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if not all_passed:
        failed = [c for c in checks if not c["passed"]]
        raise AssertionError(f"Validation failed: {failed}")
    return report


if __name__ == "__main__":
    res = validate_processed_data()
    print(f"Validation PASSED: {res['passed_checks']}/{res['total_checks']} checks passed.")
