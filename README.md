# GLP-1 Market Access Landscape Tracker

A pharmaceutical market access, HTA, and pricing intelligence pipeline comparing **5 GLP-1 / dual GIP-GLP-1 products** (**Ozempic**, **Wegovy**, **Mounjaro**, **Saxenda**, **Trulicity**) across **3 markets** (**United Kingdom**, **Germany**, **India**) using public sources (**NICE**, **G-BA / IQWiG**, **CDSCO / NPPA**).

- **Live Dashboard (GitHub Pages):** `https://ejin22.github.io/access-landscape-tracker/`
- **SQLite Database & Views:** `src/database.py`, `src/seed_data.py`
- **GenAI Evidence Extraction (Gemini + Pydantic):** `src/extract_evidence.py` — extracts verbatim HTA quotes, page numbers, and decision rationales into `quotes_and_evidence`.
- **Excel Study Tracker:** `tracker/study_tracker.xlsx`
- **Power BI Data Model & DAX:** `dashboards/access_landscape_model.xlsx`, `dashboards/powerbi_dax_measures.dax`, `dashboards/POWERBI_SETUP_GUIDE.md`

## Quick Start
```bash
python -m src.seed_data
python -m src.extract_evidence
python -m src.export_assets
pytest -v
```
