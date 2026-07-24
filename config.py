"""
config.py — Central configuration for DocuChat.

Every tunable setting in the whole project lives here, in ONE place. Values are
read from environment variables (loaded from a `.env` file if present) and fall
back to sensible defaults, so the project runs out-of-the-box yet stays easy to
customize.

Read this file first — it is the map of every knob in DocuChat.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# The folder this file lives in == the project root. We resolve paths relative to
# it so the project works no matter which directory you run commands from.
PROJECT_ROOT = Path(__file__).resolve().parent

# Load variables from a .env file (if one exists) into the environment. This is
# how your secret GROQ_API_KEY gets in without ever being written into the code.
load_dotenv(PROJECT_ROOT / ".env")


# --- small helpers so a typo in .env doesn't crash the app with a stack trace ---
def _get_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


# ============================================================================
# LLM (the "generate" half of RAG) — a free, Groq-hosted model
# ============================================================================
GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
# Default to a long-lived, free, open-weight model. See .env.example for how to
# change it if Groq ever retires a model.
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
LLM_TEMPERATURE: float = _get_float("LLM_TEMPERATURE", 0.0)
LLM_MAX_TOKENS: int = _get_int("LLM_MAX_TOKENS", 1024)
LLM_MAX_RETRIES: int = _get_int("LLM_MAX_RETRIES", 2)

# ============================================================================
# Embeddings (turns text into vectors) — local, free, no API key
# ============================================================================
EMBEDDING_MODEL: str = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)

# ============================================================================
# Vector database (Chroma, running in Docker)
# ============================================================================
CHROMA_HOST: str = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT: int = _get_int("CHROMA_PORT", 8000)
CHROMA_COLLECTION: str = os.getenv("CHROMA_COLLECTION", "docuchat")

# ============================================================================
# Chunking strategy (how documents get split before embedding)
# ============================================================================
CHUNK_SIZE: int = _get_int("CHUNK_SIZE", 1000)
CHUNK_OVERLAP: int = _get_int("CHUNK_OVERLAP", 150)

# ============================================================================
# Retrieval (how many chunks to fetch per question)
# ============================================================================
RETRIEVER_K: int = _get_int("RETRIEVER_K", 4)

# ============================================================================
# Data location (where your documents live)
# ============================================================================
DATA_DIR: Path = PROJECT_ROOT / os.getenv("DATA_DIR", "data")


class ConfigError(RuntimeError):
    """Raised when a required setting is missing or invalid."""


def require_groq_api_key() -> str:
    """Return the Groq API key, or raise a friendly error explaining how to get one."""
    if not GROQ_API_KEY:
        raise ConfigError(
            "GROQ_API_KEY is not set.\n"
            "1. Create a FREE key at https://console.groq.com/keys (no credit card).\n"
            "2. Copy .env.example to .env and paste the key after GROQ_API_KEY=.\n"
        )
    return GROQ_API_KEY
