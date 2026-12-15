# Deployment Guide — Olist E-Commerce Intelligence Platform

## 1. Live Microsoft Fabric / Power BI Service Artifacts
- **Workspace:** `E-commerce sales and customer analytics` (`69e79523-7d00-4ab7-9e53-f43fd6ff2a8f`)
- **Capacity:** `Trial-20261125T100819Z-LvZhFy3uhk2HyOrDIM1eew` (`FTL64`, Central India)
- **Lakehouse:** `olist_lakehouse` (`6511abdc-696f-425c-ad48-db5008930b27`) — hosts 10 Delta tables prefixed `bi_*` (`bi_dim_date`, `bi_dim_geography`, `bi_dim_products`, `bi_dim_sellers`, `bi_dim_customers`, `bi_fact_orders`, `bi_fact_order_items`, `bi_fact_payments`, `bi_fact_reviews`, `bi_fact_cohort_retention`).
- **Semantic Model:** `Olist_Intelligence_Model` (`70b668c0-dcfa-47a4-87a6-377a9bc0d496`, Direct Lake mode, 10 tables, 37 DAX measures).
- **Power BI Report:** `Olist E-Commerce Intelligence Platform` (`9977cbe7-d05c-489c-a3e9-0e40c21d5ee4`, PBIR format, 8 main pages + 1 hidden Category Drillthrough page).
- **Hosted Power BI Service Report URL:**
  `https://app.powerbi.com/groups/69e79523-7d00-4ab7-9e53-f43fd6ff2a8f/reports/9977cbe7-d05c-489c-a3e9-0e40c21d5ee4`

---

## 2. Ubuntu Linux Deployment Workflow (Zero Windows / Power BI Desktop Required)
1. **Run ETL & Validation:**
   ```bash
   python3 scripts/data_pipeline.py
   python3 scripts/data_validation.py
   python3 scripts/generate_summary.py
   pytest -v tests/
   ```
2. **Upload & Load Lakehouse Delta Tables (`fab` CLI):**
   ```bash
   fab cp data/processed/<Table>.csv "E-commerce sales and customer analytics.Workspace/olist_lakehouse.Lakehouse/Files/olist_bi_v2/<Table>.csv" -f
   fab table load "E-commerce sales and customer analytics.Workspace/olist_lakehouse.Lakehouse/Tables/bi_<table_name>" \
     --file "E-commerce sales and customer analytics.Workspace/olist_lakehouse.Lakehouse/Files/olist_bi_v2/<Table>.csv" \
     --format "format=csv,header=true" --mode overwrite
   ```
3. **Build & Deploy TMDL Direct Lake Semantic Model:**
   ```bash
   python3 scripts/build_tmdl.py
   fab import "E-commerce sales and customer analytics.Workspace/Olist_Intelligence_Model.SemanticModel" \
     -i powerbi/model/Olist_Intelligence.SemanticModel -f
   ```
   Trigger Direct Lake framing (`POST groups/{ws}/datasets/{model}/refreshes`) and verify live DAX parity (`python3 scripts/validate_dax_live.py`).
4. **Build, Validate, Pack & Publish PBIR Report:**
   ```bash
   python3 scripts/build_report.py
   powerbi-report-author validate powerbi/reports/Olist_Intelligence.Report
   # Rebind definition.pbir to byConnection (semanticmodelid=<MODEL_ID>) in a staging folder, then:
   powerbi-report-author pack /tmp/Olist_Report_Publish --raw --mode create \
     --display-name "Olist E-Commerce Intelligence Platform" --out /tmp/create_report.json
   fab api -X post "workspaces/69e79523-7d00-4ab7-9e53-f43fd6ff2a8f/reports" \
     -i /tmp/create_report.json -H "x-ms-fabric-skill=powerbi-report-cli"
   ```

---

## 3. Access & Licensing Notes
- The hosted report URL requires an authenticated Microsoft Entra ID session with Viewer/Contributor access to the target workspace (`E-commerce sales and customer analytics`) or a qualifying Power BI Pro/PPU/Fabric capacity license for external sharing.
- **Anonymous public access (`Publish to web`) is intentionally NOT enabled** to respect enterprise data governance and avoid unapproved public exposure.
- Local `.pbip` (`powerbi/reports/Olist_Intelligence.pbip`) uses `byPath` so anyone cloning the repository on Windows can also open and explore the full model + report directly in Power BI Desktop.
