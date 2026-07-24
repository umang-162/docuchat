# How DocuChat Works — The Concepts Behind RAG

This document explains the *ideas* behind the project, in plain language. Read it
top to bottom and you will understand the five things this project is designed to
teach you. No prior knowledge is assumed.

If you just want to run the app, see the [README](../README.md). If you want to
understand *why* it works, you're in the right place.

---

## 1. The problem: LLMs don't know about *your* document

A Large Language Model (LLM) like Llama or GPT was trained on a huge slice of the
public internet. It is great at language, but it has two limits that matter here:

1. **It doesn't know your private document.** Your PDF, contract, or textbook
   chapter was almost certainly not in its training data.
2. **It "hallucinates."** When an LLM doesn't know something, it often makes up a
   confident-sounding but wrong answer.

We want answers that are **grounded** — based only on a document we give it, with
the ability to point back to *where* in the document the answer came from.

The technique that solves this is called **RAG: Retrieval-Augmented Generation.**

---

## 2. The big idea: RAG = Retrieval + Generation

RAG splits the job into two halves:

```
                       ┌─────────────────────────────────────────────┐
   INDEXING (once)     │  Document → Chunks → Embeddings → Vector DB   │
   ───────────────     └─────────────────────────────────────────────┘
                                          │
                                          ▼
                       ┌─────────────────────────────────────────────┐
   ANSWERING (every    │  Question → Embed → Retrieve top-k chunks →   │
   time you ask)       │  Stuff chunks into a prompt → LLM generates   │
   ───────────────     │  an answer grounded in those chunks           │
                       └─────────────────────────────────────────────┘
```

- **Retrieval** = "Find the few paragraphs in the document that are most relevant
  to the question." This is a *search* problem.
- **Generation** = "Given only those paragraphs, write a natural-language answer."
  This is the LLM's job.

The clever part: the LLM never sees the whole document. It only ever sees the
handful of relevant chunks we *retrieved* for the current question. That keeps it
cheap, fast, and grounded.

This maps directly to **Learning Goal #1: the full RAG pipeline, index → retrieve
→ generate.**

---

## 3. Step 1 of indexing: Document loaders

A computer can't reason about a `.pdf` file directly — it's a binary format. A
**document loader** is a small piece of code that opens a file and extracts its
text (plus useful metadata like the file name and page number).

LangChain ships dozens of loaders (`PyPDFLoader` for PDFs, `TextLoader` for `.txt`,
and many more). Each loader returns a list of **`Document`** objects. A `Document`
is just:

```
Document(
    page_content="the actual text...",
    metadata={"source": "apollo.pdf", "page": 3}
)
```

The metadata is gold: it's what lets DocuChat later tell you *"this answer came
from page 3 of apollo.pdf."*

This is part of **Learning Goal #3: LangChain document loaders and retrievers.**

---

## 4. Step 2 of indexing: Chunking (splitting)

A single PDF page can be thousands of words. We can't (and shouldn't) feed a whole
document to the LLM at once. So we **chunk** it: split the text into smaller pieces,
typically a few hundred words each.

### Why chunk at all?

- **Precision of retrieval.** If a chunk is the whole document, "the most relevant
  chunk" is meaningless. Smaller chunks let us pinpoint the exact passage.
- **LLM context limits.** The model can only read so much text at once. Small,
  relevant chunks leave room for a good answer.

### The two knobs: `chunk_size` and `chunk_overlap`

- **`chunk_size`** — roughly how big each chunk is (we measure in characters here).
  Too big → imprecise retrieval. Too small → chunks lose context and meaning.
- **`chunk_overlap`** — how much text neighbouring chunks share. Overlap prevents a
  sentence from being awkwardly cut in half at a chunk boundary and losing meaning.

```
Full text:  [........................................................]
chunk_size = 1000, chunk_overlap = 150

Chunk 1:    [.................1000.................]
Chunk 2:                          [overlap][.................1000.................]
                                  └─ 150 chars repeated so context isn't lost
```

### Why `RecursiveCharacterTextSplitter`?

The naive approach — "cut every 1000 characters" — would slice through the middle
of words and sentences. The **recursive** splitter is smarter: it tries to split on
paragraph breaks first (`\n\n`), then line breaks (`\n`), then sentences, then words
— only falling back to a hard character cut as a last resort. The result is chunks
that respect the natural structure of the text.

This is **Learning Goal #2: document chunking and embedding strategy** (the chunking
half).

---

## 5. Step 3 of indexing: Embeddings

Here's the magic that makes semantic search possible.

An **embedding** is a list of numbers (a *vector*, e.g. 384 numbers) that captures
the *meaning* of a piece of text. The key property:

> Texts with **similar meaning** get **similar vectors** — they sit close together
> in this high-dimensional "meaning space."

So "the rocket lifted off" and "the spacecraft launched" land near each other, even
though they share almost no words. That's why this beats old-fashioned keyword
search: it matches *meaning*, not exact words.

DocuChat uses a free, local model called **`all-MiniLM-L6-v2`** (from the
`sentence-transformers` family). "Local" means it runs on your own computer with no
API key and no cost — it downloads once (~80 MB) and then works offline.

