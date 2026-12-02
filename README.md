# Spice Shop Invoice Agent

A RAG agent built as volunteer work for a real Pakistani spice and grocery shop. The shop buys from several suppliers, and the bills pile up as PDFs. The owner adds those bills to a vector store and asks questions in plain language, such as which supplier is cheapest for a product, instead of comparing bills by hand.

The agent extracts text and line items from each PDF bill, stores them in Qdrant, and answers with the vendor, invoice number, product and unit price it used.

## What the shop asks

```
"Which vendor has the cheaper price for PG Tips tea bags?"
"Compare atta prices across vendors."
"What is the total amount on invoice RE-202659666?"
```

Real bills are never committed. The `invoices/` folder is gitignored, so the shop's PDFs stay on the local machine.

## Current limits

Prices and totals are answered from retrieved line-item chunks, so the agent compares what the vector search returns rather than querying every bill. Exact totals over a period ("how much did we spend in March?") need the line items in a structured table, which is the next planned step.

## Tech Stack

- **LangChain** — Agent orchestration & text splitting
- **Google Gemini** (`gemini-2.5-flash`) — LLM backbone
- **Qdrant** — Vector database for semantic search
- **sentence-transformers** (`all-MiniLM-L6-v2`) — Embedding model
- **pdfplumber** — PDF text + table extraction

## Pipeline

1. **PDF extraction** — Extract page text and line-item tables with pdfplumber
2. **Chunking** — Store both page text chunks and structured `line_item` chunks
3. **Embedding** — Generate 384-dim embeddings via `all-MiniLM-L6-v2`
4. **Vector storage** — Store embeddings in Qdrant for similarity search
5. **Agent** — LangChain agent backed by Gemini queries the vector store to answer questions

## Setup

The notebooks are still available as experiments, but the maintained implementation is now in `vector_storage.py`, `invoice_agent.py`, and `app.py`. Install dependencies with:

```bash
uv sync
```

The public demo needs only `GOOGLE_API_KEY`. Leave `QDRANT_HOST` unset and the app indexes `demo_invoices/` into memory. Set the Qdrant variables when you want the shop's real collection.

Set these environment variables locally (or as Space secrets on Hugging Face):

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

Run the Gradio app against the shop's Qdrant collection:

```bash
uv run python app.py
```

Run the public demo locally, with synthetic bills and no Qdrant account:

```bash
python generate_demo_invoices.py
uv run python app.py
```

Unset `QDRANT_HOST` for that second command, or set `INVOICE_SOURCE=demo`. The app prints a banner: "Demo data, not the shop's bills." Buttons fill in a cheapest-vendor question, an atta price comparison, and the total for invoice RE-2026005.

## Hugging Face Spaces

Create a Space with the Gradio SDK and deploy this repo, including `demo_invoices/`. Set `GOOGLE_API_KEY` as a secret. Do not set `QDRANT_HOST`. On startup the Space indexes the synthetic bills into in-memory Qdrant.

The Space link is not listed yet. Add a "Try it" link at the top of this README once the Space is public, and use the same link on the profile README and the CV.

Real bills stay out of the repo. The `invoices/` folder is gitignored. The committed PDFs in `demo_invoices/` are generated fiction.

## Project Layout

```
spice-shop-invoice-agent/
├── app.py                       # Hugging Face Spaces / Gradio entrypoint
├── invoice_agent.py             # Retrieval tools and Gemini agent
├── vector_storage.py            # PDF extraction, chunking, embeddings, and upsert
├── generate_demo_invoices.py    # Writes the synthetic bills in demo_invoices/
├── demo_invoices/               # Fake supplier PDFs, safe to publish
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
