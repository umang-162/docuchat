"""
src/vectorstore.py — INDEX STEP 4 + RETRIEVAL: the VECTOR DATABASE (Chroma).

A vector database stores the chunk vectors and answers "which stored vectors are
closest to this query vector?" in milliseconds. We run Chroma as a Docker
container (a separate local service), exactly as a real app would.

Our Python code talks to it over HTTP via `chromadb.HttpClient`, and LangChain's
`Chroma` class wraps that connection so we can add documents and search them with
one-line calls.

⚠️ VERSION LOCK: Chroma 1.x locks the Python client and the server image to the
same version. The `chromadb` package in requirements.txt MUST match the
`chromadb/chroma:<tag>` image in docker-compose.yml (both are 1.5.9 here).
"""
from __future__ import annotations

import chromadb
from chromadb.config import DEFAULT_DATABASE, DEFAULT_TENANT
from langchain_chroma import Chroma


class VectorStoreConnectionError(RuntimeError):
    """Raised when we can't reach the Chroma server (usually: Docker isn't running)."""


def get_chroma_client(host: str = "localhost", port: int = 8000):
    """Connect to the running Chroma Docker container and verify it responds."""
    try:
        client = chromadb.HttpClient(
            host=host,
            port=port,
            ssl=False,
            tenant=DEFAULT_TENANT,      # "default_tenant", auto-created by the server
            database=DEFAULT_DATABASE,  # "default_database", auto-created by the server
        )
        # heartbeat() raises if the server is unreachable OR if the client and
        # server versions don't match — a fast, clear failure instead of a
        # confusing one later.
        client.heartbeat()
    except Exception as exc:  # noqa: BLE001 - we re-raise as a friendly error
        raise VectorStoreConnectionError(
            f"Could not connect to Chroma at {host}:{port}.\n"
            "Is the Docker container running?  Start it with:\n"
            "    docker compose up -d\n"
            f"(underlying error: {exc})"
        ) from exc
    return client


def get_vectorstore(
    embeddings,
    host: str = "localhost",
    port: int = 8000,
    collection_name: str = "docuchat",
) -> Chroma:
    """Return a LangChain Chroma vector store backed by the Docker server.

    A "collection" is like a table: a named bucket of vectors. It's created
    automatically the first time we use it.
    """
    client = get_chroma_client(host, port)
    return Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=embeddings,
        # NOTE: do NOT pass persist_directory when using a client — persistence
        # is handled server-side by the container's /data volume.
    )


def reset_collection(host: str, port: int, collection_name: str) -> None:
    """Delete a collection so indexing can start from a clean slate."""
    client = get_chroma_client(host, port)
    try:
        client.delete_collection(collection_name)
    except Exception:  # noqa: BLE001 - collection may simply not exist yet
        pass


def count_documents(vectorstore: Chroma) -> int:
    """How many chunks are currently stored (returns -1 if it can't be read)."""
    try:
        return vectorstore._collection.count()  # noqa: SLF001 - peek at the chunk count
    except Exception:  # noqa: BLE001
        return -1
