"""
src/chunking.py — INDEX STEP 2: CHUNKING (text splitting).

We can't feed a whole document to the model at once, and "the most relevant
chunk" only makes sense if chunks are small. So we split each Document into
overlapping pieces.

Two knobs control this:

    chunk_size     ~ how big each chunk is (in characters)
    chunk_overlap  ~ how much neighbouring chunks share, so a sentence isn't
                     cut in half and stripped of context at a boundary

We use RecursiveCharacterTextSplitter: instead of blindly cutting every N
characters, it tries to split on paragraph breaks first, then lines, then
sentences, then words — so chunks respect the natural structure of the text.
"""
from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(
    documents: list[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[Document]:
    """Split Documents into overlapping chunks, preserving their metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        # Records the character offset where each chunk started in its source
        # document, added to metadata as `start_index`. Handy for debugging and
        # for showing precise source locations.
        add_start_index=True,
    )
    # split_documents carries each source Document's metadata onto its chunks,
    # so every chunk still knows which file (and page) it came from.
    return splitter.split_documents(documents)
