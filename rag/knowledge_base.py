"""RAG over the FAQ file, using ChromaDB and Groq."""
import os
import re
from functools import lru_cache
from pathlib import Path

from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_groq import ChatGroq
from pydantic import BaseModel

RAG_DIR = Path(__file__).resolve().parent
load_dotenv(RAG_DIR.parent / ".env", override=True, encoding="utf-8-sig")

UNKNOWN = (
    "Sorry, that information is not available. "
    "Our team member will contact you."
)


class LocalEmbeddings(Embeddings):
    """Chroma's small local embedding model."""

    def __init__(self):
        self.model = DefaultEmbeddingFunction()

    def embed_documents(self, texts):
        return [[float(x) for x in vec] for vec in self.model(list(texts))]

    def embed_query(self, text):
        return self.embed_documents([text])[0]


class FaqAnswer(BaseModel):
    found: bool
    answer: str


@lru_cache(maxsize=1)
def get_store():
    content = (RAG_DIR / "faq.txt").read_text(encoding="utf-8-sig")
    sections = [part.strip() for part in content.split("\n\n") if part.strip()]
    settings = {
        "collection_name": "faq",
        "embedding_function": LocalEmbeddings(),
        "persist_directory": str(RAG_DIR / "chroma_db"),
    }
    Chroma(**settings).delete_collection()  # rebuild from the latest file
    store = Chroma(**settings)
    store.add_texts(sections)
    return store


def answer_question(question):
    """Returns {'found': bool, 'answer': str, 'sources': list}."""
    documents = get_store().similarity_search(question, k=4)
    context = "\n".join(doc.page_content for doc in documents)

    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0
    )
    result = llm.with_structured_output(
        FaqAnswer, method="json_schema"
    ).invoke(
        "Answer the customer using only the context. Set found to false if "
        "the context does not give the exact information for that appliance "
        "and repair. Never estimate or calculate a price.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )

    # Extra guard: every number in the answer must exist in the context.
    known = set(re.findall(r"\d+", context.replace(",", "")))
    used = set(re.findall(r"\d+", result.answer.replace(",", "")))
    found = result.found and used <= known

    return {
        "found": found,
        "answer": result.answer if found else UNKNOWN,
        "sources": [doc.page_content for doc in documents],
    }