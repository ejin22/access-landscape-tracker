"""Seed real-world public HTA, reimbursement, and pricing data into SQLite."""

from pathlib import Path
from src.database import create_connection, initialize_database

FX_TO_USD = {
    "GBP": 1.27,
    "EUR": 1.08,
    "INR": 0.0118,
}

DRUGS = [
    (
        "Ozempic (semaglutide)",
        "Ozempic",
        "semaglutide",
        "Novo Nordisk",
        "GLP-1 receptor agonist",
        "Cardiometabolic (Diabetes & Obesity)",
        "Type 2 Diabetes Mellitus",
    ),
    (
        "Wegovy (semaglutide)",
        "Wegovy",
        "semaglutide",
        "Novo Nordisk",
        "GLP-1 receptor agonist",
        "Cardiometabolic (Diabetes & Obesity)",
        "Obesity / Weight Management",
    ),
    (
        "Mounjaro (tirzepatide)",
        "Mounjaro",
        "tirzepatide",
        "Eli Lilly",
        "Dual GIP/GLP-1 receptor agonist",
        "Cardiometabolic (Diabetes & Obesity)",
        "Type 2 Diabetes & Obesity",
    ),
    (
        "Saxenda (liraglutide)",
        "Saxenda",
        "liraglutide",
        "Novo Nordisk",
        "GLP-1 receptor agonist",
        "Cardiometabolic (Diabetes & Obesity)",
        "Obesity / Weight Management",
    ),
    (
        "Trulicity (dulaglutide)",
        "Trulicity",
        "dulaglutide",
        "Eli Lilly",
        "GLP-1 receptor agonist",
        "Cardiometabolic (Diabetes & Obesity)",
        "Type 2 Diabetes Mellitus",
    ),
]

MARKETS = [
    ("United Kingdom", "UK", "GBP", "NICE", "DHSC / NHS England"),
    ("Germany", "DE", "EUR", "G-BA / IQWiG", "GKV-Spitzenverband (AMNOG)"),
    ("India", "IN", "INR", "CDSCO", "NPPA (DPCO)"),
]

