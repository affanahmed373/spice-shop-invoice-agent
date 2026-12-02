# Spice Shop Invoice Agent

A RAG agent built as volunteer work for a real Pakistani spice and grocery shop. The shop buys from several suppliers, and the bills pile up as PDFs. The owner adds those bills to a vector store and asks questions in plain language, such as which supplier is cheapest for a product, instead of comparing bills by hand.

The agent extracts text and line items from each PDF bill, stores them in Qdrant, and answers with the vendor, invoice number, product and unit price it used. It runs on your machine. There is no hosted demo.

## Quick start

Python 3.12 or newer. From the repo root:

```powershell
uv sync
$env:GOOGLE_API_KEY = "your-gemini-key"
uv run python app.py
```

Leave `QDRANT_HOST` unset. Gradio opens in the browser, indexes the synthetic bills in `demo_invoices/` into memory, and shows "Demo data, not the shop's bills." The first launch downloads the `all-MiniLM-L6-v2` embedding model.

The buttons ask for the cheapest PG Tips vendor, an atta price comparison, the total on invoice RE-2026005 (93,60 EUR), and how much the demo bills spent on atta in March (142,30 EUR). That last total comes from the SQLite line items, not from a retrieved chunk.

In Command Prompt use `set GOOGLE_API_KEY=your-gemini-key`. In bash use `export GOOGLE_API_KEY=your-gemini-key`.

If Windows Application Control blocks `.venv\Scripts\python.exe`, recreate the environment with your installed Python, then sync again:

```powershell
py -3.13 -m venv .venv
uv sync
```

## What the shop asks

```
"Which vendor has the cheaper price for PG Tips tea bags?"
"Compare atta prices across vendors."
"What is the total amount on invoice RE-202659666?"
```

Real bills are never committed. The `invoices/` folder is gitignored, so the shop's PDFs stay on the local machine.

## Tech Stack

- **LangChain** — Agent orchestration & text splitting
- **Google Gemini** (`gemini-2.5-flash`) — LLM backbone
- **Qdrant** — Vector database for semantic search
- **sentence-transformers** (`all-MiniLM-L6-v2`) — Embedding model
- **pdfplumber** — PDF text + table extraction
- **SQLite** — Line items for totals and date filters

## Pipeline

1. **PDF extraction** — Extract page text and line-item tables with pdfplumber
2. **Chunking** — Store both page text chunks and structured `line_item` chunks
3. **Embedding** — Generate 384-dim embeddings via `all-MiniLM-L6-v2`
4. **Vector storage** — Store embeddings in Qdrant for similarity search
5. **Line items** — Store each table row in SQLite (`invoice_lines`) with vendor, date, product, quantity, unit, unit price, and line total
6. **Agent** — LangChain agent backed by Gemini. Read-only SQL answers totals. Vector search matches product names.

## Setup

The notebooks are still available as experiments, but the maintained implementation is now in `vector_storage.py`, `invoice_agent.py`, and `app.py`.

The demo needs only `GOOGLE_API_KEY`. Leave `QDRANT_HOST` unset and the app indexes `demo_invoices/` into memory. Set the Qdrant variables when you want the shop's real collection.

Environment variables:

| Variable | Description |
|---|---|
| `GOOGLE_API_KEY` | Google AI / Gemini API key |
| `QDRANT_API_KEY` | Qdrant Cloud API key |
| `QDRANT_HOST` | Qdrant cluster URL |

## Usage

Ingest all PDFs in the local `invoices/` folder into Qdrant:

```bash
uv run python vector_storage.py
```

Ask questions from the command line:

```bash
uv run python invoice_agent.py
```

Run the Gradio app against the shop's Qdrant collection (set `QDRANT_HOST` and `QDRANT_API_KEY` first):

```bash
uv run python app.py
```

Regenerate the synthetic bills, then open the same local app with `QDRANT_HOST` unset:

```bash
uv run python generate_demo_invoices.py
uv run python app.py
```

Set `INVOICE_SOURCE=demo` to force those synthetic bills even when `QDRANT_HOST` is set. Real bills stay out of the repo. The `invoices/` folder is gitignored. The PDFs in `demo_invoices/` are generated fiction.

## Tests

```bash
uv sync --group dev
uv run ruff check .
uv run pytest
```

`tests/test_demo_invoices.py` checks vendor and line-item extraction against `demo_invoices/`. `evals/golden_questions.json` holds the exact answers. Score them from the `rag-agent-evals` repo, which calls `eval_api.answer` and does not call Gemini:

```bash
python scripts/run_eval.py --agent spice-shop --spice-shop-root ../spice-shop-invoice-agent
```

## Project Layout

```
spice-shop-invoice-agent/
├── app.py                       # Local Gradio app
├── eval_api.py                  # Exact demo answers for rag-agent-evals
├── invoice_agent.py             # Retrieval tools, SQL tool, and Gemini agent
├── invoice_lines.py             # InvoiceLine model and read-only SQLite store
├── vector_storage.py            # PDF extraction, chunking, embeddings, and upsert
├── generate_demo_invoices.py    # Writes the synthetic bills in demo_invoices/
├── demo_invoices/               # Fake supplier PDFs, safe to publish
├── evals/golden_questions.json  # Exact answers scored by rag-agent-evals
├── tests/test_demo_invoices.py  # Extraction and golden-answer tests
├── invoice_agent.ipynb          # Original exploratory notebook
├── vector_storage.ipynb         # Original exploratory notebook
├── invoices/                    # Local invoice PDFs (gitignored, not in this repo)
```

The original notebooks remain useful for Colab exploration, but they are no longer required to run the project.

Drop any vendor's PDF into `invoices/` (prefer filenames without spaces). That folder is listed in `.gitignore`, so invoice files stay on your machine. Ingestion auto-discovers `invoices/*.pdf` and extracts vendor-agnostic metadata on every chunk: `vendor_name`, `invoice_number`, `invoice_date`, and `source`.

Each invoice produces:
- `page_text` chunks for general Q&A
- `line_item` chunks (from tables when available, otherwise text heuristics) for product/price comparison

Vendor names come from legal-entity patterns, supplier labels, or email/website domains—not from a hardcoded vendor list. If a PDF has no usable vendor text, set an optional entry in `VENDOR_OVERRIDES`.
