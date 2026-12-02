"""Exact answers for the demo bills, computed from SQLite.

`rag-agent-evals` calls `answer` so the golden questions do not need Gemini.
"""

from __future__ import annotations

import re

from invoice_lines import LineStore, lines_from_documents
from vector_storage import demo_invoice_paths, extract_documents

_MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}
_PRODUCTS = (
    ("pg tips", "%PG Tips%", "PG Tips tea bags"),
    ("atta", "%atta%", "Chakki atta"),
    ("basmati", "%basmati%", "Basmati rice"),
    ("haldi", "%haldi%", "Haldi"),
)

_store: LineStore | None = None


def demo_store() -> LineStore:
    global _store
    if _store is None:
        paths = demo_invoice_paths()
        documents, _ = extract_documents(paths)
        store = LineStore(":memory:")
        store.replace_sources([path.name for path in paths], lines_from_documents(documents))
        _store = store
    return _store


def answer(question: str) -> str:
    store = demo_store()
    text = question.lower()
    if invoice := re.search(r"\bre-\d+\b", text):
        return _invoice_total(store, invoice.group(0).upper())
    product = _product(text)
    if product and _month(text) and re.search(r"\b(spend|spent|how much)\b", text):
        like, label = product[1], product[2]
        return _period_total(store, like, label, _month(text))
    if product and re.search(r"\b(cheap|cheaper|cheapest)\b", text):
        return _cheapest(store, product[1], product[2])
    if product and "compare" in text:
        return _compare(store, product[1], product[2])
    return "No exact answer for that question. Ask for a cheapest price, a comparison, an invoice total, or a monthly spend."


def _product(text: str) -> tuple[str, str, str] | None:
    return next((item for item in _PRODUCTS if item[0] in text), None)


def _month(text: str) -> int | None:
    return next((number for name, number in _MONTHS.items() if name in text), None)


def _years(store: LineStore) -> list[str]:
    return [str(row["year"]) for row in store.fetch("SELECT DISTINCT substr(date, 1, 4) AS year FROM invoice_lines ORDER BY year")]


def _invoice_total(store: LineStore, number: str) -> str:
    rows = store.fetch(
        "SELECT printf('%.2f', ROUND(SUM(line_total), 2)) AS total_eur FROM invoice_lines WHERE invoice_number = ?",
        (number,),
    )
    total = rows[0]["total_eur"] if rows else None
    if not total:
        return f"Invoice {number} is not in the demo bills."
    return f"The total amount on invoice {number} is {total} EUR."


def _period_total(store: LineStore, like: str, label: str, month: int) -> str:
    years = _years(store)
    if len(years) != 1:
        return f"Demo bills span more than one year: {', '.join(years)}."
    year = int(years[0])
    start = f"{year}-{month:02d}-01"
    end = f"{year + 1}-01-01" if month == 12 else f"{year}-{month + 1:02d}-01"
    rows = store.fetch(
        """
        SELECT printf('%.2f', ROUND(SUM(line_total), 2)) AS total_eur
        FROM invoice_lines
        WHERE product LIKE ? COLLATE NOCASE AND date >= ? AND date < ?
        """,
        (like, start, end),
    )
    total = rows[0]["total_eur"] if rows else None
    month_name = next(name for name, number in _MONTHS.items() if number == month).title()
    if not total:
        return f"No {label} lines in {month_name} {year}."
    return f"{label} spend in {month_name} {year} was {total} EUR."


def _cheapest(store: LineStore, like: str, label: str) -> str:
    rows = store.fetch(
        """
        SELECT vendor, invoice_number, printf('%.2f', unit_price) AS unit_price
        FROM invoice_lines
        WHERE product LIKE ? COLLATE NOCASE
        ORDER BY unit_price ASC, invoice_number ASC
        LIMIT 1
        """,
        (like,),
    )
    if not rows:
        return f"No {label} lines in the demo bills."
    row = rows[0]
    return f"{row['vendor']} has the cheapest {label} unit price at {row['unit_price']} EUR on invoice {row['invoice_number']}."


def _compare(store: LineStore, like: str, label: str) -> str:
    rows = store.fetch(
        """
        SELECT vendor, invoice_number, printf('%.2f', unit_price) AS unit_price
        FROM invoice_lines
        WHERE product LIKE ? COLLATE NOCASE
        ORDER BY unit_price ASC, invoice_number ASC
        """,
        (like,),
    )
    if not rows:
        return f"No {label} lines in the demo bills."
    parts = [f"{row['vendor']} {row['unit_price']} EUR ({row['invoice_number']})" for row in rows]
    return f"{label} unit prices: " + "; ".join(parts) + "."
