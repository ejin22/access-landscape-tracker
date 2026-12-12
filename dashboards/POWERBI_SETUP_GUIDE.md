# Power BI Dashboard Setup Guide

## 1. Connect Data
1. Open **Power BI Desktop**.
2. Click **Get Data → Excel workbook** and select `dashboards/access_landscape_model.xlsx` (or import the CSVs from `data/processed/`).
3. Load all 6 tables: `drugs`, `markets`, `access_status`, `pricing`, `quotes_and_evidence`, `sources`.

## 2. Star-Schema Relationships (Model View)
Verify or create these 1-to-many (`1:*`) relationships:
- `drugs[drug_id]` → `access_status[drug_id]`
- `drugs[drug_id]` → `pricing[drug_id]`
- `drugs[drug_id]` → `quotes_and_evidence[drug_id]`
- `markets[market_id]` → `access_status[market_id]`
- `markets[market_id]` → `pricing[market_id]`
- `markets[market_id]` → `quotes_and_evidence[market_id]`

## 3. Add DAX Measures
Copy the measures from `dashboards/powerbi_dax_measures.dax` into a dedicated `_Measures` table.

## 4. Recommended 3-Page Report Layout
- **Page 1: Access Landscape Overview**
  - Slicers: `markets[country_name]`, `drugs[brand_name]`, `access_status[indication]`
  - KPI Cards: `Total Product-Market Pairs`, `Reimbursement Rate %`, `Avg Monthly List Price (USD)`, `Total Extracted HTA Quotes`
  - Matrix Visual: Rows = `drugs[drug_name]`, Columns = `markets[country_name]`, Values = `access_status[reimbursement_status]` & `access_status[hta_outcome]` (apply conditional formatting using `Reimbursement Status Color`).
- **Page 2: Pricing & Affordability Comparison**
  - Clustered Bar Chart: Axis = `drugs[brand_name]`, Legend = `markets[country_name]`, Value = `Avg Monthly List Price (USD)`
  - Table: `drugs[drug_name]`, `markets[country_name]`, `pricing[pack_description]`, `pricing[list_price]`, `pricing[currency]`, `pricing[monthly_cost_usd]`, `pricing[price_type]`.
- **Page 3: HTA Quotes & Evidence Explorer**
  - Slicer: `quotes_and_evidence[excerpt_type]`
  - Table Visual: `drugs[drug_name]`, `markets[country_name]`, `quotes_and_evidence[source_name]`, `quotes_and_evidence[page_number]`, `quotes_and_evidence[quote_text]`, `quotes_and_evidence[decision_rationale]`.
