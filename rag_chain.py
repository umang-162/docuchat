"""
rag_chain.py — wires RETRIEVE + GENERATE into a single chain (LCEL).

This is the heart of RAG. Given a question, the chain:

    1. RETRIEVES the most relevant chunks from Chroma (semantic search).
    2. STUFFS those chunks into a prompt that tells the model to answer using
       ONLY that context (this is what "grounds" the answer).
    3. GENERATES the answer with the LLM.

It returns BOTH the answer text AND the source chunks, so the UI can show you
exactly where the answer came from.

LCEL (LangChain Expression Language) uses the `|` operator to pipe one step into
the next. Read it left to right as "take this, then feed it into that."

Why the slightly fancy structure? A plain `... | llm | StrOutputParser()` chain
would throw away the retrieved Documents and leave us with only a string. To
keep the sources, we run the retriever in a parallel branch so the Document list
survives under the "context" key, and confine the string-parsing to the inner
answer sub-chain.
"""
from __future__ import annotations

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough

# The instructions wrapped around every question. This prompt is what turns a
# general chatbot into a grounded, document-only assistant.
SYSTEM_PROMPT = (
    "You are DocuChat, a careful assistant that answers questions about the "
    "user's documents.\n"
    "Answer the QUESTION using ONLY the CONTEXT below.\n"
    "- If the answer is not in the context, reply exactly: "
    '"I could not find that in the document."\n'
    "- Do not use outside knowledge and do not guess.\n"
    "- Be concise, and quote the document when it helps.\n\n"
    "CONTEXT:\n{context}"
)

PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", "{question}"),
    ]
)


def _format_docs(docs: list[Document]) -> str:
    """Join retrieved chunks into one block of text for the prompt."""
    return "\n\n".join(d.page_content for d in docs)


def build_rag_chain(retriever, llm):
    """Build the RAG chain. Call it with ``chain.invoke({"question": "..."})``.

    The result is a dict shaped like::

        {"question": "...", "context": [Document, ...], "answer": "..."}
    """
    return RunnableParallel(
        # Branch 1: send the question to the retriever -> list[Document].
        context=(lambda x: x["question"]) | retriever,
        # Branch 2: pass the original question straight through.
        question=(lambda x: x["question"]),
    ).assign(
        # Now add an "answer" key, computed from the two branches above.
        answer=(
            # Replace context (Documents) with a formatted string ONLY for the
            # prompt. The outer "context" key still holds the real Documents,
            # which we return as the sources.
            RunnablePassthrough.assign(context=lambda x: _format_docs(x["context"]))
            | PROMPT
            | llm
            | StrOutputParser()
        )
    )