# (drug_name, country_name, pack_description, list_price, currency, monthly_cost_local, price_type, source_name, source_url, recorded_date)
PRICING_RECORDS = [
    # United Kingdom (NHS / BNF list prices excl. VAT, before confidential PAS discounts)
    (
        "Ozempic (semaglutide)",
        "United Kingdom",
        "1 pre-filled pen (4 doses: 0.25mg / 0.5mg / 1.0mg)",
        73.25,
        "GBP",
        73.25,
        "NHS List Price (BNF / NICE)",
        "NICE / BNF Drug Tariff",
        "https://www.nice.org.uk/",
        "2026-06-01",
    ),
    (
        "Wegovy (semaglutide)",
        "United Kingdom",
        "1 pre-filled pen (4 doses, 2.4mg maintenance)",
        175.80,
        "GBP",
        175.80,
        "NHS List Price (NICE TA875)",
        "NICE TA875",
        "https://www.nice.org.uk/guidance/ta875",
        "2026-06-01",
    ),
    (
        "Mounjaro (tirzepatide)",
        "United Kingdom",
        "1 KwikPen (4 weekly doses, 5.0mg)",
        180.00,
        "GBP",
        180.00,
        "NHS List Price (NICE TA1026)",
        "NICE TA1026",
        "https://www.nice.org.uk/guidance/ta1026",
        "2026-06-01",
    ),
    (
        "Saxenda (liraglutide)",
        "United Kingdom",
        "5 x 3ml pre-filled pens (6mg/ml)",
        196.20,
        "GBP",
        196.20,
        "NHS List Price (NICE TA664)",
        "NICE TA664",
        "https://www.nice.org.uk/guidance/ta664",
        "2026-06-01",
    ),
    (
        "Trulicity (dulaglutide)",
        "United Kingdom",
        "4 pre-filled pens (0.75mg / 1.5mg / 3mg / 4.5mg)",
        73.25,
        "GBP",
        73.25,
        "NHS List Price (BNF / NHSBSA)",
        "NHSBSA Drug Tariff / BNF",
        "https://www.nhsbsa.nhs.uk/",
        "2026-06-01",
    ),
    # Germany (Lauer-Taxe / AMNOG list prices prior to statutory/confidential rebates)
    (
        "Ozempic (semaglutide)",
        "Germany",
        "1 pre-filled pen (4 weekly doses, 1.0mg)",
        105.00,
        "EUR",
        105.00,
        "Lauer-Taxe Pharmacy List Price (est. monthly)",
        "G-BA / Lauer-Taxe",
        "https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/",
        "2026-06-01",
    ),
    (
        "Wegovy (semaglutide)",
        "Germany",
        "1 FlexTouch pen (4 weekly doses, 2.4mg)",
        301.90,
        "EUR",
        301.90,
        "Private Retail / Lauer-Taxe List Price",
        "Lauer-Taxe / German Pharmacy",
        "https://www.g-ba.de/",
        "2026-06-01",
    ),
    (
        "Mounjaro (tirzepatide)",
        "Germany",
        "1 KwikPen (4 weekly doses, 5.0mg; confidential MFG net)",
        260.00,
        "EUR",
        260.00,
        "Initial List Price (Confidential MFG Rebate)",
        "G-BA / Navlin Daily",
        "https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/",
        "2026-06-01",
    ),
    (
        "Saxenda (liraglutide)",
        "Germany",
        "5 x 3ml pre-filled pens (6mg/ml)",
        245.00,
        "EUR",
        245.00,
        "Private Retail / Lauer-Taxe List Price",
        "Lauer-Taxe / German Pharmacy",
        "https://www.g-ba.de/",
        "2026-06-01",
    ),
    (
        "Trulicity (dulaglutide)",
        "Germany",
        "4 pre-filled pens (1.5mg, 4-week supply)",
        108.00,
        "EUR",
        108.00,
        "Lauer-Taxe Pharmacy List Price (pre-rebate)",
        "G-BA / Lauer-Taxe",
        "https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/",
        "2026-06-01",
    ),
    # India (Originator MRP; non-scheduled under NPPA DPCO)
    (
        "Ozempic (semaglutide)",
        "India",
        "1 pre-filled pen (4 doses, 1.0mg maintenance; generics from INR 1,290/mo)",
        9100.0,
        "INR",
        9100.0,
        "Originator MRP (Non-Scheduled NPPA)",
        "Retail Pharmacy MRP / NPPA Non-Scheduled",
        "https://nppaipdms.gov.in/",
        "2026-06-01",
    ),
    (
        "Wegovy (semaglutide)",
        "India",
        "1 pre-filled pen (4 doses, 2.4mg maintenance)",
        16400.0,
        "INR",
        16400.0,
        "Originator MRP (Non-Scheduled NPPA)",
        "Retail Pharmacy MRP / Novo Nordisk India",
        "https://nppaipdms.gov.in/",
        "2026-06-01",
    ),
    (
        "Mounjaro (tirzepatide)",
        "India",
        "4 weekly doses (5.0mg vial/pen)",
        16406.0,
        "INR",
        16406.0,
        "Originator MRP (Non-Scheduled NPPA)",
        "Eli Lilly India / Retail MRP",
        "https://nppaipdms.gov.in/",
        "2026-06-01",
    ),
    (
        "Saxenda (liraglutide)",
        "India",
        "Limited import / Victoza 3ml pen benchmark (generic liraglutide ~INR 1,900)",
        4750.0,
        "INR",
        9500.0,
        "Benchmark MRP / Limited Official Availability",
        "Indian Retail Pharmacy Benchmark",
        "https://nppaipdms.gov.in/",
        "2026-06-01",
    ),
    (
        "Trulicity (dulaglutide)",
        "India",
        "2 pre-filled pens (1.5mg; 4-week supply = 2 packs)",
        5450.0,
        "INR",
        10900.0,
        "Originator MRP (Non-Scheduled NPPA)",
        "Apollo Pharmacy / 1mg / NPPA",
        "https://nppaipdms.gov.in/",
        "2026-06-01",
    ),
]

