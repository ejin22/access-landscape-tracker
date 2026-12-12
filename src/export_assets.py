"""Export SQLite data to CSVs, Excel study-tracker, Power BI model, and interactive HTML dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

from src.database import create_connection

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
TRACKER_PATH = ROOT_DIR / "tracker" / "study_tracker.xlsx"
POWERBI_MODEL_PATH = ROOT_DIR / "dashboards" / "access_landscape_model.xlsx"
HTML_DASHBOARD_PATH = ROOT_DIR / "dashboards" / "access_landscape_dashboard.html"

STUDY_TASKS = [
    ("T-01", "All Markets", "GLP-1 Portfolio (5 Products)", "Scope & Schema Design", "Design normalized SQLite schema (drugs, markets, pricing, access_status, sources, quotes_and_evidence)", "2026-06-01", "2026-06-03", "2026-06-03", "Completed", "High", "Market Access Lead", "Schema & views verified in access_tracker.db"),
    ("T-02", "United Kingdom", "Wegovy, Mounjaro, Saxenda, Ozempic, Trulicity", "HTA & Pricing Data Collection", "Collect NICE TA875, TA1026, TA664, NG28 outcomes & BNF/NHS list prices", "2026-06-03", "2026-06-06", "2026-06-06", "Completed", "High", "UK HTA Analyst", "All 5 products mapped with PAS/commercial arrangement notes"),
    ("T-03", "Germany", "Ozempic, Mounjaro, Trulicity, Wegovy, Saxenda", "HTA & Pricing Data Collection", "Collect G-BA §35a AMNOG resolutions, §34 lifestyle exclusions & Lauer-Taxe prices", "2026-06-04", "2026-06-07", "2026-06-07", "Completed", "High", "EU Market Access Analyst", "Includes Mounjaro confidential MFG pricing note"),
    ("T-04", "India", "Ozempic, Wegovy, Mounjaro, Saxenda, Trulicity", "Pricing & Regulatory Audit", "Verify CDSCO approvals, NPPA DPCO non-scheduled status & 2026 generic semaglutide MRPs", "2026-06-05", "2026-06-08", "2026-06-08", "Completed", "High", "India Pricing Analyst", "Captured March 2026 semaglutide patent expiry generics"),
    ("T-05", "All Markets", "GLP-1 Portfolio", "GenAI Evidence Extraction", "Run Gemini structured extraction on HTA/regulatory docs for quotes, pages & rationales", "2026-06-08", "2026-06-10", "2026-06-10", "Completed", "High", "GenAI / Data Engineer", "16 verbatim quotes + rationales stored in quotes_and_evidence"),
    ("T-06", "All Markets", "GLP-1 Portfolio", "BI & Reporting", "Build Power BI data model, DAX measures & interactive landscape dashboard", "2026-06-10", "2026-06-12", "2026-06-12", "Completed", "Medium", "BI Developer", "CSVs, Excel model, DAX measures & HTML dashboard ready"),
    ("T-07", "United Kingdom", "Mounjaro (tirzepatide)", "Post-HTA Monitoring", "Track NHS England 12-year phased primary care rollout cohort expansions (NICE TA1026)", "2026-06-15", "2026-09-30", "", "In Progress", "Medium", "UK HTA Analyst", "Next NHS commissioning milestone review Q3 2026"),
    ("T-08", "Germany", "Wegovy / Mounjaro (Obesity)", "Policy Monitoring", "Monitor potential SGB V §34 legislative amendments or DMP obesity reimbursement carve-outs", "2026-07-01", "2026-12-31", "", "In Progress", "Medium", "EU Market Access Analyst", "Quarterly G-BA & BMG policy scan"),
    ("T-09", "India", "Semaglutide & Tirzepatide", "Pricing & NPPA Monitoring", "Monitor NPPA Pharma Sahi Daam / NLEM revision cycles and generic price erosion", "2026-07-01", "2026-12-31", "", "Scheduled", "Low", "India Pricing Analyst", "Track post-patent expiry generic share & MRP shifts"),
]


def export_csvs(conn) -> dict[str, pd.DataFrame]:
    """Export all tables and views to data/processed/ as CSVs."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    targets = {
        "drugs": "SELECT * FROM drugs",
        "markets": "SELECT * FROM markets",
        "pricing": "SELECT * FROM pricing",
        "access_status": "SELECT * FROM access_status",
        "sources": "SELECT * FROM sources",
        "quotes_and_evidence": "SELECT * FROM quotes_and_evidence",
        "access_landscape": "SELECT * FROM vw_access_landscape",
        "quotes_evidence_view": "SELECT * FROM vw_quotes_evidence",
    }
    frames: dict[str, pd.DataFrame] = {}
    for name, query in targets.items():
        df = pd.read_sql_query(query, conn)
        df.to_csv(PROCESSED_DIR / f"{name}.csv", index=False, encoding="utf-8-sig")
        frames[name] = df
    return frames


