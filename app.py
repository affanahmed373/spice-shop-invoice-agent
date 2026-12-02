"""Gradio entrypoint for the Spice Shop Invoice Agent.

With no QDRANT_HOST, the app indexes demo_invoices/ into in-memory Qdrant at startup.
Set QDRANT_HOST (or INVOICE_SOURCE=cloud) to query the shop's Qdrant collection instead.
INVOICE_SOURCE=demo forces the synthetic bills even when QDRANT_HOST is set.
Set GOOGLE_API_KEY in the environment. There is no hosted demo.
"""

from __future__ import annotations

import os

import gradio as gr
from langchain_huggingface import HuggingFaceEmbeddings

from invoice_agent import InvoiceAgent
from vector_storage import EMBEDDING_MODEL_NAME, index_demo_invoices

EXAMPLES = (
    ("Cheapest vendor", "Which vendor has the cheapest unit price for PG Tips tea bags?"),
    ("Price comparison", "Compare atta prices across vendors."),
    ("Invoice total", "What is the total amount on invoice RE-2026005?"),
    ("March atta spend", "How much did we spend on atta in March?"),
)


def using_demo_index() -> bool:
    source = os.getenv("INVOICE_SOURCE", "").strip().lower()
    if source == "demo":
        return True
    if source == "cloud":
        return False
    return not os.getenv("QDRANT_HOST")


def build_demo_agent() -> InvoiceAgent:
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
    client, lines = index_demo_invoices(embeddings)
    return InvoiceAgent(client=client, embeddings=embeddings, lines=lines)


agent: InvoiceAgent | None = None
startup_error: str | None = None
demo_index = using_demo_index()

if demo_index:
    try:
        agent = build_demo_agent()
    except Exception as exc:
        startup_error = f"{type(exc).__name__}: {exc}"


def answer(question: str) -> str:
    if not question or not question.strip():
        return "Please enter a question about the invoices."
    if startup_error:
        return f"Demo invoices could not be indexed. {startup_error}"
    global agent
    if agent is None:
        agent = InvoiceAgent()
    return agent.ask(question)


def ask_example(question: str) -> tuple[str, str]:
    return question, answer(question)


with gr.Blocks(title="Spice Shop Invoice Agent") as demo:
    gr.Markdown("# Spice Shop Invoice Agent")
    if demo_index:
        gr.Markdown("**Demo data, not the shop's bills.**")
    else:
        gr.Markdown("Ask questions about invoices indexed in Qdrant.")
    if startup_error:
        gr.Markdown(f"Demo invoices could not be indexed. {startup_error}")
    question = gr.Textbox(label="Invoice question", placeholder="Which vendor has the cheaper price for atta?")
    with gr.Row():
        cheapest = gr.Button(EXAMPLES[0][0])
        compare = gr.Button(EXAMPLES[1][0])
        total = gr.Button(EXAMPLES[2][0])
        march = gr.Button(EXAMPLES[3][0])
    output = gr.Markdown(label="Answer")
    question.submit(answer, inputs=question, outputs=output)
    cheapest.click(lambda: ask_example(EXAMPLES[0][1]), outputs=[question, output])
    compare.click(lambda: ask_example(EXAMPLES[1][1]), outputs=[question, output])
    total.click(lambda: ask_example(EXAMPLES[2][1]), outputs=[question, output])
    march.click(lambda: ask_example(EXAMPLES[3][1]), outputs=[question, output])


if __name__ == "__main__":
    demo.launch()