# (drug_name, country_name, indication, approval_status, reimbursement_status, hta_outcome, hta_decision_date, access_notes, source_name, source_url)
ACCESS_RECORDS = [
    # UK
    (
        "Ozempic (semaglutide)",
        "United Kingdom",
        "Type 2 Diabetes Mellitus",
        "Approved (MHRA)",
        "Reimbursed (NHS Primary & Secondary Care)",
        "Recommended (NICE NG28)",
        "2022-03-31",
        "Reimbursed as add-on therapy for T2D under NICE NG28; restricted strictly to T2D (not weight loss).",
        "NICE NG28 / BNF",
        "https://www.nice.org.uk/guidance/ng28",
    ),
    (
        "Wegovy (semaglutide)",
        "United Kingdom",
        "Obesity / Weight Management",
        "Approved (MHRA)",
        "Restricted Reimbursement (Specialist Tier 3+)",
        "Recommended with Restrictions (NICE TA875)",
        "2023-03-08",
        "Recommended for max 2 years within specialist weight management services for BMI >=35 (or 30-34.9 with comorbidities); confidential PAS discount.",
        "NICE TA875",
        "https://www.nice.org.uk/guidance/ta875",
    ),
    (
        "Mounjaro (tirzepatide)",
        "United Kingdom",
        "Obesity / Weight Management",
        "Approved (MHRA)",
        "Phased Reimbursement (NHS Primary & Specialist Care)",
        "Recommended (NICE TA1026)",
        "2024-12-23",
        "Recommended for BMI >=35 with >=1 weight-related comorbidity; 12-year phased NHS rollout prioritized by clinical need; confidential commercial discount.",
        "NICE TA1026",
        "https://www.nice.org.uk/guidance/ta1026",
    ),
    (
        "Saxenda (liraglutide)",
        "United Kingdom",
        "Obesity / Weight Management",
        "Approved (MHRA)",
        "Restricted Reimbursement (Specialist Tier 3)",
        "Recommended with Restrictions (NICE TA664)",
        "2020-12-09",
        "Restricted to Tier 3 specialist weight management services for BMI >=35 with non-diabetic hyperglycaemia and high CVD risk; confidential PAS discount.",
        "NICE TA664",
        "https://www.nice.org.uk/guidance/ta664",
    ),
    (
        "Trulicity (dulaglutide)",
        "United Kingdom",
        "Type 2 Diabetes Mellitus",
        "Approved (MHRA)",
        "Reimbursed (NHS Primary & Secondary Care)",
        "Recommended (NICE NG28)",
        "2022-03-31",
        "Standard NHS formulary option for T2D as monotherapy or add-on therapy when metformin is insufficient.",
        "NICE NG28 / NHSBSA",
        "https://www.nice.org.uk/guidance/ng28",
    ),
    # Germany
    (
        "Ozempic (semaglutide)",
        "Germany",
        "Type 2 Diabetes Mellitus",
        "Approved (EMA)",
        "Reimbursed (GKV Statutory Health Insurance)",
        "Minor Added Benefit (CV subgroup) / Not Proven (others)",
        "2019-05-02",
        "G-BA granted hint of minor added benefit in T2D patients with manifest CVD; reimbursed across GKV following AMNOG price negotiation.",
        "G-BA AMNOG Resolution (2019-05-02)",
        "https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/",
    ),
    (
        "Wegovy (semaglutide)",
        "Germany",
        "Obesity / Weight Management",
        "Approved (EMA)",
        "Not Reimbursed (Excluded under SGB V §34)",
        "Statutory Lifestyle Exclusion (§34 Abs. 1 SGB V)",
        "2023-07-01",
        "Excluded from GKV statutory reimbursement as a weight-loss/lifestyle agent under §34 SGB V; patients pay out-of-pocket via private prescription.",
        "G-BA / SGB V §34",
        "https://www.g-ba.de/",
    ),
    (
        "Mounjaro (tirzepatide)",
        "Germany",
        "Type 2 Diabetes Mellitus",
        "Approved (EMA)",
        "Reimbursed (GKV for T2D; Excluded for Obesity)",
        "Minor Added Benefit (Insulin-experienced T2D) / Not Proven",
        "2024-05-02",
        "G-BA found minor added benefit in insulin-experienced T2D; first major drug to use confidential MFG reimbursement pricing; obesity use remains out-of-pocket (§34).",
        "G-BA AMNOG Resolution (2024-05-02)",
        "https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/",
    ),
    (
        "Saxenda (liraglutide)",
        "Germany",
        "Obesity / Weight Management",
        "Approved (EMA)",
        "Not Reimbursed (Excluded under SGB V §34)",
        "Statutory Lifestyle Exclusion (§34 Abs. 1 SGB V)",
        "2016-01-01",
        "Excluded from GKV coverage for weight management under §34 SGB V; generic liraglutide available for T2D (Victoza equivalent).",
        "G-BA / SGB V §34",
        "https://www.g-ba.de/",
    ),
    (
        "Trulicity (dulaglutide)",
        "Germany",
        "Type 2 Diabetes Mellitus",
        "Approved (EMA)",
        "Reimbursed (GKV Statutory Health Insurance)",
        "Minor Added Benefit (Insulin combination) / Not Proven",
        "2015-07-16",
        "G-BA granted hint of minor added benefit in combination with insulin; widely reimbursed in GKV under rebate contracts.",
        "G-BA AMNOG Resolution (2015-07-16)",
        "https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/",
    ),
    # India
    (
        "Ozempic (semaglutide)",
        "India",
        "Type 2 Diabetes Mellitus",
        "Approved (CDSCO)",
        "Out-of-Pocket (No Universal Public Reimbursement)",
        "Non-Scheduled (No NPPA Ceiling Price); Generics Launched 2026",
        "2026-03-20",
        "Approved by CDSCO; not on NLEM/NPPA ceiling list. Following March 2026 patent expiry, domestic generics (Natco, Glenmark, Alkem) launched from INR 1,290/month.",
        "CDSCO / NPPA Pharma Sahi Daam",
        "https://nppaipdms.gov.in/",
    ),
    (
        "Wegovy (semaglutide)",
        "India",
        "Obesity / Weight Management",
        "Approved (CDSCO)",
        "Out-of-Pocket (Schedule H Prescription)",
        "Non-Scheduled (No NPPA Ceiling Price)",
        "2025-06-01",
        "CDSCO-approved for chronic weight management; Novo Nordisk implemented India price cuts; paid out-of-pocket without NPPA price cap.",
        "CDSCO / NPPA",
        "https://nppaipdms.gov.in/",
    ),
    (
        "Mounjaro (tirzepatide)",
        "India",
        "Type 2 Diabetes & Obesity",
        "Approved (CDSCO)",
        "Out-of-Pocket (Schedule H Prescription)",
        "Non-Scheduled (No NPPA Ceiling Price); Patent Protected",
        "2025-03-20",
        "CDSCO-approved for T2D and chronic weight management; no generic competition; priced via manufacturer MRP without NPPA ceiling.",
        "CDSCO / NPPA",
        "https://nppaipdms.gov.in/",
    ),
    (
        "Saxenda (liraglutide)",
        "India",
        "Obesity / Weight Management",
        "Limited Commercial Availability",
        "Out-of-Pocket (Limited Import / Generic Liraglutide for T2D)",
        "Non-Scheduled (No NPPA Ceiling Price)",
        "2024-01-01",
        "Saxenda obesity pen has limited/irregular retail availability; liraglutide is widely available for T2D (Victoza & domestic generics ~INR 1,900).",
        "CDSCO / Indian Retail Audit",
        "https://nppaipdms.gov.in/",
    ),
    (
        "Trulicity (dulaglutide)",
        "India",
        "Type 2 Diabetes Mellitus",
        "Approved (CDSCO)",
        "Out-of-Pocket (Schedule H Prescription)",
        "Non-Scheduled (No NPPA Ceiling Price)",
        "2016-01-01",
        "Established T2D injectable in India; non-scheduled under NPPA DPCO; subject to cold-chain retail distribution.",
        "CDSCO / NPPA",
        "https://nppaipdms.gov.in/",
    ),
]


