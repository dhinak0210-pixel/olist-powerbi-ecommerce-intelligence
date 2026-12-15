"""
Cross-validates live Power BI Semantic Model DAX measures via Power BI REST
`executeQueries` (invoked through authenticated `fab api -A powerbi`) against
the independent Python ground-truth metrics in `data/validation/ground_truth_metrics.json`.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
VALIDATION_DIR = BASE_DIR / "data" / "validation"
WS_ID = "69e79523-7d00-4ab7-9e53-f43fd6ff2a8f"
MODEL_ID = "70b668c0-dcfa-47a4-87a6-377a9bc0d496"


def run_dax(query: str) -> List[Dict[str, Any]]:
    payload = {"queries": [{"query": query}], "serializerSettings": {"includeNulls": True}}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(payload, tf)
        tmp_path = tf.name
    try:
        cmd = [
            "fab", "api", "-A", "powerbi", "-X", "post",
            f"groups/{WS_ID}/datasets/{MODEL_ID}/executeQueries",
            "-i", tmp_path,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        out = json.loads(res.stdout)
        if out.get("status_code") != 200:
            raise RuntimeError(f"executeQueries HTTP {out.get('status_code')}: {out}")
        results = out["text"]["results"]
        if "error" in results[0]:
            raise RuntimeError(f"DAX error: {results[0]['error']}")
        tables = results[0].get("tables", [])
        return tables[0].get("rows", []) if tables else []
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def main() -> None:
    gt = json.loads((VALIDATION_DIR / "ground_truth_metrics.json").read_text(encoding="utf-8"))
    k = gt["kpis"]

    # 1. Core scalar KPIs
    kpi_rows = run_dax("""
    EVALUATE
    ROW(
        "Total Revenue", [Total Revenue],
        "Product Revenue", [Product Revenue],
        "Freight Revenue", [Freight Revenue],
        "Total Orders", [Total Orders],
        "Average Order Value", [Average Order Value],
        "Unique Customers", [Unique Customers],
        "Repeat Customers", [Repeat Customers],
        "Repeat Customer Rate", [Repeat Customer Rate],
        "New Customers", [New Customers],
        "Returning Customers", [Returning Customers],
        "Churned Customer Count", [Churned Customer Count],
        "High Value At Risk Count", [High Value At Risk Count],
        "Revenue at Risk", [Revenue at Risk],
        "High Value Revenue at Risk", [High Value Revenue at Risk],
        "Average Review Score", [Average Review Score],
        "Average Delivery Days", [Average Delivery Days],
        "On-Time Delivery Rate", [On-Time Delivery Rate],
        "Payment Value", [Payment Value]
    )
    """)
    dax_kpis = {key.strip("[]"): val for key, val in kpi_rows[0].items()}

    # 2. Yearly Revenue + YoY %
    yoy_rows = run_dax("""
    EVALUATE
    SUMMARIZECOLUMNS(
        'Dim_Date'[Year],
        "Total Revenue", [Total Revenue],
        "Revenue PY", [Revenue Previous Year],
        "Revenue YoY Pct", [Revenue YoY %]
    )
    ORDER BY 'Dim_Date'[Year]
    """)

    # 3. Top 5 Categories (tests cross-table Product -> Items -> Orders/Reviews logic)
    cat_rows = run_dax("""
    EVALUATE
    TOPN(
        5,
        SUMMARIZECOLUMNS(
            'Dim_Products'[Category],
            "Total Revenue", [Total Revenue],
            "Total Orders", [Total Orders],
            "AOV", [Average Order Value],
            "Rank", [Revenue Rank by Category],
            "Avg Review", [Average Review Score]
        ),
        [Total Revenue], DESC
    )
    ORDER BY [Total Revenue] DESC
    """)

    # 4. Cohort Retention (Month 0 and Month 1 average across complete periods)
    cohort_rows = run_dax("""
    EVALUATE
    FILTER(
        SUMMARIZECOLUMNS(
            'Fact_Cohort_Retention'[Cohort Age (Months)],
            'Fact_Cohort_Retention'[is_complete_period],
            "Retention Rate", [Customer Retention Rate],
            "Active Customers", [Cohort Active Customers]
        ),
        'Fact_Cohort_Retention'[is_complete_period] = TRUE()
        && 'Fact_Cohort_Retention'[Cohort Age (Months)] <= 2
    )
    ORDER BY 'Fact_Cohort_Retention'[Cohort Age (Months)]
    """)

    # Assert numeric parity with Python ground truth
    checks = []
    def check_close(name: str, dax_val: float, py_val: float, tol: float = 0.05) -> None:
        diff = abs(float(dax_val) - float(py_val))
        passed = diff <= tol
        checks.append({
            "metric": name,
            "dax": round(float(dax_val), 4),
            "python": round(float(py_val), 4),
            "diff": round(diff, 6),
            "passed": passed,
        })

    check_close("Total Revenue", dax_kpis["Total Revenue"], k["total_revenue"], 0.1)
    check_close("Product Revenue", dax_kpis["Product Revenue"], k["product_revenue"], 0.1)
    check_close("Freight Revenue", dax_kpis["Freight Revenue"], k["freight_revenue"], 0.1)
    check_close("Total Orders", dax_kpis["Total Orders"], k["total_orders"], 0)
    check_close("Average Order Value", dax_kpis["Average Order Value"], k["average_order_value"], 0.02)
    check_close("Unique Customers", dax_kpis["Unique Customers"], k["unique_customers_valid"], 0)
    check_close("Repeat Customers", dax_kpis["Repeat Customers"], k["repeat_customers"], 0)
    check_close("Repeat Customer Rate (%)", dax_kpis["Repeat Customer Rate"] * 100.0, k["repeat_customer_rate_pct"], 0.01)
    check_close("New Customers", dax_kpis["New Customers"], k["new_customer_orders"], 0)
    check_close("Churned Customer Count (180d)", dax_kpis["Churned Customer Count"], k["churned_customer_count_180d"], 0)
    check_close("High Value At Risk Count", dax_kpis["High Value At Risk Count"], k["high_value_at_risk_90plus_count"], 0)
    check_close("Revenue at Risk", dax_kpis["Revenue at Risk"], k["revenue_at_risk_all_churned_180d"], 0.1)
    check_close("High Value Revenue at Risk", dax_kpis["High Value Revenue at Risk"], k["revenue_at_risk_high_value_90plus"], 0.1)
    check_close("Average Review Score", dax_kpis["Average Review Score"], k["avg_review_score"], 0.002)
    check_close("Average Delivery Days", dax_kpis["Average Delivery Days"], k["avg_delivery_days"], 0.02)
    check_close("On-Time Delivery Rate (%)", dax_kpis["On-Time Delivery Rate"] * 100.0, k["on_time_delivery_rate_pct"], 0.02)

    # Check 2018 YoY %
    row_2018 = [r for r in yoy_rows if r.get("Dim_Date[Year]") == 2018][0]
    check_close("2018 Revenue YoY (%)", row_2018["[Revenue YoY Pct]"] * 100.0, gt["revenue_yoy_2018_vs_2017_pct"], 0.02)

    # Check #1 Category (Health & Beauty)
    top_cat = cat_rows[0]
    gt_top_cat = gt["top_10_categories"][0]
    check_close(
        f"Top Category Revenue ({gt_top_cat['category_display_name']})",
        top_cat["[Total Revenue]"],
        gt_top_cat["total_revenue"],
        0.1,
    )
    check_close(
        f"Top Category Orders ({gt_top_cat['category_display_name']})",
        top_cat["[Total Orders]"],
        gt_top_cat["orders"],
        0,
    )

    all_passed = all(c["passed"] for c in checks)
    report = {
        "all_passed": all_passed,
        "passed_count": sum(1 for c in checks if c["passed"]),
        "total_count": len(checks),
        "checks": checks,
        "yoy_breakdown": yoy_rows,
        "top_5_categories": cat_rows,
        "cohort_sample": cohort_rows,
    }
    out_file = VALIDATION_DIR / "dax_validation_report.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"DAX Validation: {report['passed_count']}/{report['total_count']} checks passed.")
    for c in checks:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"  [{status}] {c['metric']}: DAX={c['dax']} | Python={c['python']} | diff={c['diff']}")
    if not all_passed:
        raise AssertionError("One or more DAX measures failed parity check!")


if __name__ == "__main__":
    main()
