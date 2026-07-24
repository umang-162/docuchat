# 📘 DocuChat — The Complete Guide (read this one file)

This single document explains **everything**: what RAG is, what you need, how to
get the free API key, how to install and run the project step by step, how it
works under the hood, and all the Git commands to push it to GitHub and clone it
on another PC.

If you read only one file, read this one. (The other docs — `README.md`,
`docs/HOW_IT_WORKS.md`, `docs/SETUP.md`, `docs/ARCHITECTURE.md` — are just deeper
dives into pieces of what's here.)

---

## Table of contents

1. [What is DocuChat?](#1-what-is-docuchat)
2. [RAG basics — the idea in plain English](#2-rag-basics--the-idea-in-plain-english)
3. [What you need before you start](#3-what-you-need-before-you-start)
4. [Getting your FREE API key (Groq)](#4-getting-your-free-api-key-groq)
5. [Step-by-step: install and run](#5-step-by-step-install-and-run)
6. [Using DocuChat (your own documents)](#6-using-docuchat-your-own-documents)
7. [How it actually works (the pipeline, file by file)](#7-how-it-actually-works-the-pipeline-file-by-file)
8. [Configuration reference (the `.env` knobs)](#8-configuration-reference-the-env-knobs)
9. [All the Git stuff (push to GitHub, clone elsewhere)](#9-all-the-git-stuff-push-to-github-clone-elsewhere)
10. [Troubleshooting](#10-troubleshooting)
11. [Glossary](#11-glossary)

---

## 1. What is DocuChat?

DocuChat lets you **chat with your own documents**. You give it a PDF (a research
paper, a contract, a textbook chapter…), and then you can ask questions in plain
English. It answers using **only** what's in your document, and it shows you the
exact passages it used — so you can trust and verify every answer.

It's built to be a **learning project** and to be **100% free to run**:

- **The LLM (the part that writes answers):** Groq's free tier (no credit card).
- **The embeddings (the part that "understands" text):** a small model that runs
  **locally on your computer** — no API key, no cost.
- **The vector database (the searchable memory):** Chroma, running locally in
  **Docker**.
- **The chat screen:** a simple web app made with Streamlit.

---

## 2. RAG basics — the idea in plain English

### The problem

A Large Language Model (LLM) like Llama or GPT is great at language, but:

1. It **doesn't know your private document** — your PDF wasn't in its training data.
2. It **hallucinates** — when it doesn't know something, it often invents a
   confident but wrong answer.

We want answers that come **only from your document**, with proof of where they
came from.

### The solution: RAG = Retrieval-Augmented Generation

RAG is a simple, powerful trick. Instead of asking the LLM to answer from memory,
we **first find** the most relevant passages in your document, then **hand those
passages to the LLM** and say *"answer using only this."*

Think of it like an **open-book exam**: the student (the LLM) is smart, but
instead of relying on memory, they look up the relevant page first and answer
from it.

RAG has **two phases**:

```
PHASE 1 — INDEXING  (done once, when you add documents)
   Your document  ──►  split into chunks  ──►  turn each chunk into a "vector"
   (a list of numbers that captures meaning)  ──►  store all vectors in a
   searchable database.

PHASE 2 — ANSWERING  (done every time you ask a question)
   Your question  ──►  turn it into a vector  ──►  find the chunks whose vectors
   are most similar (i.e. most relevant)  ──►  put those chunks + your question
   into a prompt  ──►  the LLM writes an answer grounded in those chunks.
```

### The five ideas this teaches you

1. **The full RAG pipeline:** index → retrieve → generate (the two phases above).
2. **Chunking & embeddings:** how documents get split and turned into numbers.
3. **Loaders & retrievers:** the LangChain tools that read files and fetch
   relevant chunks.
4. **Grounding:** forcing the LLM to answer only from your data.
5. **Local vector DB with Docker:** running the searchable database as a real,
   separate service on your machine.

A few key words (full list in the [Glossary](#11-glossary)):

- **Chunk** — a small piece of your document (a few hundred words).
- **Embedding / vector** — a list of numbers representing the *meaning* of text.
  Similar meanings → similar vectors.
- **Vector database** — storage that can instantly find the "closest" vectors.
- **Retriever** — the component that returns the chunks relevant to a question.
- **Grounding** — making the model answer only from the supplied passages.

---

## 3. What you need before you start

Three free tools, plus one free key. Install the tools first.

| Tool | Why | Check it's installed | Get it |
|------|-----|----------------------|--------|
| **Python 3.10+** | runs the app | `python --version` | <https://www.python.org/downloads/> (tick *"Add python.exe to PATH"* on Windows) |
| **Docker Desktop** | runs the vector database | `docker --version` | <https://www.docker.com/products/docker-desktop/> |
| **Git** | clone + push to GitHub | `git --version` | <https://git-scm.com/downloads> |

> **Important:** after installing Docker Desktop, **open it and wait until it says
> "Running."** Docker must be running before the database will start.

The fourth thing — a free **Groq API key** — is covered next.

---

## 4. Getting your FREE API key (Groq)

DocuChat needs exactly **one** key, and it's free with **no credit card**.

> **Why a key at all?** The part that *writes* the answers (the LLM) runs on
> Groq's servers, not your computer, because good LLMs are too big to run on a
> normal laptop. Groq gives this away for free up to generous limits. Everything
> else (understanding text, searching) runs locally and needs no key.

**Steps (about 1 minute):**

1. Go to **<https://console.groq.com>** and sign up. You can log in with Google or
   GitHub — no credit card asked.
2. Open **<https://console.groq.com/keys>**.
3. Click **Create API Key**, give it any name, and **copy** the value. It starts
   with `gsk_`. (You can't view it again later, so copy it now.)

You'll paste this key into a `.env` file in [step 5](#5-step-by-step-install-and-run).

> **Keep it secret.** The key is like a password. It goes only in your `.env`
> file, which is configured to **never** be uploaded to GitHub (see
> [section 9](#9-all-the-git-stuff-push-to-github-clone-elsewhere)). If you ever
> accidentally share it, revoke it at <https://console.groq.com/keys> and make a
> new one.

---

## 5. Step-by-step: install and run

Run these from a terminal, **inside the `docuchat` folder**. Each step shows the
**Windows (PowerShell)** version and the **macOS / Linux** version.

### Step 5.1 — Create a virtual environment

A "virtual environment" keeps this project's Python packages separate from the
rest of your system.

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
> If PowerShell says *"running scripts is disabled"*, run this once, then activate
> again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

When it's active your prompt shows `(.venv)`. To leave it later, type `deactivate`.

### Step 5.2 — Install the dependencies

```bash
pip install -r requirements.txt
```
This downloads LangChain, the Chroma client, Streamlit, and the local embedding
engine (PyTorch). It can take a **few minutes** the first time. That's normal.

### Step 5.3 — Create your `.env` file and paste your key

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
notepad .env
```
**macOS / Linux:**
```bash
cp .env.example .env
nano .env
```

In the file, find the line `GROQ_API_KEY=` and paste your key right after the `=`:

```
GROQ_API_KEY=gsk_your_real_key_here
```

No quotes, no spaces. Save and close. Everything else in the file already has good
defaults — you don't need to touch it.

### Step 5.4 — Start the vector database (Docker)

Make sure Docker Desktop is **running**, then:
```bash
docker compose up -d
```
This launches Chroma at `http://localhost:8000`. Confirm it's up:
```bash
docker compose ps
```
You should see `docuchat-chromadb` running on port 8000.

### Step 5.5 — Index a document

A sample document about the Apollo 11 mission (`data/sample.md`) is already
included so you can test right away:
```bash
python ingest.py
```
You'll watch the four indexing steps run:
```
[1/4] Loading documents ...
[2/4] Splitting into chunks ...
[3/4] Loading the local embedding model ...   <- first run downloads ~80 MB
[4/4] Connecting to Chroma ...
 Done! The 'docuchat' collection now holds N chunks.
```
The ~80 MB download happens **once**; afterwards it's cached and works offline.

### Step 5.6 — Start chatting

```bash
streamlit run app.py
```
Your browser opens at `http://localhost:8501`. Try:

- *"Who were the three astronauts on Apollo 11?"*
- *"What were the names of the Command Module and the Lunar Module?"*
- *"How much lunar material did the crew bring back?"*

Every answer has a **📚 Sources** dropdown showing the exact chunks used. 🎉

### The whole thing at a glance

```bash
# one-time setup
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # mac/linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                # then paste your gsk_ key into it

# every time you want to use it
docker compose up -d                # start the database (Docker must be running)
python ingest.py                    # index the documents in data/
streamlit run app.py                # open the chat
```

### Stopping / cleaning up

| Action | Command |
|--------|---------|
| Stop the chat app | press `Ctrl + C` in its terminal |
| Stop the database (keep the index) | `docker compose down` |
| Stop the database **and delete the index** | `docker compose down -v` |
| Leave the virtual environment | `deactivate` |

---

## 6. Using DocuChat (your own documents)

1. Put your files into the **`data/`** folder. Supported types: **`.pdf`, `.txt`,
   `.md`**.
2. Re-index so DocuChat learns them:
   ```bash
   python ingest.py --reset
   ```
   `--reset` wipes the old index first, so you start clean. (Without `--reset`,
   new documents are *added* to the existing index.)
3. Refresh the Streamlit page and ask away.

> The bundled `data/sample.md` is only for testing. Delete it once you add real
> documents, then run `python ingest.py --reset`.
>
> Anything you put in `data/` is **git-ignored** (except the sample), so your
> private documents are never uploaded to GitHub.

---

## 7. How it actually works (the pipeline, file by file)

Here's what each file does, in the order the data flows. Open them as you read —
they're short and heavily commented.

### Phase 1 — Indexing (`python ingest.py`)

```
data/*.pdf|txt|md
   │   (1) LOAD                       src/loader.py   → load_documents()
   ▼       open files, extract text + metadata (file name, page number)
list of Documents
   │   (2) CHUNK                      src/chunking.py → split_documents()
   ▼       split into ~1000-char overlapping pieces so retrieval is precise
list of chunks
   │   (3) EMBED                      src/embeddings.py → get_embeddings()
   ▼       turn each chunk into a 384-number vector (locally, free)
vectors
   │   (4) STORE                      src/vectorstore.py → get_vectorstore()
   ▼       save vectors + text + metadata into Chroma (the Docker database)
Chroma vector database
```

- **Loaders** (`src/loader.py`): `PyPDFLoader` reads PDFs (one piece per page),
  `TextLoader` reads `.txt`/`.md`. Each piece keeps **metadata** — which file and
  page it came from — which is how sources get shown later.
- **Chunking** (`src/chunking.py`): uses `RecursiveCharacterTextSplitter`, which
  tries to split on paragraphs, then lines, then sentences, so chunks respect the
  text's natural structure. Two knobs: `CHUNK_SIZE` (how big) and `CHUNK_OVERLAP`
  (how much neighbouring chunks share, so a sentence isn't cut in half).
- **Embeddings** (`src/embeddings.py`): the local `all-MiniLM-L6-v2` model turns
  text into vectors. Similar meanings → nearby vectors. **Free, on your CPU, no
  key.** (Rule: you must use the *same* embedding model to index and to query.)
- **Vector store** (`src/vectorstore.py`): connects to Chroma over HTTP and stores
  everything.

### Phase 2 — Answering (`streamlit run app.py`)

```
your question                         app.py
   │   embed the question + search Chroma for the top-k closest chunks
   ▼                                   src/vectorstore.py (the "retriever")
the most relevant chunks
   │   stuff them into a prompt that says "answer using ONLY this context"
   ▼                                   rag_chain.py
the LLM (Groq)                         src/llm.py
   │   writes an answer grounded in those chunks
   ▼
answer + the source chunks            app.py shows both (with a Sources dropdown)
```

- **Retriever**: `vectorstore.as_retriever(k=4)` — given a question, returns the 4
  most relevant chunks (`RETRIEVER_K` controls the number).
- **Grounding** (`rag_chain.py`): the prompt explicitly tells the model *"Answer
  using ONLY the context below. If it's not there, say you don't know. Do not use
  outside knowledge."* This is what keeps answers honest.
- **The chain** (`rag_chain.py`): wires retrieve → prompt → LLM together using
  LangChain's `|` (pipe) syntax, and is structured so it returns **both** the
  answer **and** the source chunks (so the UI can show sources).
- **The LLM** (`src/llm.py`): `ChatGroq` calls Groq's free API to generate the
  final wording.

### Where Docker fits in

The vector database isn't built into the Python script — it runs as a **separate
service in a Docker container**, exactly like a real production app. `docker
compose up -d` starts it (defined in `docker-compose.yml`); your Python code talks
to it at `localhost:8000`. This is learning goal #5 in action.

### Where everything is stored

- **Your documents** → `data/`
- **The vectors + chunk text** → inside Chroma, saved to `chroma-data/` on your
  disk (so the index survives restarts)
- **The embedding model file** → cached in your HuggingFace cache after the first
  download
- **Your secret key** → `.env` only

For an even deeper dive (including why the chain is structured the way it is), see
`docs/ARCHITECTURE.md` and `docs/HOW_IT_WORKS.md`.

---

## 8. Configuration reference (the `.env` knobs)

Everything is configured in your `.env` file (copied from `.env.example`). You
rarely need to change anything beyond the API key, but here's what each setting
does:

| Setting | Default | Meaning |
|---------|---------|---------|
| `GROQ_API_KEY` | *(none)* | **Required.** Your free Groq key (`gsk_...`). |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Which Groq model writes answers. If you get a "model decommissioned" error, pick a current id from <https://console.groq.com/docs/models>. |
| `LLM_TEMPERATURE` | `0.0` | 0 = most factual/repeatable (best for grounded Q&A); higher = more creative. |
| `LLM_MAX_TOKENS` | `1024` | Max length of a single answer. |
| `LLM_MAX_RETRIES` | `2` | Auto-retries if Groq rate-limits a request. |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | The local model that turns text into vectors. |
| `CHROMA_HOST` | `localhost` | Where the database is. |
| `CHROMA_PORT` | `8000` | Database port. |
| `CHROMA_COLLECTION` | `docuchat` | Name of the vector "table". |
| `CHUNK_SIZE` | `1000` | Characters per chunk. |
| `CHUNK_OVERLAP` | `150` | Characters shared between neighbouring chunks. |
| `RETRIEVER_K` | `4` | How many chunks to retrieve per question. |
| `DATA_DIR` | `data` | Folder that holds your documents. |

> If you change `CHUNK_SIZE`, `CHUNK_OVERLAP`, or `EMBEDDING_MODEL`, re-index with
> `python ingest.py --reset` so the stored vectors match the new settings.

> **About the model default:** the popular tutorial model `llama-3.3-70b-versatile`
> is scheduled to be retired on **2026-08-16**, so DocuChat defaults to the
> longer-lived `openai/gpt-oss-20b`. If you'd like higher quality and don't mind
> tighter free limits, try `openai/gpt-oss-120b`.

---

## 9. All the Git stuff (push to GitHub, clone elsewhere)

Git is how you save your project online (on GitHub) and copy it to other
computers. Here's everything you need.

### 9.1 — What is git-ignored (and why it's safe)

The project includes a `.gitignore` file that **prevents sensitive or bulky files
from ever being uploaded**:

- `.env` → your **API key** is never pushed. ✅
- everything in `data/` (except the bundled `sample.md`) → your **private
  documents** are never pushed. ✅
- `.venv/`, `__pycache__/`, `chroma-data/`, model caches → bulky generated files
  are skipped.

So you can push freely without leaking secrets. (Always double-check with
`git status` before your first push that `.env` is **not** listed.)

### 9.2 — First time: put the project on GitHub

1. Create an **empty** repository on GitHub (no README, no .gitignore) at
   <https://github.com/new>. Name it e.g. `docuchat`. Copy its URL.
2. In a terminal **inside the `docuchat` folder**:

```bash
git init                         # start tracking this folder with git
git add .                        # stage all files (gitignored ones are skipped)
git status                       # OPTIONAL: confirm .env is NOT listed
git commit -m "Initial commit: DocuChat RAG project"
git branch -M main               # name the main branch "main"
git remote add origin https://github.com/<your-username>/docuchat.git
git push -u origin main          # upload it
```

Refresh your GitHub page — your project is now online.

> GitHub may ask you to log in. Modern Git uses a browser login or a "personal
> access token" instead of your password. If prompted, follow the on-screen
> instructions, or set up the GitHub CLI (`gh auth login`).

### 9.3 — Saving changes later

Whenever you change something and want to save it to GitHub:

```bash
git add .
git commit -m "Describe what you changed"
git push
```

### 9.4 — Cloning and running on another PC

On the new computer (after installing Python, Docker, and Git from
[section 3](#3-what-you-need-before-you-start)):

```bash
git clone https://github.com/<your-username>/docuchat.git
cd docuchat
```

Then follow [section 5](#5-step-by-step-install-and-run) exactly:

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # mac/linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                # paste your gsk_ key (it wasn't uploaded!)
docker compose up -d
python ingest.py
streamlit run app.py
```

> Because `.env` is git-ignored, it is **not** in the clone — you must create it
> again from `.env.example` and paste your key. This is by design (your key stays
> private).

### 9.5 — Handy git commands

| Command | What it does |
|---------|--------------|
| `git status` | what's changed / what would be committed |
| `git add .` | stage all changes |
| `git commit -m "msg"` | save a snapshot locally |
| `git push` | upload commits to GitHub |
| `git pull` | download others' changes from GitHub |
| `git log --oneline` | see your commit history |

---

## 10. Troubleshooting

| Symptom | Cause & fix |
|---------|-------------|
| `Could not connect to Chroma at localhost:8000` | Docker isn't running. Open Docker Desktop, then `docker compose up -d`. |
| `GROQ_API_KEY is not set` | You didn't create `.env` or didn't paste the key. Redo [step 5.3](#step-53--create-your-env-file-and-paste-your-key). Make sure the file is named exactly `.env`. |
| App sidebar says **"No chunks indexed yet"** | Run `python ingest.py` first, then refresh the browser. |
| `model ... has been decommissioned` / LLM call fails | Groq retired the model. Set `GROQ_MODEL` in `.env` to a current id from <https://console.groq.com/docs/models>. |
| Rate-limit / `429` errors | Free-tier limit hit. Wait a minute, ask shorter questions, or use a lighter model. |
| `streamlit: command not found` | Activate the virtual environment first ([step 5.1](#step-51--create-a-virtual-environment)), or run `python -m streamlit run app.py`. |
| PowerShell won't activate the venv ("running scripts is disabled") | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate again. |
| Chroma "version mismatch" error | The `chromadb` version in `requirements.txt` must match the `chromadb/chroma:` tag in `docker-compose.yml` (both `1.5.9`). If you change one, change the other and run `docker compose up -d` again. |
| `pip install` is slow / huge | It's downloading PyTorch. Normal. On Linux you can install the smaller CPU build first — see the note at the top of `requirements.txt`. |
| Answers seem stale after I changed settings | Re-index: `python ingest.py --reset`. |

---

## 11. Glossary

- **RAG (Retrieval-Augmented Generation)** — find relevant text first, then let the
  LLM answer using it.
- **LLM (Large Language Model)** — the AI that understands and writes language
  (here, a free model served by Groq).
- **Indexing** — the one-time process of loading, chunking, embedding, and storing
  your documents.
- **Chunk** — a small slice of a document (a few hundred words).
- **Embedding / vector** — a list of numbers capturing a text's *meaning*; similar
  meanings sit close together.
- **Vector database** — storage optimised for finding the "nearest" vectors fast
  (here, **Chroma**).
- **Retriever** — the component that returns the chunks most relevant to a
  question.
- **Top-k** — how many chunks the retriever returns (default 4).
- **Grounding** — forcing the LLM to answer only from the retrieved chunks, and to
  say "I don't know" otherwise.
- **Embedding model** — the model that converts text to vectors (here, a local
  `all-MiniLM-L6-v2`).
- **LangChain** — the Python framework that connects loaders, splitters,
  retrievers, and the LLM into a pipeline.
- **Streamlit** — the library that turns a Python script into a web app (the chat
  screen).
- **Docker** — runs software (here, the Chroma database) in an isolated, ready-made
  container so you don't have to install it manually.
- **`.env`** — a private file holding your settings and secret key; never uploaded
  to GitHub.
- **Virtual environment (`.venv`)** — an isolated set of Python packages just for
  this project.

---

**You now know everything needed to run, use, understand, and publish DocuChat.**
Start with [section 5](#5-step-by-step-install-and-run) to get it running, then
read [section 7](#7-how-it-actually-works-the-pipeline-file-by-file) with the code
open to see how it all fits together.