We embed **every chunk** during indexing, and we embed **the question** at query
time. Then retrieval is just: "which chunk vectors are closest to the question
vector?"

This is the embedding half of **Learning Goal #2.**

> ⚠️ **Important rule:** you must use the *same* embedding model for indexing and for
> querying. Vectors from different models aren't comparable. If you ever change the
> embedding model, you must re-index your documents.

---

## 6. Step 4 of indexing: The vector database (Chroma)

We now have a vector for every chunk. We need somewhere to store them and a fast way
to ask *"give me the chunks whose vectors are closest to this query vector."* That's
exactly what a **vector database** does.

DocuChat uses **Chroma**, an open-source vector database. We run it as a **Docker
container** — a self-contained, isolated mini-server on your machine. The container:

- listens on `http://localhost:8000`,
- stores the vectors (and the original chunk text + metadata) on disk,
- answers "nearest-vector" search queries in milliseconds.

Running it in Docker is a realistic, production-like setup: in the real world your
vector DB is a separate service, not something baked into your script. Our Python
code connects to it over the network, just as a real app would.

This is **Learning Goal #5: local vector DB deployment with Docker.**

> **How "closeness" is measured.** Most vector DBs (including Chroma by default) use
> *cosine similarity* — the angle between two vectors. Small angle = similar meaning.
> You don't have to compute this yourself; Chroma does it for you.

---

## 7. Answering: Retrieval

Indexing is done once. Now, every time you ask a question, the **retriever** kicks in:

1. Embed the question with the *same* embedding model.
2. Ask Chroma for the **top-k** most similar chunks (e.g. k = 4).
3. Return those chunks (with their metadata).

In LangChain, any vector store can be turned into a `retriever` object with a single
call (`vectorstore.as_retriever(...)`). A **retriever** is just a standard interface
that means "give me the relevant documents for this query." This is the retriever
half of **Learning Goal #3.**

---

## 8. Answering: Generation (and grounding)

Now we hand the retrieved chunks to the LLM. The secret is in the **prompt** — the
instructions we wrap around the question. It looks roughly like this:

```
You are a helpful assistant. Answer the QUESTION using ONLY the CONTEXT below.
If the answer is not in the context, say "I don't know based on this document."
Do not use outside knowledge.

CONTEXT:
{the retrieved chunks go here}

QUESTION:
{the user's question}
```

Two things make the answer **grounded**:

1. We **inject the retrieved chunks** into the prompt, so the model has the real
   source text in front of it.
2. We **instruct it to only use that context** and to admit when it doesn't know.

This dramatically reduces hallucination. And because every chunk carries metadata,
DocuChat can show you the exact sources under each answer — so you can verify it
yourself. This is **Learning Goal #4: grounding LLM answers in your data.**

> Grounding is not a 100% guarantee — LLMs can still slip. That's *why* we show
> sources: so a human can check. "Trust, but verify."

---

## 9. Putting it together: LCEL (how the chain is wired)

LangChain lets you connect these steps into a single **chain** using the LangChain
Expression Language (LCEL) and the `|` (pipe) operator. Conceptually:

```
question
   │
   ├──► retriever ──► relevant chunks ──┐
   │                                    ├──► prompt ──► LLM ──► answer
   └────────────────────────────────────┘
                                         (and we also pass the chunks through
                                          so we can display them as sources)
```

You'll see this implemented in [`rag_chain.py`](../rag_chain.py). Don't worry if the
`|` syntax looks strange at first — read it left to right as "take this, then feed it
into that."

---

## 10. The two commands that run the two halves

Everything above reduces to two scripts:

| Script              | Which half of RAG     | What it does                                        |
| ------------------- | --------------------- | --------------------------------------------------- |
| `python ingest.py`  | **Indexing** (once)   | load → chunk → embed → store in Chroma              |
| `streamlit run app.py` | **Retrieve + Generate** (every question) | embed question → retrieve → prompt → LLM → grounded answer |

That's the whole project. Once these concepts click, you understand RAG.

---

## Glossary (quick reference)

- **RAG** — Retrieval-Augmented Generation. Fetch relevant text, then let the LLM
  answer using it.
- **Chunk** — a small piece of a document (a few hundred words).
- **Embedding** — a list of numbers representing the *meaning* of text.
- **Vector / vector space** — the multi-dimensional "meaning space" embeddings live in.
- **Vector database** — a store optimised for nearest-vector search (here: Chroma).
- **Retriever** — the component that returns the chunks relevant to a query.
- **Grounding** — forcing the LLM to answer only from supplied source text.
- **Top-k** — the number of chunks the retriever returns (e.g. k = 4).
- **LCEL** — LangChain Expression Language, the `|`-based way to wire steps together.
- **LLM** — Large Language Model (here: a free Llama model served by Groq).
- **Embedding model** — the model that turns text into vectors (here: a local
  `all-MiniLM-L6-v2`).

Next: read [ARCHITECTURE.md](ARCHITECTURE.md) to see how these concepts map onto the
actual files in this repo.
