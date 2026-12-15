"""Pytest suite for Olist ETL pipeline, star schema integrity, and business logic."""

from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from data_validation import validate_processed_data
from generate_summary import compute_ground_truth

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
VALIDATION_DIR = PROJECT_ROOT / "data" / "validation"


def test_all_processed_tables_exist():
    expected = [
        "Dim_Date.csv",
        "Dim_Geography.csv",
        "Dim_Products.csv",
        "Dim_Sellers.csv",
        "Dim_Customers.csv",
        "Fact_Orders.csv",
        "Fact_Order_Items.csv",
        "Fact_Payments.csv",
        "Fact_Reviews.csv",
        "Fact_Cohort_Retention.csv",
    ]
    for fname in expected:
        p = PROCESSED_DIR / fname
        assert p.exists() and p.stat().st_size > 0, f"Missing processed table: {fname}"


def test_validation_suite_passes():
    report = validate_processed_data(PROCESSED_DIR, VALIDATION_DIR)
    assert report["all_passed"] is True
    assert report["table_row_counts"]["Dim_Customers"] == 96096
    assert report["table_row_counts"]["Fact_Orders"] == 99441
    assert report["table_row_counts"]["Fact_Order_Items"] == 112650


def test_customer_order_sequence_and_repeat_consistency():
    orders = pd.read_csv(PROCESSED_DIR / "Fact_Orders.csv")
    customers = pd.read_csv(PROCESSED_DIR / "Dim_Customers.csv")

    rec = orders[orders["is_recognized_sale"] == True]
    assert int(rec["is_new_customer_order"].sum()) == int(rec["customer_unique_id"].nunique())

    repeat_from_orders = int(rec.groupby("customer_unique_id")["order_id"].nunique().gt(1).sum())
    repeat_from_dim = int(customers["is_repeat_customer"].sum())
    assert repeat_from_orders == repeat_from_dim


def test_ground_truth_metrics_sanity():
    gt = compute_ground_truth(PROCESSED_DIR)
    k = gt["kpis"]
    assert k["total_orders"] == 98207
    assert abs(k["total_revenue"] - (k["product_revenue"] + k["freight_revenue"])) < 0.05
    assert 0 < k["repeat_customer_rate_pct"] < 10
    assert 1.0 <= k["avg_review_score"] <= 5.0
    assert 0.0 <= k["on_time_delivery_rate_pct"] <= 100.0
