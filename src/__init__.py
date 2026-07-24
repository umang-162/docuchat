"""
DocuChat building blocks.

Each module here is one step of the RAG pipeline, kept small and focused so you
can read it in a minute:

    loader.py       -> load files into LangChain Documents      (index step 1)
    chunking.py     -> split Documents into chunks              (index step 2)
    embeddings.py   -> turn text into vectors (local, free)     (index step 3)
    vectorstore.py  -> store/search vectors in Chroma           (index step 4 + retrieve)
    llm.py          -> the Groq-hosted language model           (generate)

These are pure functions: they take their settings as arguments and return an
object. The "wiring" (reading config and connecting the pieces) happens in
config.py, ingest.py, rag_chain.py and app.py at the project root.
"""
