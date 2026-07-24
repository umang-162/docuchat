"""
src/embeddings.py — INDEX STEP 3: EMBEDDINGS (text -> vectors).

An "embedding" is a list of numbers that captures the *meaning* of a piece of
text. Texts with similar meaning get vectors that sit close together, which is
what makes semantic search possible (matching meaning, not just keywords).

We use a free, local model: `all-MiniLM-L6-v2` from the sentence-transformers
family. "Local" means it runs on your own CPU — no API key, no cost. It
downloads once (~80 MB) and then works offline. Each embedding is 384 numbers.

IMPORTANT: you must use the *same* embedding model when indexing and when
querying. Vectors from different models aren't comparable.
"""
from __future__ import annotations

from langchain_huggingface import HuggingFaceEmbeddings


def get_embeddings(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
) -> HuggingFaceEmbeddings:
    """Create the local embedding model (CPU, no API key)."""
    return HuggingFaceEmbeddings(
        model_name=model_name,
        # Force CPU so it runs anywhere, even without a GPU.
        model_kwargs={"device": "cpu"},
        # Normalize vectors so dot-product == cosine similarity, which is what
        # Chroma uses to measure "closeness" between meanings.
        encode_kwargs={"normalize_embeddings": True},
    )
