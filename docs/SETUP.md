# DocuChat — Detailed Setup Guide

This is the step-by-step guide for someone starting from a fresh computer. If you
already have Python, Docker and Git, the [README Quick Start](../README.md#-quick-start)
is faster. This guide assumes nothing.

---

## 0. What you're about to install

| Tool | Why DocuChat needs it | Cost |
|------|-----------------------|------|
| **Python 3.10+** | Runs the app and the indexing script | Free |
| **Docker Desktop** | Runs the Chroma vector database as a local service | Free |
| **Git** | Clones the project (and lets you push it to GitHub) | Free |
| **A Groq API key** | The free cloud LLM that writes the answers | Free, no card |

Embeddings run **locally** on your CPU, so there is **no second API key** and no
embedding cost.

---

## 1. Install the prerequisites

### Python 3.10 or newer

- **Windows:** download from <https://www.python.org/downloads/> and run the
  installer. **Important:** tick **“Add python.exe to PATH”** on the first screen.
- **macOS:** `brew install python` (or download from python.org).
- **Linux (Debian/Ubuntu):** `sudo apt update && sudo apt install python3 python3-venv python3-pip`

Verify:
```bash
python --version      # Windows
python3 --version     # macOS/Linux
```
You should see `Python 3.10.x` or higher (3.10–3.14 are supported).

### Docker Desktop

- Download from <https://www.docker.com/products/docker-desktop/> and install.
- **Launch Docker Desktop and wait until it says “Running.”** Docker must be
  running before you start the database.

Verify:
```bash
docker --version
docker compose version
```

> On Windows, Docker Desktop uses the WSL 2 backend. If the installer asks to
> install/enable WSL 2, accept it and reboot if prompted.

### Git

- **Windows:** <https://git-scm.com/download/win>
- **macOS:** `brew install git` (or it ships with the Xcode command-line tools)
- **Linux:** `sudo apt install git`

Verify:
```bash
git --version
```

---

## 2. Get the project

```bash
git clone <your-repo-url> docuchat
cd docuchat
```

(If you downloaded a ZIP instead, unzip it and `cd` into the folder.)

---

## 3. Create a virtual environment

A virtual environment keeps DocuChat's packages separate from the rest of your
system. Create and activate it:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
> If PowerShell blocks the activation script with an “execution policy” error, run
> this once, then activate again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

When active, your prompt shows `(.venv)`. To leave it later, type `deactivate`.

---

## 4. Install the Python dependencies

```bash
pip install -r requirements.txt
```

This downloads LangChain, Chroma's client, Streamlit, and the embedding stack
(including PyTorch). It can take a few minutes the first time.

> **Optional — smaller install on Linux:** the default PyTorch wheel on Linux is a
> multi-GB GPU build. If you only have a CPU, install the lean CPU build first:
> ```bash
> pip install torch --index-url https://download.pytorch.org/whl/cpu
> pip install -r requirements.txt
> ```
> On Windows and macOS the default PyTorch wheel is already CPU-only, so you can
> skip this.

---

## 5. Create your `.env` file and add the Groq key

### 5a. Get a free Groq API key

1. Open <https://console.groq.com> and sign up (you can log in with Google or
   GitHub). **No credit card is required.**
2. Go to <https://console.groq.com/keys>.
3. Click **Create API Key**, give it any name, and **copy** the value. It starts
   with `gsk_`. (You won't be able to see it again, so copy it now.)

### 5b. Put the key in `.env`

Copy the template:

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

Find the line `GROQ_API_KEY=` and paste your key right after the `=`:

```
GROQ_API_KEY=gsk_your_real_key_here
```

Save and close. **Do not** add quotes or spaces. The `.env` file is git-ignored,
so your key stays private.

---

## 6. Start the vector database

With Docker Desktop running:

```bash
docker compose up -d
```

- `up` starts the Chroma container; `-d` runs it in the background.
- Confirm it's healthy:
  ```bash
  docker compose ps
  ```
  You should see the `docuchat-chromadb` service `running` on port `8000`.
- Optional sanity check in your browser: open <http://localhost:8000/api/v2/heartbeat>
  — you should get a small JSON response.

---

## 7. Index the sample document

```bash
python ingest.py
```

You'll see the pipeline run:
```
[1/4] Loading documents from: .../data
[2/4] Splitting into chunks ...
[3/4] Loading the local embedding model ...   <- first run downloads ~80 MB
[4/4] Connecting to Chroma ...
 Done! The 'docuchat' collection now holds N chunks.
```

The first run downloads the embedding model (~80 MB). Later runs are instant and
work offline.

---

## 8. Run the chat app

```bash
streamlit run app.py
```

Streamlit prints a local URL (usually <http://localhost:8501>) and opens your
browser. Ask a question in the box at the bottom. Done! 🎉

---

## Stopping and cleaning up

| Action | Command |
|--------|---------|
| Stop the Streamlit app | Press `Ctrl + C` in its terminal |
| Stop the database (keep data) | `docker compose down` |
| Stop the database **and delete all indexed vectors** | `docker compose down -v` |
| Leave the virtual environment | `deactivate` |
| Re-index after adding/removing docs | `python ingest.py --reset` |

---

## Troubleshooting

### “Could not connect to Chroma at localhost:8000”
Docker isn't running or the container isn't up.
- Make sure Docker Desktop says **Running**.
- Run `docker compose up -d`, then `docker compose ps` to confirm.
- If port 8000 is taken by something else, change `CHROMA_PORT` in `.env` **and**
  the `ports:` mapping in `docker-compose.yml` to the same new value.

### “GROQ_API_KEY is not set”
You haven't created `.env`, or the key line is empty. Redo step 5. Make sure the
file is named exactly `.env` (not `.env.txt`).

### The app says “No chunks indexed yet”
Run `python ingest.py` (step 7) before chatting, then refresh the browser.

### LLM call fails / “model has been decommissioned”
Groq occasionally retires models. Open <https://console.groq.com/docs/models>,
pick a current model id, and set `GROQ_MODEL=` to it in `.env`. Restart the app.

### Rate-limit (HTTP 429) errors
The free tier has per-minute and per-day limits. Wait a minute and retry, ask
shorter questions, or switch `GROQ_MODEL` to a lighter model (e.g.
`openai/gpt-oss-20b`).

### `streamlit: command not found`
Your virtual environment isn't active. Re-activate it (step 3), or run it via
Python: `python -m streamlit run app.py`.

### Client/server version mismatch from Chroma
The `chromadb` version in `requirements.txt` and the `chromadb/chroma:` tag in
`docker-compose.yml` must match (both `1.5.9` here). If you change one, change the
other, then `docker compose up -d` again.

### PowerShell won't activate the venv (“running scripts is disabled”)
Run once: `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`,
then activate again.

### Re-index from scratch
If results look stale or you changed `CHUNK_SIZE`/`EMBEDDING_MODEL`:
```bash
python ingest.py --reset
```

---

Next: see [ARCHITECTURE.md](ARCHITECTURE.md) to understand how the files fit
together, or [HOW_IT_WORKS.md](HOW_IT_WORKS.md) for the concepts.
