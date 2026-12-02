# Progress log

Short record of where the project is and what to do next. Update this as steps get done.

## Where we are (2026-12-02)

The local agent still works against the shop's real bills: PDFs in `invoices/` (gitignored) go to Qdrant Cloud through `vector_storage.py`, and questions go through `invoice_agent.py`.

The local demo is in git. Nine synthetic bills are in `demo_invoices/`. With no `QDRANT_HOST`, `app.py` indexes those PDFs into in-memory Qdrant and SQLite at startup. The screen title is "Spice Shop Invoice Agent", the banner says "Demo data, not the shop's bills", and there are four example buttons. There is no hosted demo. The README quick start is already in git.

Checked by reading the PDFs back with the same extractor the agent uses: all 9 vendors, invoice numbers, and dates match, all 20 line items match the prices in `generate_demo_invoices.py`, and invoice RE-2026005 contains `Total: 93,60 EUR`. Indexing those chunks into in-memory Qdrant stored 29 points.

## Demo checklist (roadmap section 1)

1. [x] Script `generate_demo_invoices.py` writes 9 fake bills into `demo_invoices/`. Prices are EUR. Vendors are invented. Committed.
2. [x] App code indexes `demo_invoices/` into in-memory Qdrant when `QDRANT_HOST` is unset (or `INVOICE_SOURCE=demo`). `GOOGLE_API_KEY` comes from the environment.
3. [x] Banner: "Demo data, not the shop's bills".
4. [x] Example buttons: cheapest vendor (PG Tips), atta price comparison, total for RE-2026005 (93,60 EUR).
5. [x] Gradio title is "Spice Shop Invoice Agent".
6. [x] README quick start (`uv sync`, set `GOOGLE_API_KEY`, `uv run python app.py`). No Space URL. This was already in git before the SQL work.

## Line items (roadmap section 2)

1. [x] Pydantic `InvoiceLine` filled from the pdfplumber tables, including the unit column.
2. [x] SQLite table next to the Qdrant chunks. Demo startup keeps it in memory. Shop ingest writes `invoice_lines.db` (gitignored).
3. [x] Agent tool `query_invoice_lines`: one read-only SELECT. Vector search still matches product names.
4. [x] Removed the "Current limits" note in the README.

Checked without Gemini, by loading the nine demo PDFs into SQLite and running the March query:

`SELECT ROUND(SUM(line_total), 2) FROM invoice_lines WHERE product LIKE '%atta%' AND date >= '2026-03-01' AND date < '2026-04-01'`

Result: **142.30 EUR**. Hand total of the March atta lines: 4 × 11,90 + 3 × 12,40 + 5 × 11,50 = 47,60 + 37,20 + 57,50 = 142,30. All 20 lines loaded. A second ingest did not duplicate them. INSERT and multi-statement SQL are rejected.

Answers the buttons should be able to reach, once Gemini is configured:

- Cheapest PG Tips tea bags: Indus Wholesale GmbH, 6,20 EUR, invoice RE-2026005.
- Cheapest chakki atta 10kg: Karachi Grocer GmbH, 11,50 EUR, invoice RE-2026003.
- Invoice RE-2026005 total: 93,60 EUR.
- Atta spend in March: 142,30 EUR.

## Tests and CI (roadmap section 3)

1. [x] `tests/test_demo_invoices.py` checks all 9 vendors and all 20 line items against `demo_invoices/`.
2. [x] `evals/golden_questions.json` has the four exact answers. `rag-agent-evals` scores them with `python scripts/run_eval.py --agent spice-shop`. The run on 2026-12-02 was 4 passed, fact coverage 1.0. It does not call Gemini.
3. [x] `.github/workflows/ci.yml` runs ruff and pytest on every push and pull request. It has not run on GitHub until this is pushed.

`ruff check` passed and `pytest` passed: 3 tests.

## Next

Roadmap section 4: photographed bills. Extract the same `InvoiceLine` fields from phone photos with a vision model, and compare them with pdfplumber where a bill exists as both a PDF and a photo.

## Session notes

- 2026-12-02: Recorded section 1 as the next block of work. No code yet.
- 2026-12-02: Added the demo bills, startup indexing, banner, example buttons, and the new title. `uv run` cannot start `.venv\Scripts\python.exe` on this machine because Windows Application Control blocks that file. Generation and extraction were checked with the installed Python 3.13 instead. The Gradio page was not opened in a browser in this session.
- 2026-12-02: The README quick start was already committed, so the next step was the SQL line items. March atta spend matches 142,30 EUR. Not committed yet.
- 2026-12-02: Added extraction tests, golden questions, and CI. Local pytest passed 3 tests. The eval runner passed 4 of 4. Not committed yet. The `rag-agent-evals` repo also has the new dataset and `--agent spice-shop`.