def _style_header_row(ws, row_idx: int, num_cols: int, fill_hex: str = "1F4E78") -> None:
    fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(border_style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.fill = fill
        cell.font = font
        cell.alignment = align
        cell.border = border
    ws.row_dimensions[row_idx].height = 28


def _auto_fit_columns(ws, max_width: int = 48) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                continue
            max_len = max(max_len, min(len(val), max_width))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)


def build_study_tracker_excel(frames: dict[str, pd.DataFrame]) -> None:
    """Create formatted multi-sheet Excel study tracker at tracker/study_tracker.xlsx."""
    TRACKER_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()

    # Sheet 1: Study_Tracker
    ws = wb.active
    ws.title = "Study_Tracker"
    ws.views.sheetView[0].showGridLines = True

    ws["A1"] = "GLP-1 Market Access Landscape — Study & HTA Tracker"
    ws["A1"].font = Font(name="Calibri", size=15, bold=True, color="1F4E78")
    ws["A2"] = "Markets: UK (NICE) | Germany (G-BA/IQWiG) | India (CDSCO/NPPA)   •   Products: Ozempic, Wegovy, Mounjaro, Saxenda, Trulicity"
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")

    # KPI Summary Strip (Rows 4-5)
    kpi_labels = ["Total Tasks", "Completed", "In Progress", "Scheduled", "Completion %"]
    kpi_formulas = [
        "=COUNTA(A8:A16)",
        '=COUNTIF(I8:I16,"Completed")',
        '=COUNTIF(I8:I16,"In Progress")',
        '=COUNTIF(I8:I16,"Scheduled")',
        '=IF(A5=0,0,B5/A5)',
    ]
    for idx, (lbl, formula) in enumerate(zip(kpi_labels, kpi_formulas), start=1):
        c_lbl = ws.cell(row=4, column=idx, value=lbl)
        c_lbl.font = Font(name="Calibri", size=10, bold=True, color="1F4E78")
        c_lbl.fill = PatternFill(start_color="E9EFF7", end_color="E9EFF7", fill_type="solid")
        c_lbl.alignment = Alignment(horizontal="center")

        c_val = ws.cell(row=5, column=idx, value=formula)
        c_val.font = Font(name="Calibri", size=13, bold=True, color="0F243E")
        c_val.alignment = Alignment(horizontal="center")
        if lbl == "Completion %":
            c_val.number_format = "0.0%"

    headers = [
        "Task ID", "Market", "Product(s)", "Workstream", "Task Description",
        "Start Date", "Target Date", "Actual Date", "Status", "Priority", "Owner", "Deliverable / Notes",
    ]
    header_row = 7
    for col_idx, h in enumerate(headers, start=1):
        ws.cell(row=header_row, column=col_idx, value=h)
    _style_header_row(ws, header_row, len(headers))

    status_fills = {
        "Completed": PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid"),
        "In Progress": PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid"),
        "Scheduled": PatternFill(start_color="EDEDED", end_color="EDEDED", fill_type="solid"),
    }
    thin = Side(border_style="thin", color="D9D9D9")
    cell_border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for r_offset, task in enumerate(STUDY_TASKS, start=1):
        r_idx = header_row + r_offset
        for c_idx, val in enumerate(task, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = cell_border
            if c_idx == 9 and val in status_fills:
                cell.fill = status_fills[val]
                cell.font = Font(name="Calibri", size=10, bold=True)
                cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[r_idx].height = 30

    ws.freeze_panes = "A8"
    ws.auto_filter.ref = f"A7:L{header_row + len(STUDY_TASKS)}"
    _auto_fit_columns(ws, max_width=45)

    # Sheet 2: Access_Landscape
    ws2 = wb.create_sheet("Access_Landscape")
    df_access = frames["access_landscape"][
        [
            "drug_name", "manufacturer", "mechanism_of_action", "country_name",
            "hta_body", "indication", "approval_status", "reimbursement_status",
            "hta_outcome", "hta_decision_date", "list_price", "currency",
            "monthly_cost_usd", "price_type", "hta_source_name",
        ]
    ]
    ws2.append(list(df_access.columns))
    _style_header_row(ws2, 1, len(df_access.columns))
    for row in df_access.itertuples(index=False):
        ws2.append(list(row))
    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(df_access.columns))}{len(df_access) + 1}"
    _auto_fit_columns(ws2, max_width=42)

    # Sheet 3: Quotes_and_Evidence
    ws3 = wb.create_sheet("Quotes_and_Evidence")
    df_quotes = frames["quotes_evidence_view"][
        [
            "quote_id", "drug_name", "country_name", "hta_body", "source_name",
            "page_number", "section_heading", "excerpt_type", "quote_text",
            "decision_rationale", "extracted_by_model", "extracted_at",
        ]
    ]
    ws3.append(list(df_quotes.columns))
    _style_header_row(ws3, 1, len(df_quotes.columns))
    for row in df_quotes.itertuples(index=False):
        ws3.append(list(row))
    ws3.freeze_panes = "A2"
    ws3.auto_filter.ref = f"A1:{get_column_letter(len(df_quotes.columns))}{len(df_quotes) + 1}"
    _auto_fit_columns(ws3, max_width=55)

    wb.save(TRACKER_PATH)
    print(f"Saved Excel study-tracker to {TRACKER_PATH}")


