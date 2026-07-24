"""
src/loader.py — INDEX STEP 1: DOCUMENT LOADERS.

A computer can't reason about a .pdf file directly — it's a binary format. A
"document loader" opens a file and extracts its text plus useful metadata (the
file name, and for PDFs the page number). LangChain ships a loader for almost
every file type; we use three:

    PyPDFLoader  -> .pdf   (one Document per page, with a `page` in metadata)
    TextLoader   -> .txt   (one Document per file)
    TextLoader   -> .md    (one Document per file)

Each loader returns LangChain `Document` objects:

    Document(page_content="the text...", metadata={"source": "file.pdf", "page": 2})

That metadata is what later lets DocuChat tell you exactly where an answer came
from.
"""
from __future__ import annotations

from pathlib import Path

from langchain_community.document_loaders import (
    DirectoryLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document

# (human label, glob pattern, loader class, extra kwargs for that loader).
# DirectoryLoader needs an explicit `loader_cls`; otherwise it defaults to the
# heavy "unstructured" loader. We keep it lean by naming the loader per type.
_LOADER_SPECS = [
    ("PDF", "**/*.pdf", PyPDFLoader, {}),
    ("text", "**/*.txt", TextLoader, {"encoding": "utf-8"}),
    ("markdown", "**/*.md", TextLoader, {"encoding": "utf-8"}),
]


def load_documents(data_dir: str | Path) -> list[Document]:
    """Load every supported file in `data_dir` into a list of Documents."""
    data_path = Path(data_dir)
    if not data_path.exists():
        raise FileNotFoundError(
            f"Data folder not found: {data_path}\n"
            "Create it and drop some PDF/TXT/MD files inside."
        )

    documents: list[Document] = []
    for label, pattern, loader_cls, loader_kwargs in _LOADER_SPECS:
        loader = DirectoryLoader(
            str(data_path),
            glob=pattern,
            loader_cls=loader_cls,
            loader_kwargs=loader_kwargs,
        )
        loaded = loader.load()
        if loaded:
            print(f"  - {len(loaded)} {label} section(s)")
        documents.extend(loaded)

    return documents
