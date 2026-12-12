"""GenAI extraction pipeline: extracts key HTA quotes, page numbers, and decision rationales into SQLite."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import pdfplumber
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.database import create_connection

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
DEFAULT_MODEL = "gemini-3.5-flash-lite"


class ExtractedQuote(BaseModel):
    page_number: int = Field(..., description="1-based page number from the document where the excerpt appears.")
    section_heading: str = Field(..., description="Section heading or topic under which this excerpt appears.")
    excerpt_type: Literal[
        "Clinical Effectiveness",
        "Cost-Effectiveness / ICER",
        "Reimbursement Restriction",
        "Added Benefit Rating",
        "Pricing / Regulatory",
    ] = Field(..., description="Category of the HTA or regulatory evidence.")
    quote_text: str = Field(..., description="Verbatim key excerpt or quote from the document.")
    decision_rationale: str = Field(..., description="Concise explanation of the HTA or regulatory decision rationale.")


class ExtractionBatch(BaseModel):
    evidence_items: list[ExtractedQuote]


def parse_document_text(file_path: Path) -> tuple[dict[str, str], str]:
    """Read a .txt or .pdf file into metadata headers and page-marked body text."""
    metadata: dict[str, str] = {}
    if file_path.suffix.lower() == ".pdf":
        pages: list[str] = []
        with pdfplumber.open(file_path) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                pages.append(f"--- PAGE {idx} ---\n{text}")
        return metadata, "\n\n".join(pages)

    raw_text = file_path.read_text(encoding="utf-8")
    lines = raw_text.splitlines()
    body_start = 0
    for idx, line in enumerate(lines):
        if line.strip().startswith("--- PAGE"):
            body_start = idx
            break
        if ":" in line:
            key, val = line.split(":", 1)
            metadata[key.strip().upper()] = val.strip()
    body = "\n".join(lines[body_start:])
    return metadata, body


@retry(
    retry=retry_if_exception_type(errors.ServerError),
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=2, min=2, max=16),
    reraise=True,
)
def extract_quotes_with_gemini(
    client: genai.Client,
    document_text: str,
    drug_name: str,
    country_name: str,
    source_name: str,
    model_name: str = DEFAULT_MODEL,
) -> list[ExtractedQuote]:
    """Call Gemini with structured JSON output to extract HTA quotes and rationales."""
    prompt = f"""You are a pharmaceutical market access & HTA analyst.
Extract 2 to 4 of the most important verbatim quotes and decision rationales from the following HTA/regulatory document.

Context:
- Product: {drug_name}
- Market: {country_name}
- Source: {source_name}

Rules:
1. Each `quote_text` MUST be a verbatim excerpt from the document text below (do not paraphrase `quote_text`).
2. `page_number` MUST match the `--- PAGE X ---` marker immediately preceding that text.
3. `decision_rationale` should concisely explain why the HTA/regulatory body reached that conclusion or restriction.
4. Choose the most accurate `excerpt_type` from the allowed enum values.

Document:
{document_text}
"""
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractionBatch,
            temperature=0.1,
        ),
    )

    payload = json.loads(response.text)
    batch = ExtractionBatch(**payload)
    return batch.evidence_items


def run_extraction(
    raw_dir: Path | None = None,
    db_path: Path | None = None,
    model_name: str = DEFAULT_MODEL,
) -> int:
    """Process all documents in data/raw/ and store extracted quotes in quotes_and_evidence."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env file.")

    target_dir = raw_dir or RAW_DIR
    files = sorted(
        [p for p in target_dir.iterdir() if p.is_file() and p.suffix.lower() in {".txt", ".pdf"}]
    )
    if not files:
        print(f"No .txt or .pdf documents found in {target_dir}")
        return 0

    client = genai.Client(api_key=api_key)
    conn = create_connection(db_path)
    cursor = conn.cursor()

    inserted_count = 0
    try:
        cursor.execute("SELECT drug_name, drug_id FROM drugs")
        drug_map = dict(cursor.fetchall())

        cursor.execute("SELECT country_name, market_id FROM markets")
        market_map = dict(cursor.fetchall())

        for file_path in files:
            metadata, doc_text = parse_document_text(file_path)
            drug_name = metadata.get("DRUG_NAME", "")
            country_name = metadata.get("COUNTRY", "")
            source_name = metadata.get("SOURCE_NAME", file_path.stem)
            source_url = metadata.get("SOURCE_URL", "")

            if drug_name not in drug_map or country_name not in market_map:
                print(f"Skipping {file_path.name}: unmapped drug '{drug_name}' or country '{country_name}'.")
                continue

            drug_id = drug_map[drug_name]
            market_id = market_map[country_name]

            cursor.execute(
                """
                SELECT source_id FROM sources
                WHERE drug_id = ? AND market_id = ? AND source_name = ?
                """,
                (drug_id, market_id, source_name),
            )
            row = cursor.fetchone()
            source_id = row[0] if row else None
            if source_id is not None:
                cursor.execute(
                    "UPDATE sources SET local_file_path = ? WHERE source_id = ?",
                    (str(file_path), source_id),
                )

            print(f"Extracting evidence from {file_path.name} using {model_name}...")
            items = extract_quotes_with_gemini(
                client=client,
                document_text=doc_text,
                drug_name=drug_name,
                country_name=country_name,
                source_name=source_name,
                model_name=model_name,
            )

            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            for item in items:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO quotes_and_evidence
                    (drug_id, market_id, source_id, source_name, source_url, page_number,
                     section_heading, excerpt_type, quote_text, decision_rationale,
                     extracted_by_model, extracted_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        drug_id,
                        market_id,
                        source_id,
                        source_name,
                        source_url,
                        item.page_number,
                        item.section_heading,
                        item.excerpt_type,
                        item.quote_text,
                        item.decision_rationale,
                        model_name,
                        now_iso,
                    ),
                )
                if cursor.rowcount > 0:
                    inserted_count += 1
            conn.commit()

        print(f"Extraction complete. Inserted {inserted_count} new quote/evidence rows.")
        return inserted_count
    finally:
        conn.close()


if __name__ == "__main__":
    run_extraction()