def seed_all(db_path: str | Path | None = None) -> None:
    """Initialize database and seed drugs, markets, pricing, access_status, and sources."""
    initialize_database(db_path=db_path, reset=True)
    conn = create_connection(db_path)
    cursor = conn.cursor()

    try:
        cursor.executemany(
            """
            INSERT OR IGNORE INTO drugs
            (drug_name, brand_name, generic_name, manufacturer, mechanism_of_action, therapeutic_area, primary_indication)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            DRUGS,
        )

        cursor.executemany(
            """
            INSERT OR IGNORE INTO markets
            (country_name, country_code, currency, hta_body, pricing_authority)
            VALUES (?, ?, ?, ?, ?)
            """,
            MARKETS,
        )
        conn.commit()

        cursor.execute("SELECT drug_name, drug_id FROM drugs")
        drug_map = dict(cursor.fetchall())

        cursor.execute("SELECT country_name, market_id FROM markets")
        market_map = dict(cursor.fetchall())

        for row in PRICING_RECORDS:
            (
                drug_name,
                country_name,
                pack_desc,
                list_price,
                currency,
                monthly_local,
                price_type,
                source_name,
                source_url,
                recorded_date,
            ) = row
            monthly_usd = round(monthly_local * FX_TO_USD[currency], 2)
            cursor.execute(
                """
                INSERT OR IGNORE INTO pricing
                (drug_id, market_id, pack_description, list_price, currency, monthly_cost_local, monthly_cost_usd, price_type, source_name, source_url, recorded_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    drug_map[drug_name],
                    market_map[country_name],
                    pack_desc,
                    list_price,
                    currency,
                    monthly_local,
                    monthly_usd,
                    price_type,
                    source_name,
                    source_url,
                    recorded_date,
                ),
            )

        for row in ACCESS_RECORDS:
            (
                drug_name,
                country_name,
                indication,
                approval_status,
                reimbursement_status,
                hta_outcome,
                hta_decision_date,
                access_notes,
                source_name,
                source_url,
            ) = row
            cursor.execute(
                """
                INSERT OR IGNORE INTO access_status
                (drug_id, market_id, indication, approval_status, reimbursement_status, hta_outcome, hta_decision_date, access_notes, source_name, source_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    drug_map[drug_name],
                    market_map[country_name],
                    indication,
                    approval_status,
                    reimbursement_status,
                    hta_outcome,
                    hta_decision_date,
                    access_notes,
                    source_name,
                    source_url,
                ),
            )

            cursor.execute(
                """
                INSERT OR IGNORE INTO sources
                (drug_id, market_id, source_name, source_url, document_type, publication_date, local_file_path)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    drug_map[drug_name],
                    market_map[country_name],
                    source_name,
                    source_url,
                    "HTA / Regulatory Guidance",
                    hta_decision_date,
                    None,
                ),
            )

        conn.commit()
        print("Seeded drugs, markets, pricing, access_status, and sources successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    seed_all()
