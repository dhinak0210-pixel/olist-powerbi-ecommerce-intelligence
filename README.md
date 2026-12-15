# Olist E-Commerce Intelligence Platform (Power BI + Microsoft Fabric)

An end-to-end, recruiter-ready Business Intelligence & Analytics Engineering project built on the **Olist Brazilian E-Commerce Public Dataset** (`99,441` orders across `96,096` unique customers, 2016–2018), engineered with Python (`pandas`, `NumPy`, `pytest`), Direct Lake TMDL Semantic Modeling, PBIR JSON, and Microsoft Fabric.

- **Live Power BI Service Report URL:** [Olist E-Commerce Intelligence Platform](https://app.powerbi.com/groups/69e79523-7d00-4ab7-9e53-f43fd6ff2a8f/reports/9977cbe7-d05c-489c-a3e9-0e40c21d5ee4)
  > *Access Note: Hosted in an authenticated Microsoft Fabric workspace (`E-commerce sales and customer analytics`) requiring institutional Microsoft Entra ID / Power BI Pro/PPU/capacity viewer access. Anonymous `Publish to web` is intentionally disabled per enterprise data governance; complete visual proof across all 8 pages + Category Drillthrough is provided below.*

---

## Dashboard Walkthrough (Live Power BI Service Captures)

![Olist E-Commerce Intelligence Platform Walkthrough](screenshots/olist_dashboard_walkthrough.gif)

---

## Key Business Answers & Verified Findings

All headline metrics below were independently calculated in Python ([`generate_summary.py`](scripts/generate_summary.py)) and cross-verified (`19/19` checks, `0.00` variance) against live DAX queries on the deployed Fabric Semantic Model ([`validate_dax_live.py`](scripts/validate_dax_live.py)):

1. **Revenue Trends & YoY Growth:** Recognized sales total **R$ 15,740,216.93** (**R$ 13,494,400.74** product + **R$ 2,245,816.19** freight, `14.3%` freight share) across **98,207** valid orders (`625` canceled and `609` unavailable orders excluded). **2018** (`Jan 1 – Sep 3, 2018`, partial year) reached **R$ 8,595,837.73** — **+21.19%** over full-year 2017 (`R$ 7,092,725.37`) and **+134.93%** over the same `Jan 1 – Sep 3, 2017` window (`R$ 3,658,828.89`).
2. **Customer Retention:** Using `customer_unique_id` (`94,990` valid-order buyers out of `96,096` total profiles), overall **Repeat Customer Rate is 3.04%** (`2,888` repeat buyers: `2,652` with 2 orders, `236` with 3+ orders). Acquisition drives `94,990` first-time orders vs `3,217` returning orders (`R$ 469,025.15` returning revenue).
3. **Cohort Behavior Over Time:** Monthly cohorts show steep post-acquisition drop-off after Month 0 (`100%`), averaging **0.48% Month-1 retention** and **0.34% Month-2 retention** across complete observation periods (incomplete `>= 2018-09` periods are explicitly filtered/flagged).
4. **Average Order Value (AOV):** Overall AOV is **R$ 160.28**, with wide category variance — e.g., **Watches & Gifts** leads top categories at **R$ 231.67** vs **Bed, Bath & Table** at **R$ 131.97**.
5. **Top Revenue & Quality Categories:** **Health & Beauty** (`#1`, `R$ 1,437,847.40`, `8,800` orders, `4.192` avg review), **Watches & Gifts** (`#2`, `R$ 1,298,292.47`), **Bed, Bath & Table** (`#3`, `R$ 1,240,386.13`, `9,399` orders), **Sports & Leisure** (`#4`, `R$ 1,148,911.35`), and **Computers & Accessories** (`#5`, `R$ 1,050,941.58`).
6. **High-Value Churn Risk Proxy:** Anchoring recency to the dataset's max valid purchase date (**`2018-09-03`**) with a **180-day threshold**, **57,669** buyers fall in the `Churned Proxy (180+d)` tier (**R$ 9,405,809.11** historical LTV). Focusing on **Top 20% LTV buyers (`>= R$ 209.13`) inactive 90+ days** surfaces **15,449** prioritized win-back targets representing **R$ 6,844,648.44** in historical revenue.
7. **Delivery SLA & Customer Experience:** Overall **Average Review Score is 4.116 / 5.0**, **Average Delivery Days is 12.56**, and **On-Time Delivery Rate is 93.23%**. Late deliveries sharply degrade CSAT (`4.290` avg stars on-time vs `1.700` stars when `8+` days late), making fulfillment reliability in outer regions the highest-leverage retention lever.

---

## Star Schema Data Model & Engineering Guarantees

- **Fact Tables:** `Fact_Orders` (order grain, `99,441` rows), `Fact_Order_Items` (line-item grain, `112,650` rows), `Fact_Payments` (`103,886` rows, isolated grain), `Fact_Reviews` (`99,224` deduplicated rows, isolated grain), `Fact_Cohort_Retention` (`220` cohort-age cells).
- **Dimension Tables:** `Dim_Date` (marked Date Table, `1,096` days), `Dim_Customers` (`96,096` `customer_unique_id` profiles), `Dim_Products` (`32,951` products, 100% English-translated), `Dim_Sellers` (`3,095` sellers), `Dim_Geography` (`15,250` Brazilian locations + 27-state IBGE centroids).
- **Anti-Double-Counting Design:** Single-direction `1 -> *` relationships prevent split payments (`2,961` orders) or multi-reviews (`547` orders) from multiplying item revenue, while `TREATAS`-aware DAX measures enable `Dim_Products` and `Dim_Sellers` filters to cross-filter order counts, AOV, delivery SLA, and review scores cleanly.

---

## 8-Page Report Gallery (+ Category Drillthrough)

| Page | Preview | Key Capabilities |
|---|---|---|
| **1. Executive Overview** | ![Executive Overview](screenshots/page_1_executive_overview.png) | Headline KPIs, monthly revenue & YoY trajectory, Top 10 categories, macro-region product/freight split, order recognition breakdown |
| **2. Sales Performance** | ![Sales Performance](screenshots/page_2_sales_performance.png) | Current vs Prior Year monthly revenue, orders vs AOV combo, quarterly product vs freight split, payment method volume & installments |
| **3. Customer Analytics** | ![Customer Analytics](screenshots/page_3_customer_analytics.png) | New vs returning customers & revenue, exact purchase frequency (`92,102` / `2,652` / `236`), LTV segment concentration |
| **4. Customer Retention** | ![Customer Retention](screenshots/page_4_customer_retention.png) | Monthly Cohort Retention Matrix (`2016-09`–`2018-08`), Month-1 retention (`0.48%`), post-M0 retention decay curve, regional repeat rate |
| **5. Product & Category** | ![Product & Category](screenshots/page_5_product_category.png) | Top 12 categories, AOV vs Review Score bubble quadrant, dynamic Category Rank (`1..N`) scorecard with right-click drillthrough |
| **6. Churn & Customer Risk** | ![Churn & Customer Risk](screenshots/page_6_churn_customer_risk.png) | 180-day churn proxy KPIs (`2018-09-03` anchor), risk tier breakdown, Top 10 states at risk, prioritized win-back customer table |
| **7. Geographical Analysis** | ![Geographical Analysis](screenshots/page_7_geographical_analysis.png) | State Logistics Efficiency scatter (`Delivery Days` vs `Freight %`, Azure Maps fallback), Top 12 states, state expansion scorecard |
| **8. Customer Experience** | ![Customer Experience](screenshots/page_8_customer_experience.png) | 1–5★ reviewed order distribution, delivery delay bucket impact (`4.29` vs `1.70` stars), monthly on-time vs review trend, category CX scorecard |
| **9. Category Drillthrough** | ![Category Drillthrough](screenshots/page_9_category_drillthrough.png) | Hidden drillthrough page with `Back` button showing monthly trend, top states, and top sellers for any selected category |

---

## Repository Structure

```text
olist-powerbi-dashboard/
├── data/
│   ├── raw/                  # 8 original Olist Kaggle CSVs (gitignored; download from Kaggle)
│   ├── processed/            # 10 star-schema CSVs produced by ETL (gitignored)
│   └── validation/           # Schema validation, Python ground-truth & live DAX parity JSONs
├── scripts/
│   ├── data_pipeline.py      # Reproducible pandas/NumPy star-schema ETL
│   ├── data_validation.py    # 22 PK/FK, revenue reconciliation & business-rule checks
│   ├── generate_summary.py   # Independent Python KPI baseline
│   ├── build_tmdl.py         # Direct Lake TMDL semantic model & 37-measure generator
│   ├── validate_dax_live.py  # Live Fabric executeQueries vs Python parity verifier (19/19)
│   └── build_report.py       # 9-page PBIR JSON & executive theme generator
├── powerbi/
│   ├── model/                # Olist_Intelligence.SemanticModel (TMDL)
│   ├── reports/              # Olist_Intelligence.pbip + .Report (PBIR)
│   ├── measures/             # Documented DAX catalog (37 measures)
│   └── themes/               # Custom Executive Light theme JSON
├── tests/                    # Automated pytest suite (4/4 passing)
├── docs/                     # architecture.md, data_dictionary.md, methodology.md, deployment.md
├── screenshots/              # 9 live Power BI Service captures + animated walkthrough GIF
├── PROJECT_STATE.md
└── requirements.txt
```

---

## Verification & Quickstart

```bash
pip install -r requirements.txt
# Place the 8 Kaggle Olist CSVs in data/raw/
python3 scripts/data_pipeline.py
python3 scripts/data_validation.py
python3 scripts/generate_summary.py
pytest -v tests/
```

See [docs/architecture.md](docs/architecture.md), [docs/data_dictionary.md](docs/data_dictionary.md), [docs/methodology.md](docs/methodology.md), [docs/deployment.md](docs/deployment.md), and [powerbi/measures/dax_measures.md](powerbi/measures/dax_measures.md) for complete technical documentation.
