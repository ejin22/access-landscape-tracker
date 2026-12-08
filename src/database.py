
import sqlite3

def create_connection():
    connection = sqlite3.connect("data/access_tracker.db")
    return connection


def create_tables(connection):
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS drugs (
            drug_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_name TEXT NOT NULL,
            generic_name TEXT NOT NULL,
            manufacturer TEXT
        )
    """)

    connection.commit()


def create_markets_table(connection):
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS markets (
            market_id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_name TEXT NOT NULL,
            currency TEXT NOT NULL
        )
    """)

    connection.commit()


def create_pricing_table(connection):
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pricing (
            price_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            price REAL NOT NULL,
            currency TEXT NOT NULL,
            source_url TEXT,
            recorded_date TEXT,
            FOREIGN KEY (drug_id) REFERENCES drugs (drug_id),
            FOREIGN KEY (market_id) REFERENCES markets (market_id)
        )
    """)

    connection.commit()


def create_access_status_table(connection):
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_status (
            status_id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            approval_status TEXT,
            reimbursement_status TEXT,
            access_notes TEXT,
            source_url TEXT,
            FOREIGN KEY (drug_id) REFERENCES drugs (drug_id),
            FOREIGN KEY (market_id) REFERENCES markets (market_id)
        )
    """)

    connection.commit()


def create_sources_table(connection):
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sources (
            source_id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_name TEXT NOT NULL,
            source_url TEXT NOT NULL,
            document_type TEXT,
            publication_date TEXT,
            evidence_excerpt TEXT
        )
    """)

    connection.commit()


def initialize_database():
    connection = create_connection()

    create_tables(connection)
    create_markets_table(connection)
    create_pricing_table(connection)
    create_access_status_table(connection)
    create_sources_table(connection)

    connection.close()
    print("Database initialized successfully!")




