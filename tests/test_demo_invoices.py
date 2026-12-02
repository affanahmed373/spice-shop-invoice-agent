"""Vendor extraction, line items, and exact demo answers. No Gemini calls."""

from __future__ import annotations

import json
from pathlib import Path

from generate_demo_invoices import INVOICES
from invoice_lines import LineStore, lines_from_documents
from vector_storage import demo_invoice_paths, extract_documents

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "evals" / "golden_questions.json"

FACTS = {
    "Which vendor has the cheapest unit price for PG Tips tea bags?": ["Indus Wholesale GmbH", "6.20", "RE-2026005"],
    "Compare atta prices across vendors.": ["11.50", "11.70", "11.90", "12.00", "12.10", "12.40", "Karachi Grocer GmbH", "Lahore Spice GmbH", "Himalaya Foods AG", "Punjab Pantry Ltd"],
    "What is the total amount on invoice RE-2026005?": ["93.60", "RE-2026005"],
    "How much did we spend on atta in March?": ["142.30"],
}


def test_vendors_and_line_items_match_the_catalog() -> None:
    documents, summaries = extract_documents(demo_invoice_paths())
    by_source = {item["source"]: item for item in summaries}
    lines = lines_from_documents(documents)

    assert len(by_source) == len(INVOICES) == 9
    assert len(lines) == 20

    for invoice in INVOICES:
        number = str(invoice["number"])
        summary = by_source[f"{number}.pdf"]
        assert summary["vendor_name"] == invoice["vendor"]
        assert summary["invoice_number"] == number
        assert summary["invoice_date"] == invoice["date"]
        got = [line for line in lines if line.invoice_number == number]
        assert len(got) == len(invoice["lines"])
        for expected, line in zip(invoice["lines"], got, strict=True):
            _sku, product, qty, unit, cents = expected
            assert line.product == product
            assert line.unit == unit
            assert line.quantity == qty
            assert line.unit_price * 100 == cents
            assert line.line_total * 100 == qty * cents


def test_golden_questions_match_hand_totals() -> None:
    from eval_api import answer

    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert [item["question"] for item in golden] == list(FACTS)
    for item in golden:
        reply = answer(item["question"])
        assert item["expected_answer"] in reply
        for fact in FACTS[item["question"]]:
            assert fact in reply


def test_sql_tool_rejects_writes() -> None:
    store = LineStore(":memory:")
    assert store.query("DELETE FROM invoice_line").startswith("Rejected")
    assert "only one statement" in store.query("SELECT 1; DROP TABLE invoice_line")
    try:
        store.fetch("INSERT INTO invoice_line (vendor) VALUES ('x')")
    except ValueError as exc:
        assert "Rejected" in str(exc)
    else:
        raise AssertionError("INSERT was accepted")
