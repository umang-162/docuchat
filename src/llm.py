"""
src/llm.py — the GENERATOR: a free, Groq-hosted Large Language Model.

Groq runs open-weight models (like Llama and gpt-oss) on very fast hardware and
offers a permanent free tier (no credit card). We talk to it through LangChain's
`ChatGroq` wrapper, which is API-compatible with the rest of the chain.

The API key is read from the GROQ_API_KEY environment variable (loaded from your
.env file). We pass it explicitly here for clarity.
"""
from __future__ import annotations

from langchain_groq import ChatGroq


def get_llm(
    model: str,
    api_key: str,
    temperature: float = 0.0,
    max_tokens: int = 1024,
    max_retries: int = 2,
) -> ChatGroq:
    """Create the chat model used to generate grounded answers."""
    return ChatGroq(
        model=model,
        api_key=api_key,
        # temperature 0 = the most factual, repeatable answers, which is what we
        # want when the answer must come straight from the document.
        temperature=temperature,
        max_tokens=max_tokens,
        # Auto-retry transient errors / free-tier rate limits a couple of times.
        max_retries=max_retries,
    )
