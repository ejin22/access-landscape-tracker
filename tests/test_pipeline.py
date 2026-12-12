from pathlib import Path
import sqlite3
import openpyxl

from src.database import DEFAULT_DB_PATH, create_connection, initialize_database
from src.extract_evidence import parse_document_text

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_schema_and_seeded_counts():
    conn = create_connection(DEFAULT_DB_PATH)
    try:
        cur = conn.cursor()
        assert cur.execute("SELECT COUNT(*) FROM drugs").fetchone()[0] == 5
        assert cur.execute("SELECT COUNT(*) FROM markets").fetchone()[0] == 3
        assert cur.execute("SELECT COUNT(*) FROM pricing").fetchone()[0] == 15
        assert cur.execute("SELECT COUNT(*) FROM access_status").fetchone()[0] == 15
        assert cur.execute("SELECT COUNT(*) FROM vw_access_landscape").fetchone()[0] == 15
        quotes_count = cur.execute("SELECT COUNT(*) FROM quotes_and_evidence").fetchone()[0]
        assert quotes_count >= 12
    finally:
        conn.close()


def test_quotes_have_source_and_page():
    conn = create_connection(DEFAULT_DB_PATH)
    try:
        rows = conn.execute(
            "SELECT source_name, page_number, quote_text, decision_rationale FROM quotes_and_evidence"
        ).fetchall()
        assert len(rows) > 0
        for source_name, page_number, quote_text, rationale in rows:
            assert source_name
            assert isinstance(page_number, int) and page_number >= 1
            assert len(quote_text.strip()) > 10
            assert len(rationale.strip()) > 10
    finally:
        conn.close()


def test_parse_document_text():
    sample = ROOT_DIR / "data" / "raw" / "uk_nice_ta875_wegovy.txt"
    meta, body = parse_document_text(sample)
    assert meta["DRUG_NAME"] == "Wegovy (semaglutide)"
    assert meta["COUNTRY"] == "United Kingdom"
    assert "--- PAGE 1 ---" in body


def test_artifacts_exist():
    assert (ROOT_DIR / "tracker" / "study_tracker.xlsx").exists()
    assert (ROOT_DIR / "dashboards" / "access_landscape_model.xlsx").exists()
    assert (ROOT_DIR / "dashboards" / "access_landscape_dashboard.html").exists()
    assert (ROOT_DIR / "data" / "processed" / "access_landscape.csv").exists()

    wb = openpyxl.load_workbook(ROOT_DIR / "tracker" / "study_tracker.xlsx")
    assert set(wb.sheetnames) == {"Study_Tracker", "Access_Landscape", "Quotes_and_Evidence"}


def test_initialize_database_isolated(tmp_path):
    db_file = tmp_path / "isolated.db"
    initialize_database(db_path=db_file, reset=True)
    conn = sqlite3.connect(str(db_file))
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {"drugs", "markets", "pricing", "access_status", "sources", "quotes_and_evidence"}.issubset(tables)
    finally:
        conn.close()
