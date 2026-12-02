"""Structured invoice lines and the read-only SQLite table the agent queries."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import BaseModel, ValidationError, field_validator

DEFAULT_DB = Path(__file__).resolve().parent / "invoice_lines.db"
_WRITE_SQL = re.compile(r"\b(insert|update|delete|drop|alter|attach|detach|pragma|create|vacuum|reindex|replace)\b", re.I)


class InvoiceLine(BaseModel):
    vendor: str
    invoice_number: str
    date: str
    product: str
    quantity: Decimal
    unit: str = ""
    unit_price: Decimal
    line_total: Decimal
    source: str = ""

    @field_validator("date")
    @classmethod
    def normalize_date(cls, value: str) -> str:
        text = value.strip()
        for fmt in ("%d.%m.%Y", "%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, fmt).date().isoformat()
            except ValueError:
                continue
        return text

    @field_validator("quantity", "unit_price", "line_total", mode="before")
    @classmethod
    def as_decimal(cls, value: object) -> Decimal:
        if isinstance(value, Decimal):
            return value
        try:
            return Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError(f"not a decimal: {value}") from exc

    def row(self) -> tuple[object, ...]:
        return (
            self.vendor,
            self.invoice_number,
            self.date,
            self.product,
            float(self.quantity),
            self.unit,
            _cents(self.unit_price),
            _cents(self.line_total),
            self.source,
        )


def _cents(amount: Decimal) -> int:
    return int((amount * 100).quantize(Decimal("1")))


def parse_money(value: object) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip().replace("EUR", "").replace("€", "").replace(" ", "")
    if not text:
        return None
    negative = text.startswith("-")
    text = text[1:] if text[:1] in "+-" else text
    text = re.sub(r"[^0-9,.-]", "", text)
    if not re.search(r"\d", text):
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            whole, frac = text.rsplit(",", 1)
            whole = whole.replace(".", "")
        else:
            whole, frac = text.rsplit(".", 1)
            whole = whole.replace(",", "")
    elif "," in text:
        whole, frac = text.rsplit(",", 1)
        whole = whole.replace(".", "")
    elif "." in text:
        whole, frac = text.rsplit(".", 1)
        if len(frac) != 2:
            whole, frac = text.replace(".", ""), "00"
    else:
        whole, frac = text, "00"
    whole = whole.replace("-", "") or "0"
    if not whole.isdigit() or not frac.isdigit():
        return None
    cents = int(whole) * 100 + int((frac + "00")[:2])
    if negative:
        cents = -cents
    return Decimal(cents) / Decimal(100)


def parse_quantity(value: object) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip().replace(" ", "")
    if not text:
        return None
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def line_from_metadata(metadata: dict[str, object]) -> InvoiceLine | None:
    product = str(metadata.get("product") or "").strip()
    quantity = parse_quantity(metadata.get("qty"))
    unit_price = parse_money(metadata.get("unit_price"))
    if not product or quantity is None or unit_price is None:
        return None
    line_total = parse_money(metadata.get("amount"))
    if line_total is None:
        line_total = (quantity * unit_price).quantize(Decimal("0.01"))
    try:
        return InvoiceLine(
            vendor=str(metadata.get("vendor_name") or "Unknown Vendor"),
            invoice_number=str(metadata.get("invoice_number") or "Unknown"),
            date=str(metadata.get("invoice_date") or ""),
            product=product,
            quantity=quantity,
            unit=str(metadata.get("unit") or ""),
            unit_price=unit_price,
            line_total=line_total,
            source=str(metadata.get("source") or ""),
        )
    except ValidationError:
        return None


def lines_from_documents(documents: list[object]) -> list[InvoiceLine]:
    lines = []
    for document in documents:
        metadata = getattr(document, "metadata", None) or {}
        if metadata.get("chunk_type") != "line_item":
            continue
        if line := line_from_metadata(metadata):
            lines.append(line)
    return lines


class LineStore:
    def __init__(self, path: str | Path = DEFAULT_DB) -> None:
        target = ":memory:" if str(path) == ":memory:" else str(Path(path))
        self.conn = sqlite3.connect(target, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invoice_line (
                vendor TEXT NOT NULL,
                invoice_number TEXT NOT NULL,
                date TEXT NOT NULL,
                product TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                unit_price_cents INTEGER NOT NULL,
                line_total_cents INTEGER NOT NULL,
                source TEXT NOT NULL
            )
            """
        )
        self.conn.execute("DROP VIEW IF EXISTS invoice_lines")
        self.conn.execute(
            """
            CREATE VIEW invoice_lines AS
            SELECT vendor, invoice_number, date, product, quantity, unit,
                   unit_price_cents / 100.0 AS unit_price,
                   line_total_cents / 100.0 AS line_total,
                   source
            FROM invoice_line
            """
        )
        self.conn.commit()

    def replace_sources(self, sources: list[str], lines: list[InvoiceLine]) -> None:
        with self.conn:
            for source in sorted(set(sources)):
                self.conn.execute("DELETE FROM invoice_line WHERE source = ?", (source,))
            if lines:
                self.conn.executemany(
                    """
                    INSERT INTO invoice_line (
                        vendor, invoice_number, date, product, quantity, unit,
                        unit_price_cents, line_total_cents, source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [line.row() for line in lines],
                )

    def fetch(self, sql: str, params: tuple[object, ...] = ()) -> list[sqlite3.Row]:
        statement = _read_only_sql(sql)
        if statement.startswith("Rejected:"):
            raise ValueError(statement)
        try:
            return list(self.conn.execute(statement, params))
        except sqlite3.Error as exc:
            raise ValueError(f"SQL error: {exc}") from exc

    def query(self, sql: str, limit: int = 50) -> str:
        statement = _read_only_sql(sql)
        if statement.startswith("Rejected:"):
            return statement
        try:
            cursor = self.conn.execute(statement)
        except sqlite3.Error as exc:
            return f"SQL error: {exc}"
        columns = [item[0] for item in cursor.description or []]
        rows = cursor.fetchmany(limit + 1)
        truncated = len(rows) > limit
        preview = rows[:limit]
        if not preview:
            return "Query returned no rows."
        header = " | ".join(columns)
        rule = " | ".join("---" for _ in columns)
        body = [" | ".join("" if value is None else str(value) for value in row) for row in preview]
        text = "\n".join([header, rule, *body])
        if truncated:
            text += f"\n\nResults truncated to {limit} rows."
        return text


def _read_only_sql(sql: str) -> str:
    statement = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    statement = re.sub(r"--.*?$", " ", statement, flags=re.M).strip().rstrip(";").strip()
    if not statement:
        return "Rejected: empty query."
    if ";" in statement:
        return "Rejected: only one statement is allowed."
    if not re.match(r"(?is)^(select|with)\b", statement):
        return "Rejected: only a SELECT query is allowed."
    if _WRITE_SQL.search(statement):
        return "Rejected: only a read-only SELECT is allowed."
    return statement
