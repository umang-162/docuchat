# DocuChat — Architecture

This document maps the **concepts** (from [HOW_IT_WORKS.md](HOW_IT_WORKS.md)) onto
the **actual files** in this repo, and traces what happens on each run. Read it
with the code open beside you.

---

## The two flows

DocuChat has exactly two things it does. Keeping them separate is the key mental
model.

### Flow A — Indexing (offline, run once per document set)

Triggered by `python ingest.py`.

```
data/*.pdf|txt|md
      │
      ▼
┌──────────────────┐   load_documents()        [src/loader.py]
│  Document loader │──────────────────────────────────────────────┐
└──────────────────┘                                               │
      │ list[Document]                                             │
      ▼                                                            │
┌──────────────────┐   split_documents()       [src/chunking.py]  │
│  Text splitter   │                                               │
└──────────────────┘                                               │
      │ list[Document] (chunks, with metadata)                     │
      ▼                                                            │
┌──────────────────┐   get_embeddings()        [src/embeddings.py]│
│  Embedding model │  (local, CPU, free)                           │
└──────────────────┘                                               │
      │ vectors                                                    │
      ▼                                                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Chroma vector DB  (Docker container on :8000)                    │
│  get_vectorstore().add_documents()        [src/vectorstore.py]    │
└───────────────────────────────────────────────────────────────────┘
```

### Flow B — Answering (online, every question)

Triggered by `streamlit run app.py`, orchestrated by `rag_chain.py`.

```
user question  (typed in the Streamlit chat box)        [app.py]
      │
      ▼
┌──────────────────┐
│  Retriever       │  vectorstore.as_retriever(k=4)     [src/vectorstore.py]
│  (embed question │  → semantic search in Chroma
│   + nearest-k)   │
└──────────────────┘
      │ top-k relevant chunks (Document objects)
      ▼
┌──────────────────┐
│  Prompt template │  "answer using ONLY this context"  [rag_chain.py]
└──────────────────┘
      │ filled-in prompt
      ▼
┌──────────────────┐
│  LLM (Groq)      │  ChatGroq                           [src/llm.py]
└──────────────────┘
      │ answer text   + the original chunks (kept as sources)
      ▼
   Streamlit renders the answer and a "Sources" dropdown   [app.py]
```

---

## File-by-file

| File | Role | Key function(s) | Concept |
|------|------|-----------------|---------|
| [config.py](../config.py) | Reads `.env`, holds every setting | `require_groq_api_key()` | — |
| [src/loader.py](../src/loader.py) | Files → `Document` objects | `load_documents()` | Document loaders |
| [src/chunking.py](../src/chunking.py) | Documents → overlapping chunks | `split_documents()` | Chunking strategy |
| [src/embeddings.py](../src/embeddings.py) | Text → vectors (local, free) | `get_embeddings()` | Embeddings |
| [src/vectorstore.py](../src/vectorstore.py) | Connect to Chroma; store/search | `get_vectorstore()`, `reset_collection()` | Vector DB + retriever |
| [src/llm.py](../src/llm.py) | The Groq chat model | `get_llm()` | Generation |
| [rag_chain.py](../rag_chain.py) | Wires retrieve + generate (LCEL) | `build_rag_chain()` | Grounding + the RAG chain |
| [ingest.py](../ingest.py) | Runs the whole indexing flow | `main()` | Index pipeline |
| [app.py](../app.py) | Chat UI; runs the answering flow | — | Retrieve + generate |
| [docker-compose.yml](../docker-compose.yml) | Runs Chroma in Docker | — | Local vector DB deployment |

### Why `src/` modules are "pure"

Each file in `src/` is a small set of **pure functions** that take their settings
as arguments and return one object (a loader result, a splitter, an embedding
model, a vector store, an LLM). They don't read `config.py` or global state. This
makes them easy to read, test, and reuse.

The "wiring" — reading configuration and connecting the pieces — lives at the
project root in `config.py`, `ingest.py`, `rag_chain.py`, and `app.py`.

---

## The RAG chain in detail (`rag_chain.py`)

The trickiest piece of code is the chain that returns **both** the answer and the
sources. Here's why it's shaped the way it is.

A naïve chain looks like:

```python
chain = retriever | prompt | llm | StrOutputParser()
```

The problem: `StrOutputParser()` turns the LLM message into a plain string and
**throws away the retrieved Documents**. You'd have the answer but no sources.

The fix is structural — run the retriever in a *parallel branch* so the Document
list survives, then compute the answer as an additional key:

```python
RunnableParallel(
    context  = (lambda x: x["question"]) | retriever,   # branch 1: Documents
    question = (lambda x: x["question"]),               # branch 2: the question
).assign(
    answer = (                                          # add an "answer" key
        RunnablePassthrough.assign(context=lambda x: format_docs(x["context"]))
        | prompt | llm | StrOutputParser()              # string-parse only here
    )
)
```

The result is a dict: `{"question", "context": [Document, ...], "answer"}`. The UI
reads `answer` to display the reply and `context` to list the sources.

---

## Where the data lives

- **Your documents:** `data/` (you add files here).
- **The vectors + chunk text + metadata:** inside Chroma, persisted to the
  `./chroma-data/` folder on your machine (mapped from `/data` in the container).
  Deleting `chroma-data/` or running `docker compose down -v` wipes the index;
  just re-run `python ingest.py`.
- **The embedding model weights:** cached in your HuggingFace cache (usually
  `~/.cache/huggingface`) after the first download.
- **Your secrets:** `.env` only (git-ignored).

---

## How to extend it (ideas)

Once you understand the flow, these are natural next steps:

- **Stream the answer** token-by-token with `st.write_stream` instead of waiting
  for the whole response.
- **Add chat memory** so follow-up questions ("and who piloted it?") use earlier
  turns — add a history-aware retriever step before retrieval.
- **Show similarity scores** next to each source using
  `vectorstore.similarity_search_with_score(...)`.
- **Swap the embedding model** (e.g. a larger sentence-transformers model) — just
  change `EMBEDDING_MODEL` in `.env` and re-run `python ingest.py --reset`.
- **Swap the LLM** — change `GROQ_MODEL`, or point `src/llm.py` at a different
  LangChain chat provider entirely.
- **Add more file types** — extend `_LOADER_SPECS` in `src/loader.py` with another
  LangChain loader (e.g. for `.docx`).

---

See also: [HOW_IT_WORKS.md](HOW_IT_WORKS.md) (concepts) ·
[SETUP.md](SETUP.md) (install & run) · [README](../README.md) (overview).
