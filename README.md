# 📄 DocuChat — Chat with any document

Turn any **PDF, research paper, legal contract, or textbook** into a conversation
that is **grounded entirely in its source**. Ask a question, get an answer drawn
*only* from your document — with the exact sources shown so you can verify it.

DocuChat is a complete, beginner-friendly **RAG** (Retrieval-Augmented Generation)
project built to be **100% free to run**:

- **LLM:** [Groq](https://console.groq.com) free tier (no credit card)
- **Embeddings:** local HuggingFace model — runs on your CPU, **no API key, no cost**
- **Vector database:** [Chroma](https://www.trychroma.com/), running locally in **Docker**
- **UI:** a simple [Streamlit](https://streamlit.io/) chat app

> 👉 **Want everything in one place?** Read **[GUIDE.md](GUIDE.md)** — a single,
> beginner-friendly document covering RAG basics, the free API-key setup, every
> step to install and run, how it works under the hood, and all the Git commands.
>
> New to the concepts only? **[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)**
> explains RAG, chunking, embeddings, retrieval, and grounding from scratch.

---

## 🎯 What you'll learn

This project is designed as a hands-on tutorial. By reading and running it you'll
understand:

| # | Learning goal | Where to see it |
|---|---------------|-----------------|
| 1 | **The full RAG pipeline:** index → retrieve → generate | [ingest.py](ingest.py) (index), [rag_chain.py](rag_chain.py) (retrieve + generate) |
| 2 | **Document chunking & embedding strategy** | [src/chunking.py](src/chunking.py), [src/embeddings.py](src/embeddings.py) |
| 3 | **LangChain document loaders & retrievers** | [src/loader.py](src/loader.py), [src/vectorstore.py](src/vectorstore.py) |
| 4 | **Grounding LLM answers in your data** | the prompt + chain in [rag_chain.py](rag_chain.py) |
| 5 | **Local vector DB deployment with Docker** | [docker-compose.yml](docker-compose.yml), [src/vectorstore.py](src/vectorstore.py) |

---

## 🧠 How it works (the 30-second version)

```
INDEXING  (run once, via `python ingest.py`)
┌──────────┐   ┌──────────┐   ┌────────────┐   ┌─────────────────┐
│  Load    │──▶│  Chunk   │──▶│  Embed     │──▶│  Store in Chroma │
│ PDF/TXT  │   │  (split) │   │ (→vectors) │   │  (Docker)        │
└──────────┘   └──────────┘   └────────────┘   └─────────────────┘

ANSWERING (every question, via `streamlit run app.py`)
┌──────────┐   ┌────────────┐   ┌────────────────────┐   ┌──────────────────┐
│ Question │──▶│  Embed +   │──▶│  Retrieve top-k    │──▶│  LLM answers      │
│          │   │  search    │   │  relevant chunks   │   │  using ONLY those │
└──────────┘   └────────────┘   └────────────────────┘   │  chunks + sources │
                                                          └──────────────────┘
```

A full, illustrated explanation is in [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

---

## ✅ Prerequisites

You need three free tools installed. (Full install instructions for each are in
[docs/SETUP.md](docs/SETUP.md) if you don't have them yet.)

1. **Python 3.10 or newer** — check with `python --version`
2. **Docker Desktop** (to run the vector database) — check with `docker --version`
3. **Git** (to clone the repo) — check with `git --version`

You'll also create a **free Groq API key** (covered in step 3 below).

---

## 🚀 Quick start

> Commands are shown for **Windows (PowerShell)** and **macOS/Linux**. Run them
> from a terminal, inside the project folder.

### 1. Clone the project

```bash
git clone https://github.com/umang-162/docuchat.git
cd docuchat
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> The install pulls in PyTorch (used by the local embedding model) and may take a
> few minutes. See [requirements.txt](requirements.txt) for a tip on getting a
> smaller CPU-only PyTorch build on Linux.

### 3. Get your FREE Groq API key and add it to `.env`

1. Go to **https://console.groq.com** and sign up (Google/GitHub login works — no credit card).
2. Open **https://console.groq.com/keys** → **Create API Key** → copy it (starts with `gsk_`).
3. Create your `.env` file from the template and paste the key in:

   **Windows (PowerShell):**
   ```powershell
   Copy-Item .env.example .env
   notepad .env      # paste your key after GROQ_API_KEY=
   ```
   **macOS / Linux:**
   ```bash
   cp .env.example .env
   nano .env         # paste your key after GROQ_API_KEY=
   ```

   It should look like: `GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx`

### 4. Start the vector database (Docker)

Make sure Docker Desktop is running, then:

```bash
docker compose up -d
```

This starts Chroma at `http://localhost:8000`. Check it with `docker compose ps`.

### 5. Index a document

A sample document ([data/sample.md](data/sample.md) — about the Apollo 11 mission)
is already included so you can test immediately:

```bash
python ingest.py
```

You'll see the four indexing steps run (load → chunk → embed → store).

### 6. Chat!

```bash
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. Try asking:

- *"Who were the three astronauts on Apollo 11?"*
- *"What were the names of the Command Module and the Lunar Module?"*
- *"How much lunar material did the crew bring back?"*

Each answer comes with a **📚 Sources** dropdown showing the exact chunks used.

---

## 📥 Using your own documents

1. Drop your files into the **`data/`** folder. Supported types: **`.pdf`, `.txt`, `.md`**.
2. Re-index:
   ```bash
   python ingest.py --reset      # --reset clears the old index first
   ```
3. Refresh the Streamlit app and start asking questions.

> The bundled `data/sample.md` is just for testing — delete it (and run
> `python ingest.py --reset`) once you add your own documents. Everything you put
> in `data/` is git-ignored (except the sample), so your own documents are never
> committed by accident.

---

## ⚙️ Configuration

Everything is configurable from your **`.env`** file (and documented in
[.env.example](.env.example)). The most useful knobs:

| Variable | Default | What it does |
|----------|---------|--------------|
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Which Groq model answers your questions |
| `CHUNK_SIZE` | `1000` | Characters per chunk |
| `CHUNK_OVERLAP` | `150` | Characters shared between neighbouring chunks |
| `RETRIEVER_K` | `4` | How many chunks to retrieve per question |
| `LLM_TEMPERATURE` | `0.0` | 0 = most factual; higher = more creative |

After changing `.env`, restart the app (and re-run `ingest.py --reset` if you
changed chunking or the embedding model).

---

## 🗂️ Project structure

```
docuchat/
├── app.py                # Streamlit chat UI  (retrieve + generate)
├── ingest.py             # indexing pipeline  (load → chunk → embed → store)
├── rag_chain.py          # the LCEL RAG chain (answer + sources)
├── config.py             # all settings in one place (reads .env)
├── requirements.txt      # pinned, verified-compatible dependencies
├── docker-compose.yml    # runs the Chroma vector database in Docker
├── .env.example          # template for your secrets/config (copy to .env)
├── data/                 # put your PDFs / TXT / MD here (sample.md included)
├── src/                  # the reusable building blocks (one file per step)
│   ├── loader.py         #   document loaders
│   ├── chunking.py       #   text splitting
│   ├── embeddings.py     #   local embedding model
│   ├── vectorstore.py    #   Chroma connection + search
│   └── llm.py            #   the Groq LLM
└── docs/
    ├── HOW_IT_WORKS.md   # the concepts, explained from scratch  ← start here
    ├── ARCHITECTURE.md   # how the files map to the pipeline
    └── SETUP.md          # detailed setup + prerequisite installs
```

---

## 🧯 Troubleshooting

| Symptom | Fix |
|---------|-----|
| `Could not connect to Chroma at localhost:8000` | Docker isn't running. Start Docker Desktop, then `docker compose up -d`. |
| `GROQ_API_KEY is not set` | You didn't create `.env` or didn't paste the key. See step 3. |
| `No chunks indexed yet` (in the app sidebar) | Run `python ingest.py` first. |
| `model ... has been decommissioned` / LLM call fails | Update `GROQ_MODEL` in `.env` to a current id from https://console.groq.com/docs/models |
| Rate-limit / 429 errors | The free tier is limited. Wait a minute, or switch to a lighter model. |
| `streamlit: command not found` | Activate your virtual environment first (step 2), or run `python -m streamlit run app.py`. |
| Import errors after pulling new code | Re-run `pip install -r requirements.txt`. |

More detailed help is in [docs/SETUP.md](docs/SETUP.md#troubleshooting).

---

## 🔐 A note on costs & keys

- **Groq** has a permanent free tier — no credit card required. You only need a key.
- **Embeddings run locally** on your machine, so they are always free and need no key.
- **Chroma** is open-source and runs in Docker on your machine — free.
- Your API key lives only in `.env`, which is **git-ignored**. Never commit it or
  paste it into the code. If you ever leak a key, revoke it at
  https://console.groq.com/keys and create a new one.

---

## 📜 License

[MIT](LICENSE) — free to use, learn from, and build on.
