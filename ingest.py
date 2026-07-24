"""
ingest.py — THE INDEXING PIPELINE.  Run this once per set of documents:

    python ingest.py            # add the documents in data/ to the index
    python ingest.py --reset    # wipe the collection first, then re-index

It performs the four "index" steps of RAG, in order:

    [1/4] LOAD    files in data/  -> Documents          (src/loader.py)
    [2/4] CHUNK   Documents       -> overlapping chunks  (src/chunking.py)
    [3/4] EMBED   chunks          -> vectors             (src/embeddings.py)
    [4/4] STORE   vectors         -> Chroma vector DB     (src/vectorstore.py)

The embedding step runs locally on your CPU (no API calls, no cost), so indexing
never touches your Groq rate limit.
"""
from __future__ import annotations

import argparse
import sys

import config
from src.chunking import split_documents
from src.embeddings import get_embeddings
from src.loader import load_documents
from src.vectorstore import (
    VectorStoreConnectionError,
    count_documents,
    get_vectorstore,
    reset_collection,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Index documents into Chroma for DocuChat.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete the existing collection before indexing (start fresh).",
    )
    args = parser.parse_args()

    print("=" * 64)
    print(" DocuChat — indexing pipeline")
    print("=" * 64)

    # --- [1/4] LOAD ---------------------------------------------------------
    print(f"\n[1/4] Loading documents from: {config.DATA_DIR}")
    try:
        documents = load_documents(config.DATA_DIR)
    except FileNotFoundError as exc:
        print(f"  ERROR: {exc}")
        sys.exit(1)

    if not documents:
        print("  No documents found.")
        print("  Put PDF / TXT / MD files in the data/ folder and run this again.")
        sys.exit(1)
    print(f"  -> {len(documents)} document section(s) loaded.")

    # --- [2/4] CHUNK --------------------------------------------------------
    print(f"\n[2/4] Splitting into chunks (size={config.CHUNK_SIZE}, overlap={config.CHUNK_OVERLAP})")
    chunks = split_documents(documents, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
    print(f"  -> {len(chunks)} chunks created.")

    # --- [3/4] EMBED --------------------------------------------------------
    print(f"\n[3/4] Loading the local embedding model: {config.EMBEDDING_MODEL}")
    print("  (the first run downloads ~80 MB, then it's cached and works offline)")
    embeddings = get_embeddings(config.EMBEDDING_MODEL)

    # --- [4/4] STORE --------------------------------------------------------
    print(f"\n[4/4] Connecting to Chroma at {config.CHROMA_HOST}:{config.CHROMA_PORT}")
    try:
        if args.reset:
            print(f"  --reset: clearing existing collection '{config.CHROMA_COLLECTION}'")
            reset_collection(config.CHROMA_HOST, config.CHROMA_PORT, config.CHROMA_COLLECTION)
        vectorstore = get_vectorstore(
            embeddings, config.CHROMA_HOST, config.CHROMA_PORT, config.CHROMA_COLLECTION
        )
    except VectorStoreConnectionError as exc:
        print(f"\n  ERROR: {exc}")
        sys.exit(1)

    print("  Embedding and storing chunks (runs the local model)...")
    # add_documents embeds each chunk and writes the vector + text + metadata to
    # Chroma. LangChain batches large inputs for us automatically.
    vectorstore.add_documents(chunks)

    total = count_documents(vectorstore)
    print("\n" + "=" * 64)
    if total >= 0:
        print(f" Done! The '{config.CHROMA_COLLECTION}' collection now holds {total} chunks.")
    else:
        print(" Done! Chunks have been indexed.")
    print(" Next:  streamlit run app.py")
    print("=" * 64)


if __name__ == "__main__":
    main()
