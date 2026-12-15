# Olist E-Commerce Intelligence Platform (Power BI + Microsoft Fabric)

An end-to-end, recruiter-ready Business Intelligence & Analytics Engineering project built on the **Olist Brazilian E-Commerce Public Dataset** (`99,441` orders across `96,096` unique customers, 2016–2018), engineered on Ubuntu Linux with Python, TMDL Direct Lake, PBIR JSON, and Microsoft Fabric.

- **Live Power BI Service Report URL:** [Olist E-Commerce Intelligence Platform](https://app.powerbi.com/groups/69e79523-7d00-4ab7-9e53-f43fd6ff2a8f/reports/9977cbe7-d05c-489c-a3e9-0e40c21d5ee4) *(requires authorized workspace access)*

---

## Key Business Answers & Verified Findings

All headline numbers below were independently computed in Python and cross-verified (`19/19` checks, `0.00` variance) against live DAX queries on the deployed Fabric Semantic Model:

1. **Revenue Trends & YoY Growth:** Recognized sales total **R$ 15,740,216.93** (**R$ 13,494,400.74** product + **R$ 2,245,816.19** freight, `14.3%` freight share) across **98,207** valid orders (`625` canceled and `609` unavailable orders excluded). Revenue grew **+21.19% YoY** in 2018 (`R$ 8.60M` through `2018-09-03` vs `R$ 7.09M` in full-year 2017).
2. **Customer Retention:** Using `customer_unique_id` (`94,990` valid-order buyers out of `96,096` total profiles), overall **Repeat Customer Rate is 3.04%** (`2,888` repeat buyers: `2,652` with 2 orders, `236` with 3+ orders). Acquisition dominates (`94,990` first-time orders vs `3,217` returning orders).
3. **Cohort Behavior Over Time:** Monthly cohorts show steep post-acquisition drop-off after Month 0 (`100%`), averaging **0.48% retention in Month 1** and **0.34% in Month 2** across complete observation periods (periods ending `>= 2018-09` are explicitly flagged as incomplete).
4. **Average Order Value (AOV):** Overall AOV is **R$ 160.28**, with wide category variance — e.g., **Watches & Gifts** leads top categories at **R$ 231.67** vs **Bed, Bath & Table** at **R$ 131.97**.
5. **Top Revenue & Quality Categories:** **Health & Beauty** (`#1`, `R$ 1,437,847.40`, `8,800` orders, `4.192` avg review), **Watches & Gifts** (`#2`, `R$ 1,298,292.47`), **Bed, Bath & Table** (`#3`, `R$ 1,240,386.13`, `9,399` orders), **Sports & Leisure** (`#4`, `R$ 1,148,911.35`), and **Computers & Accessories** (`#5`, `R$ 1,050,941.58`).
6. **High-Value Churn Risk Proxy:** Anchoring recency to the dataset's max valid purchase date (**`2018-09-03`**) with a **180-day threshold**, **57,669** buyers fall in the `Churned Proxy (180+d)` tier (**R$ 9,405,809.11** historical LTV). Focusing on **Top 20% LTV buyers (`>= R$ 209.13`) inactive 90+ days** surfaces **15,449** prioritized win-back targets representing **R$ 6,844,648.44** in historical revenue.
7. **Delivery SLA & Customer Experience:** Overall **Average Review Score is 4.116 / 5.0**, **Average Delivery Days is 12.56**, and **On-Time Delivery Rate is 93.23%**. Delivery delays strongly drive negative reviews (`1–2★`), making logistics reliability in outer regions and peak seasons the highest-leverage retention opportunity.

---

## Star Schema Architecture

- **Facts:** `Fact_Orders` (order grain, `99,441` rows), `Fact_Order_Items` (line-item grain, `112,650` rows), `Fact_Payments` (`103,886` rows, isolated grain), `Fact_Reviews` (`99,224` deduplicated rows, isolated grain), `Fact_Cohort_Retention` (`220` cohort-age cells).
- **Dimensions:** `Dim_Date` (marked Date Table, `1,096` days), `Dim_Customers` (`96,096` `customer_unique_id` profiles), `Dim_Products` (`32,951` products, 100% English-translated), `Dim_Sellers` (`3,095` sellers), `Dim_Geography` (`15,250` Brazilian locations + 27-state IBGE centroids).
- **Anti-Double-Counting Design:** Single-direction `1 -> *` relationships prevent payment/review cardinality from multiplying item revenue, while `TREATAS`-aware DAX measures allow product/category filters to cross-filter order counts, AOV, delivery SLA, and review scores cleanly.

---

## 8-Page Executive Report (+ Category Drillthrough)

1. **Executive Overview** — Headline KPIs, monthly revenue & YoY trajectory, Top 10 categories, regional product/freight split, and order recognition table.
2. **Sales Performance** — Current vs Prior Year monthly revenue, orders vs AOV combo, quarterly product vs freight split, payment method volume & installments.
3. **Customer Analytics** — New vs returning customers & revenue, purchase frequency buckets, and LTV segment revenue concentration.
4. **Customer Retention** — Monthly Cohort Retention Matrix (`Cohort Month x Age`), Month 1+ retention decay curve, and regional repeat rate comparison.
5. **Product & Category** — Top 12 categories, AOV vs Review Score bubble quadrant, and full dynamic Category Rank scorecard with drillthrough.
6. **Churn & Customer Risk** — 180-day churn proxy KPIs, risk tier breakdown, Top 10 states by high-value revenue at risk, and prioritized win-back customer table.
7. **Geographical Analysis** — State Logistics Efficiency scatter (`Avg Delivery Days` vs `Freight Share %` by State & Macro-Region), Top 12 States, and state logistics/freight opportunity scorecard.
8. **Customer Experience** — 1–5★ review distribution, delivery delay bucket vs review score impact, monthly on-time vs review trend, and negative-review category drivers.
9. **Category Detail (Hidden Drillthrough)** — Right-click any category for monthly trend, top states, and seller breakdown with a Back button.

---

## Repository Structure

```text
olist-powerbi-dashboard/
├── data/
│   ├── raw/                  # 8 original Olist Kaggle CSVs
│   ├── processed/            # 10 star-schema CSVs produced by ETL
│   └── validation/           # Schema validation, Python ground-truth & live DAX parity JSONs
├── scripts/
│   ├── data_pipeline.py      # Reproducible pandas/NumPy star-schema ETL
│   ├── data_validation.py    # 22 integrity & anti-double-counting checks
│   ├── generate_summary.py   # Independent Python KPI baseline
│   ├── build_tmdl.py         # Direct Lake TMDL model & DAX measure generator
│   ├── validate_dax_live.py  # Live Fabric executeQueries vs Python parity verifier
│   └── build_report.py       # 9-page PBIR JSON & executive theme generator
├── powerbi/
│   ├── model/                # Olist_Intelligence.SemanticModel (TMDL)
│   ├── reports/              # Olist_Intelligence.pbip + .Report (PBIR)
│   ├── measures/             # Documented DAX catalog (35 measures)
│   └── themes/               # Custom Executive Light theme JSON
├── tests/                    # Automated pytest suite
├── docs/                     # architecture.md, data_dictionary.md, methodology.md, deployment.md
├── screenshots/              # Verified Power BI Service report screenshots
├── PROJECT_STATE.md
└── requirements.txt
```

---

## Verification & Quickstart

```bash
pip install -r requirements.txt
python3 scripts/data_pipeline.py
python3 scripts/data_validation.py
python3 scripts/generate_summary.py
pytest -v tests/
```

See [docs/architecture.md](docs/architecture.md), [docs/data_dictionary.md](docs/data_dictionary.md), [docs/methodology.md](docs/methodology.md), [docs/deployment.md](docs/deployment.md), and [powerbi/measures/dax_measures.md](powerbi/measures/dax_measures.md) for complete technical details.