def build_powerbi_excel_model(frames: dict[str, pd.DataFrame]) -> None:
    """Export clean star-schema tables to dashboards/access_landscape_model.xlsx for Power BI."""
    POWERBI_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(POWERBI_MODEL_PATH, engine="openpyxl") as writer:
        for sheet_name in ["drugs", "markets", "access_status", "pricing", "quotes_and_evidence", "sources"]:
            frames[sheet_name].to_excel(writer, sheet_name=sheet_name, index=False)
    print(f"Saved Power BI Excel data model to {POWERBI_MODEL_PATH}")


def build_html_dashboard(frames: dict[str, pd.DataFrame]) -> None:
    """Generate a self-contained interactive HTML dashboard mirroring the Power BI layout."""
    HTML_DASHBOARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    access_json = frames["access_landscape"].to_json(orient="records")
    quotes_json = frames["quotes_evidence_view"].to_json(orient="records")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>GLP-1 Market Access Landscape Dashboard (UK · Germany · India)</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  :root {{
    --bg: #0f172a;
    --panel: #1e293b;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --green: #22c55e;
    --amber: #f59e0b;
    --red: #ef4444;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--text); padding: 24px; }}
  .header {{ display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: 16px; margin-bottom: 20px; border-bottom: 1px solid var(--border); padding-bottom: 16px; }}
  h1 {{ margin: 0; font-size: 22px; font-weight: 700; }}
  .subtitle {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}
  .filters {{ display: flex; gap: 12px; flex-wrap: wrap; }}
  select, input {{ background: var(--panel); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; font-size: 13px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 20px; }}
  .kpi {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }}
  .kpi-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-value {{ font-size: 26px; font-weight: 700; margin-top: 6px; color: var(--accent); }}
  .grid-2 {{ display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; margin-bottom: 20px; }}
  @media (max-width: 1000px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  .card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }}
  .card h2 {{ margin: 0 0 12px 0; font-size: 15px; font-weight: 600; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ color: var(--muted); font-weight: 600; font-size: 11.5px; text-transform: uppercase; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }}
  .b-green {{ background: rgba(34,197,94,0.18); color: #4ade80; }}
  .b-amber {{ background: rgba(245,158,11,0.18); color: #fbbf24; }}
  .b-red {{ background: rgba(239,68,68,0.18); color: #f87171; }}
  .quote-card {{ background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; margin-bottom: 10px; }}
  .quote-meta {{ font-size: 11.5px; color: var(--accent); font-weight: 600; margin-bottom: 6px; }}
  .quote-text {{ font-style: italic; font-size: 13px; line-height: 1.45; margin-bottom: 6px; }}
  .quote-rationale {{ font-size: 12.5px; color: #cbd5e1; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1>GLP-1 Market Access Landscape Dashboard</h1>
      <div class="subtitle">Public HTA, Reimbursement &amp; Pricing Comparison across UK (NICE), Germany (G-BA/IQWiG) &amp; India (CDSCO/NPPA)</div>
    </div>
    <div class="filters">
      <select id="marketFilter"><option value="ALL">All Markets</option></select>
      <select id="drugFilter"><option value="ALL">All Products</option></select>
      <input id="searchFilter" type="text" placeholder="Search quotes or HTA rationale..." />
    </div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="kpi-label">Product-Market Pairs</div><div class="kpi-value" id="kpiPairs">0</div></div>
    <div class="kpi"><div class="kpi-label">Reimbursed / Restricted</div><div class="kpi-value" id="kpiReimb" style="color:var(--green)">0%</div></div>
    <div class="kpi"><div class="kpi-label">Avg Monthly List (USD)</div><div class="kpi-value" id="kpiAvgUsd">$0</div></div>
    <div class="kpi"><div class="kpi-label">LLM-Extracted Quotes</div><div class="kpi-value" id="kpiQuotes">0</div></div>
  </div>

  <div class="grid-2">
    <div class="card">
      <h2>Monthly List Price Comparison (USD Equivalent)</h2>
      <canvas id="priceChart" height="220"></canvas>
    </div>
    <div class="card" style="overflow-x:auto;">
      <h2>Reimbursement &amp; HTA Decision Matrix</h2>
      <table>
        <thead>
          <tr><th>Product</th><th>Market</th><th>Reimbursement Status</th><th>HTA Outcome</th><th>Monthly (Local / USD)</th></tr>
        </thead>
        <tbody id="matrixBody"></tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2>GenAI-Extracted HTA Quotes &amp; Decision Rationale (with Source &amp; Page)</h2>
    <div id="quotesContainer"></div>
  </div>

<script>
const ACCESS_DATA = {access_json};
const QUOTES_DATA = {quotes_json};

const marketSel = document.getElementById('marketFilter');
const drugSel = document.getElementById('drugFilter');
const searchInp = document.getElementById('searchFilter');

[...new Set(ACCESS_DATA.map(d => d.country_name))].forEach(m => {{
  const o = document.createElement('option'); o.value = m; o.textContent = m; marketSel.appendChild(o);
}});
[...new Set(ACCESS_DATA.map(d => d.drug_name))].forEach(d => {{
  const o = document.createElement('option'); o.value = d; o.textContent = d; drugSel.appendChild(o);
}});

let chartInstance = null;

function badgeClass(status) {{
  const s = (status || '').toLowerCase();
  if (s.includes('not reimbursed') || s.includes('out-of-pocket')) return 'b-red';
  if (s.includes('restricted') || s.includes('phased')) return 'b-amber';
  return 'b-green';
}}

function render() {{
  const m = marketSel.value;
  const d = drugSel.value;
  const q = searchInp.value.trim().toLowerCase();

  const filteredAccess = ACCESS_DATA.filter(r =>
    (m === 'ALL' || r.country_name === m) &&
    (d === 'ALL' || r.drug_name === d)
  );
  const filteredQuotes = QUOTES_DATA.filter(r =>
    (m === 'ALL' || r.country_name === m) &&
    (d === 'ALL' || r.drug_name === d) &&
    (!q || r.quote_text.toLowerCase().includes(q) || r.decision_rationale.toLowerCase().includes(q) || r.source_name.toLowerCase().includes(q))
  );

  document.getElementById('kpiPairs').textContent = filteredAccess.length;
  const reimbCount = filteredAccess.filter(r => !r.reimbursement_status.toLowerCase().includes('not reimbursed') && !r.reimbursement_status.toLowerCase().includes('out-of-pocket')).length;
  document.getElementById('kpiReimb').textContent = filteredAccess.length ? Math.round((reimbCount / filteredAccess.length) * 100) + '%' : '0%';
  const avgUsd = filteredAccess.length ? filteredAccess.reduce((acc, r) => acc + (r.monthly_cost_usd || 0), 0) / filteredAccess.length : 0;
  document.getElementById('kpiAvgUsd').textContent = '$' + Math.round(avgUsd);
  document.getElementById('kpiQuotes').textContent = filteredQuotes.length;

  const tbody = document.getElementById('matrixBody');
  tbody.innerHTML = filteredAccess.map(r => `
    <tr>
      <td><strong>${{r.drug_name}}</strong><br><span style="color:#94a3b8;font-size:11px">${{r.indication}}</span></td>
      <td>${{r.country_name}}</td>
      <td><span class="badge ${{badgeClass(r.reimbursement_status)}}">${{r.reimbursement_status}}</span></td>
      <td>${{r.hta_outcome}}<br><span style="color:#94a3b8;font-size:11px">${{r.hta_decision_date || ''}}</span></td>
      <td>${{r.currency}} ${{Number(r.monthly_cost_local || 0).toLocaleString()}}<br><span style="color:#38bdf8;font-size:11px">$${{r.monthly_cost_usd}} USD</span></td>
    </tr>
  `).join('');

  const drugs = [...new Set(filteredAccess.map(r => r.brand_name))];
  const markets = ['United Kingdom', 'Germany', 'India'].filter(mk => m === 'ALL' || mk === m);
  const colors = {{ 'United Kingdom': '#38bdf8', 'Germany': '#a78bfa', 'India': '#34d399' }};
  const datasets = markets.map(mk => ({{
    label: mk,
    backgroundColor: colors[mk],
    data: drugs.map(br => {{
      const match = filteredAccess.find(r => r.brand_name === br && r.country_name === mk);
      return match ? match.monthly_cost_usd : 0;
    }})
  }}));

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(document.getElementById('priceChart'), {{
    type: 'bar',
    data: {{ labels: drugs, datasets }},
    options: {{
      responsive: true,
      plugins: {{ legend: {{ labels: {{ color: '#e2e8f0' }} }} }},
      scales: {{
        x: {{ ticks: {{ color: '#cbd5e1' }}, grid: {{ color: '#334155' }} }},
        y: {{ ticks: {{ color: '#cbd5e1', callback: v => '$' + v }}, grid: {{ color: '#334155' }} }}
      }}
    }}
  }});

  document.getElementById('quotesContainer').innerHTML = filteredQuotes.map(qt => `
    <div class="quote-card">
      <div class="quote-meta">${{qt.drug_name}} · ${{qt.country_name}} · ${{qt.source_name}} (Page ${{qt.page_number}}) · [${{qt.excerpt_type}}]</div>
      <div class="quote-text">"${{qt.quote_text}}"</div>
      <div class="quote-rationale"><strong>Rationale:</strong> ${{qt.decision_rationale}}</div>
    </div>
  `).join('') || '<p style="color:#94a3b8">No matching quotes found.</p>';
}}

marketSel.addEventListener('change', render);
drugSel.addEventListener('change', render);
searchInp.addEventListener('input', render);
render();
</script>
</body>
</html>
"""
    HTML_DASHBOARD_PATH.write_text(html, encoding="utf-8")
    print(f"Saved interactive HTML dashboard to {HTML_DASHBOARD_PATH}")


def export_all() -> None:
    conn = create_connection()
    try:
        frames = export_csvs(conn)
    finally:
        conn.close()
    build_study_tracker_excel(frames)
    build_powerbi_excel_model(frames)
    build_html_dashboard(frames)


if __name__ == "__main__":
    export_all()
