import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "access_tracker.db"


def create_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys enabled."""
    target_path = Path(db_path) if db_path else DEFAULT_DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(target_path))
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def create_tables(connection: sqlite3.Connection) -> None:
    """Create normalized tables and analytical views for the access landscape tracker."""
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS drugs (
            drug_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_name TEXT NOT NULL UNIQUE,
            brand_name TEXT NOT NULL,
            generic_name TEXT NOT NULL,
            manufacturer TEXT NOT NULL,
            mechanism_of_action TEXT NOT NULL,
            therapeutic_area TEXT NOT NULL,
            primary_indication TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS markets (
            market_id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_name TEXT NOT NULL UNIQUE,
            country_code TEXT NOT NULL,
            currency TEXT NOT NULL,
            hta_body TEXT NOT NULL,
            pricing_authority TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pricing (
            price_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            pack_description TEXT NOT NULL,
            list_price REAL,
            currency TEXT NOT NULL,
            monthly_cost_local REAL,
            monthly_cost_usd REAL,
            price_type TEXT NOT NULL,
            source_name TEXT NOT NULL,
            source_url TEXT,
            recorded_date TEXT NOT NULL,
            UNIQUE(drug_id, market_id, pack_description),
            FOREIGN KEY (drug_id) REFERENCES drugs (drug_id) ON DELETE CASCADE,
            FOREIGN KEY (market_id) REFERENCES markets (market_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_status (
            status_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            indication TEXT NOT NULL,
            approval_status TEXT NOT NULL,
            reimbursement_status TEXT NOT NULL,
            hta_outcome TEXT NOT NULL,
            hta_decision_date TEXT,
            access_notes TEXT,
            source_name TEXT NOT NULL,
            source_url TEXT,
            UNIQUE(drug_id, market_id, indication),
            FOREIGN KEY (drug_id) REFERENCES drugs (drug_id) ON DELETE CASCADE,
            FOREIGN KEY (market_id) REFERENCES markets (market_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sources (
            source_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            source_name TEXT NOT NULL,
            source_url TEXT NOT NULL,
            document_type TEXT NOT NULL,
            publication_date TEXT,
            local_file_path TEXT,
            UNIQUE(drug_id, market_id, source_name),
            FOREIGN KEY (drug_id) REFERENCES drugs (drug_id) ON DELETE CASCADE,
            FOREIGN KEY (market_id) REFERENCES markets (market_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quotes_and_evidence (
            quote_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            source_id INTEGER,
            source_name TEXT NOT NULL,
            source_url TEXT,
            page_number INTEGER,
            section_heading TEXT,
            excerpt_type TEXT NOT NULL,
            quote_text TEXT NOT NULL,
            decision_rationale TEXT NOT NULL,
            extracted_by_model TEXT NOT NULL,
            extracted_at TEXT NOT NULL,
            UNIQUE(drug_id, market_id, source_name, page_number, quote_text),
            FOREIGN KEY (drug_id) REFERENCES drugs (drug_id) ON DELETE CASCADE,
            FOREIGN KEY (market_id) REFERENCES markets (market_id) ON DELETE CASCADE,
            FOREIGN KEY (source_id) REFERENCES sources (source_id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_access_landscape AS
        SELECT
            d.drug_id,
            d.drug_name,
            d.brand_name,
            d.generic_name,
            d.manufacturer,
            d.mechanism_of_action,
            m.market_id,
            m.country_name,
            m.country_code,
            m.hta_body,
            a.indication,
            a.approval_status,
            a.reimbursement_status,
            a.hta_outcome,
            a.hta_decision_date,
            a.access_notes,
            p.pack_description,
            p.list_price,
            p.currency,
            p.monthly_cost_local,
            p.monthly_cost_usd,
            p.price_type,
            p.recorded_date,
            a.source_name AS hta_source_name,
            a.source_url AS hta_source_url
        FROM access_status a
        JOIN drugs d ON a.drug_id = d.drug_id
        JOIN markets m ON a.market_id = m.market_id
        LEFT JOIN pricing p ON p.drug_id = d.drug_id AND p.market_id = m.market_id
    """)

    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_quotes_evidence AS
        SELECT
            q.quote_id,
            d.drug_name,
            d.brand_name,
            d.generic_name,
            m.country_name,
            m.hta_body,
            q.source_name,
            q.source_url,
            q.page_number,
            q.section_heading,
            q.excerpt_type,
            q.quote_text,
            q.decision_rationale,
            q.extracted_by_model,
            q.extracted_at
        FROM quotes_and_evidence q
        JOIN drugs d ON q.drug_id = d.drug_id
        JOIN markets m ON q.market_id = m.market_id
    """)

    connection.commit()


def reset_database(db_path: str | Path | None = None) -> None:
    """Remove an existing database file so schema changes apply cleanly."""
    target_path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if os.path.exists(target_path):
        os.remove(target_path)


def initialize_database(db_path: str | Path | None = None, reset: bool = False) -> None:
    """Initialize the SQLite database schema and views."""
    if reset:
        reset_database(db_path)
    connection = create_connection(db_path)
    try:
        create_tables(connection)
    finally:
        connection.close()
    print("Database initialized successfully!")


if __name__ == "__main__":
    initialize_database(reset=True)
