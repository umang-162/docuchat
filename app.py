"""
app.py — THE CHAT UI.  Run it with:

    streamlit run app.py

(Not `python app.py` — Streamlit apps must be launched through the `streamlit`
command, or you'll get a "missing ScriptRunContext" warning and no UI.)

This is the "retrieve + generate" half of RAG, wrapped in a chat interface. For
each question it: embeds the question, retrieves the most relevant chunks from
Chroma, asks the LLM to answer using ONLY those chunks, then shows the answer
along with its sources so you can verify it.
"""
from __future__ import annotations

import os

import streamlit as st

import config
from rag_chain import build_rag_chain
from src.embeddings import get_embeddings
from src.llm import get_llm
from src.vectorstore import (
    VectorStoreConnectionError,
    count_documents,
    get_vectorstore,
)

st.set_page_config(page_title="DocuChat", page_icon="📄", layout="centered")


@st.cache_resource(show_spinner="Warming up DocuChat (loading models + connecting to Chroma)…")
def get_chain_and_store():
    """Build the RAG chain once and reuse it across reruns.

    Streamlit re-runs this whole file on every interaction. `@st.cache_resource`
    makes sure the embedding model, Chroma connection and chain are created only
    once, not rebuilt on every keystroke.
    """
    api_key = config.require_groq_api_key()
    embeddings = get_embeddings(config.EMBEDDING_MODEL)
    vectorstore = get_vectorstore(
        embeddings, config.CHROMA_HOST, config.CHROMA_PORT, config.CHROMA_COLLECTION
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": config.RETRIEVER_K})
    llm = get_llm(
        config.GROQ_MODEL,
        api_key,
        config.LLM_TEMPERATURE,
        config.LLM_MAX_TOKENS,
        config.LLM_MAX_RETRIES,
    )
    chain = build_rag_chain(retriever, llm)
    return chain, vectorstore


def format_sources(docs) -> list[str]:
    """Turn retrieved chunks into nice markdown 'source' entries."""
    lines: list[str] = []
    for i, doc in enumerate(docs, start=1):
        source = os.path.basename(str(doc.metadata.get("source", "unknown")))
        page = doc.metadata.get("page")
        # PyPDFLoader pages are 0-indexed; show a human-friendly 1-based number.
        where = f" — page {page + 1}" if isinstance(page, int) else ""
        snippet = " ".join(doc.page_content.split())
        if len(snippet) > 240:
            snippet = snippet[:240] + "…"
        lines.append(f"**{i}. {source}{where}**\n\n> {snippet}")
    return lines


st.title("📄 DocuChat")
st.caption("Chat with your documents — every answer is grounded in your files, with sources.")

# --- Set everything up, turning errors into friendly guidance ---------------
try:
    chain, vectorstore = get_chain_and_store()
except config.ConfigError as exc:
    st.error(str(exc))
    st.stop()
except VectorStoreConnectionError as exc:
    st.error(str(exc))
    st.info("Start the vector database with `docker compose up -d`, then refresh this page.")
    st.stop()

# --- Sidebar: live status + current configuration ---------------------------
with st.sidebar:
    st.header("Status")
    chunk_count = count_documents(vectorstore)
    if chunk_count == 0:
        st.warning("No chunks indexed yet.\n\nRun `python ingest.py` first, then refresh.")
    elif chunk_count > 0:
        st.success(f"{chunk_count} chunks indexed — ready to chat.")
    else:
        st.info("Connected to Chroma.")

    st.header("Configuration")
    st.markdown(
        f"- **LLM:** `{config.GROQ_MODEL}`\n"
        f"- **Embeddings:** `{config.EMBEDDING_MODEL}`\n"
        f"- **Chunks per query (k):** {config.RETRIEVER_K}\n"
        f"- **Collection:** `{config.CHROMA_COLLECTION}`"
    )
    st.divider()
    if st.button("🧹 Clear chat history", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# --- Chat history (kept in session_state so reruns don't wipe it) -----------
if "messages" not in st.session_state:
    st.session_state.messages = []

# Replay the whole conversation on every rerun.
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("📚 Sources"):
                for line in msg["sources"]:
                    st.markdown(line)

# --- Handle a new question --------------------------------------------------
if prompt := st.chat_input("Ask a question about your documents…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        answer = None
        sources: list[str] = []
        with st.spinner("Searching your documents and thinking…"):
            try:
                result = chain.invoke({"question": prompt})
                answer = result["answer"]
                sources = format_sources(result["context"])
            except Exception as exc:  # noqa: BLE001 - show a helpful message instead of crashing
                error_text = str(exc)

        if answer is None:
            st.error(
                "The LLM call failed. Common causes:\n\n"
                "- **Model retired:** Groq occasionally decommissions models. "
                "Update `GROQ_MODEL` in your `.env` to a current one from "
                "https://console.groq.com/docs/models\n"
                "- **Bad API key:** check `GROQ_API_KEY` in your `.env`.\n"
                "- **Rate limit:** the free tier is limited — wait a minute and retry.\n\n"
                f"_Details: {error_text}_"
            )
            st.session_state.messages.append(
                {"role": "assistant", "content": "_(The request failed — see the error above.)_"}
            )
        else:
            st.markdown(answer)
            if sources:
                with st.expander("📚 Sources"):
                    for line in sources:
                        st.markdown(line)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": sources}
            )
