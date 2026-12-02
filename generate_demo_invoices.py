"""Write synthetic supplier bills into demo_invoices/.

The shops, prices, and invoice numbers are made up. Real bills stay in invoices/
and are not committed. Prices are integer cents so the printed totals cannot drift.

Cheapest unit prices in this set:
- Chakki Atta 10kg: Karachi Grocer GmbH, 11,50 EUR, RE-2026003
- PG Tips Tea Bags 240: Indus Wholesale GmbH, 6,20 EUR, RE-2026005
- Basmati Rice 5kg: Indus Wholesale GmbH, 7,90 EUR, RE-2026005
- Haldi 1kg: Himalaya Foods AG, 3,90 EUR, RE-2026004

Invoice RE-2026005 total is 93,60 EUR.
"""

from __future__ import annotations

from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent / "demo_invoices"

# vendor, email, invoice number, date, (sku, product, qty, unit price cents)
INVOICES: list[dict[str, object]] = [
    {
        "vendor": "Lahore Spice GmbH",
        "email": "accounts@lahorespice.example",
        "number": "RE-2026001",
        "date": "03.03.2026",
        "lines": [
            ("A100", "Chakki Atta 10kg", 4, "BAG", 1190),
            ("H100", "Haldi 1kg", 2, "KG", 410),
        ],
    },
    {
        "vendor": "Punjab Pantry Ltd",
        "email": "accounts@punjabpantry.example",
        "number": "RE-2026002",
        "date": "18.03.2026",
        "lines": [
            ("A100", "Chakki Atta 10kg", 3, "BAG", 1240),
            ("T240", "PG Tips Tea Bags 240", 6, "BOX", 680),
            ("B500", "Basmati Rice 5kg", 2, "BAG", 850),
        ],
    },
    {
        "vendor": "Karachi Grocer GmbH",
        "email": "accounts@karachigrocer.example",
        "number": "RE-2026003",
        "date": "22.03.2026",
        "lines": [
            ("A100", "Chakki Atta 10kg", 5, "BAG", 1150),
            ("H100", "Haldi 1kg", 3, "KG", 460),
        ],
    },
    {
        "vendor": "Himalaya Foods AG",
        "email": "accounts@himalayafoods.example",
        "number": "RE-2026004",
        "date": "02.04.2026",
        "lines": [
            ("B500", "Basmati Rice 5kg", 8, "BAG", 820),
            ("H100", "Haldi 1kg", 4, "KG", 390),
        ],
    },
    {
        "vendor": "Indus Wholesale GmbH",
        "email": "accounts@induswholesale.example",
        "number": "RE-2026005",
        "date": "15.04.2026",
        "lines": [
            ("T240", "PG Tips Tea Bags 240", 10, "BOX", 620),
            ("B500", "Basmati Rice 5kg", 4, "BAG", 790),
        ],
    },
    {
        "vendor": "Lahore Spice GmbH",
        "email": "accounts@lahorespice.example",
        "number": "RE-2026006",
        "date": "28.04.2026",
        "lines": [
            ("A100", "Chakki Atta 10kg", 6, "BAG", 1210),
            ("T240", "PG Tips Tea Bags 240", 4, "BOX", 650),
        ],
    },
    {
        "vendor": "Punjab Pantry Ltd",
        "email": "accounts@punjabpantry.example",
        "number": "RE-2026007",
        "date": "06.05.2026",
        "lines": [
            ("H100", "Haldi 1kg", 5, "KG", 440),
            ("B500", "Basmati Rice 5kg", 3, "BAG", 810),
        ],
    },
    {
        "vendor": "Karachi Grocer GmbH",
        "email": "accounts@karachigrocer.example",
        "number": "RE-2026008",
        "date": "19.05.2026",
        "lines": [
            ("T240", "PG Tips Tea Bags 240", 8, "BOX", 640),
            ("A100", "Chakki Atta 10kg", 2, "BAG", 1170),
        ],
    },
    {
        "vendor": "Himalaya Foods AG",
        "email": "accounts@himalayafoods.example",
        "number": "RE-2026009",
        "date": "02.06.2026",
        "lines": [
            ("A100", "Chakki Atta 10kg", 4, "BAG", 1200),
            ("H100", "Haldi 1kg", 2, "KG", 400),
            ("B500", "Basmati Rice 5kg", 2, "BAG", 830),
        ],
    },
]


