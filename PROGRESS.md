# Progress log

Short record of where the project is and what to do next. Update this as steps get done.

## Where we are (2026-12-02)

The local agent still works against the shop's real bills: PDFs in `invoices/` (gitignored) go to Qdrant Cloud through `vector_storage.py`, and questions go through `invoice_agent.py`.

The local demo is in git. Nine synthetic bills are in `demo_invoices/`. With no `QDRANT_HOST`, `app.py` indexes those PDFs into in-memory Qdrant at startup. The screen title is "Spice Shop Invoice Agent", the banner says "Demo data, not the shop's bills", and there are three example buttons. There is no hosted demo. The README quick start for that local run is written and not committed yet.

Checked by reading the PDFs back with the same extractor the agent uses: all 9 vendors, invoice numbers, and dates match, all 20 line items match the prices in `generate_demo_invoices.py`, and invoice RE-2026005 contains `Total: 93,60 EUR`. Indexing those chunks into in-memory Qdrant stored 29 points.

## Demo checklist (roadmap section 1)

1. [x] Script `generate_demo_invoices.py` writes 9 fake bills into `demo_invoices/`. Prices are EUR. Vendors are invented. Committed.
2. [x] App code indexes `demo_invoices/` into in-memory Qdrant when `QDRANT_HOST` is unset (or `INVOICE_SOURCE=demo`). `GOOGLE_API_KEY` comes from the environment.
3. [x] Banner: "Demo data, not the shop's bills".
4. [x] Example buttons: cheapest vendor (PG Tips), atta price comparison, total for RE-2026005 (93,60 EUR).
5. [x] Gradio title is "Spice Shop Invoice Agent".
6. [ ] Commit the README quick start (`uv sync`, set `GOOGLE_API_KEY`, `uv run python app.py`). That is how someone runs the demo. No Space URL.

Answers the buttons should be able to reach, once Gemini is configured:

- Cheapest PG Tips tea bags: Indus Wholesale GmbH, 6,20 EUR, invoice RE-2026005.
- Cheapest chakki atta 10kg: Karachi Grocer GmbH, 11,50 EUR, invoice RE-2026003.
- Invoice RE-2026005 total: 93,60 EUR.

## Next

1. Commit the README quick start when you want it in git.
2. Then roadmap section 2: line items in SQLite and a read-only SQL tool. Remove the "Current limits" note in the README after that.

## Session notes

- 2026-12-02: Recorded section 1 as the next block of work. No code yet.
- 2026-12-02: Added the demo bills, startup indexing, banner, example buttons, and the new title. `uv run` cannot start `.venv\Scripts\python.exe` on this machine because Windows Application Control blocks that file. Generation and extraction were checked with the installed Python 3.13 instead. The Gradio page was not opened in a browser in this session.