def eur(cents: int) -> str:
    return f"{cents // 100},{cents % 100:02d}"


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _page_stream(invoice: dict[str, object]) -> bytes:
    lines = invoice["lines"]
    assert isinstance(lines, list)
    total = sum(int(qty) * int(price) for _, _, qty, _, price in lines)
    commands = ["0.6 w"]
    y = 790

    def text(x: float, baseline: float, value: str, size: int = 11, font: str = "F1") -> None:
        commands.append(f"BT /{font} {size} Tf 1 0 0 1 {x:.2f} {baseline:.2f} Tm ({_escape(value)}) Tj ET")

    text(48, y, str(invoice["vendor"]), 16, "F2")
    for line in (
        f"Supplier: {invoice['vendor']}",
        f"Email: {invoice['email']}",
        f"Invoice No: {invoice['number']}",
        f"Invoice Date: {invoice['date']}",
        "Currency: EUR",
        "Synthetic invoice for the public demo. Not a real bill.",
    ):
        y -= 18
        text(48, y, line)

    columns = [34, 52, 176, 40, 54, 62, 62]
    headers = ["Pos", "Art.-Nr", "Bezeichnung", "Menge", "Einheit", "E.-Preis", "G.-Preis"]
    rows = [headers]
    for index, (sku, product, qty, unit, price) in enumerate(lines, start=1):
        amount = int(qty) * int(price)
        rows.append([str(index), str(sku), str(product), str(qty), str(unit), eur(int(price)), eur(amount)])

    row_height = 20
    table_top = y - 28
    x0 = 48
    for row_index, row in enumerate(rows):
        cell_bottom = table_top - (row_index + 1) * row_height
        x = x0
        for width, cell in zip(columns, row):
            commands.append(f"{x:.2f} {cell_bottom:.2f} {width:.2f} {row_height:.2f} re S")
            font = "F2" if row_index == 0 else "F1"
            text(x + 4, cell_bottom + 6, cell, 9, font)
            x += width

    total_y = table_top - len(rows) * row_height - 24
    text(48, total_y, f"Total: {eur(total)} EUR", 12, "F2")
    return ("\n".join(commands) + "\n").encode("latin-1")


def render_pdf(content: bytes) -> bytes:
    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>"
        ),
        4: b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"endstream",
        5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        6: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    }
    chunks = [b"%PDF-1.4\n"]
    offsets = [0]
    for number in range(1, 7):
        offsets.append(sum(len(part) for part in chunks))
        chunks.append(f"{number} 0 obj\n".encode("ascii") + objects[number] + b"\nendobj\n")
    xref_at = sum(len(part) for part in chunks)
    xref = [b"xref\n0 7\n", b"0000000000 65535 f \n"]
    xref.extend(f"{offset:010d} 00000 n \n".encode("ascii") for offset in offsets[1:])
    trailer = b"trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n" + str(xref_at).encode("ascii") + b"\n%%EOF\n"
    return b"".join(chunks + xref + [trailer])


def write_demo_invoices(directory: Path = OUTPUT_DIR) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for invoice in INVOICES:
        number = str(invoice["number"])
        lines = invoice["lines"]
        assert isinstance(lines, list) and lines
        path = directory / f"{number}.pdf"
        path.write_bytes(render_pdf(_page_stream(invoice)))
        total = sum(int(qty) * int(price) for _, _, qty, _, price in lines)
        print(f"{path.name}: {invoice['vendor']} {invoice['date']} total {eur(total)} EUR, {len(lines)} lines")
        written.append(path)
    return written


if __name__ == "__main__":
    paths = write_demo_invoices()
    print(f"Wrote {len(paths)} demo invoices to {OUTPUT_DIR}.")
