import os
from contextlib import closing
from time import sleep
from functools import lru_cache
from pathlib import Path
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

def chat_prompt_template():
    """
    Create a ChatPromptTemplate for RAG.
    """
    return ChatPromptTemplate.from_messages([
        ("system", "Answer using ONLY the context below. Cite section names. Say 'I don't know' if unsure."),
        ("human", "Context:\n{context}\n\nQuestion: {question}")
    ])


def llm_openai():
    """
    Create a ChatOpenAI model for RAG.
    """
    
    return ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0)


def format_docs(docs):
    parts = []
    for i, doc in enumerate(docs, 1):
        parts.append(f"[{i}]: \n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


@lru_cache(maxsize=1)
def embedder():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"local_files_only": True},
    )


class DatabaseBusyError(RuntimeError):
    pass


def open_database():
    for attempt in range(11):
        try:
            return QdrantClient(path=str(BASE_DIR / "qdrant_db"))
        except RuntimeError as error:
            if "already accessed by another instance" not in str(error):
                raise
            if attempt == 10:
                raise DatabaseBusyError(
                    "Another process is using the HR database. Close duplicate "
                    "Streamlit or ingestion processes, then select Try again."
                ) from error
            sleep(0.2)


def retrieve_docs(query: str):
    # Encode before opening Qdrant so the exclusive lock covers only the search.
    model = embedder()
    vector = model.embed_query(query)
    with closing(open_database()) as client:
        store = QdrantVectorStore(
            client=client, collection_name="hr_docs", embedding=model,
            validate_collection_config=False,
        )
        return store.similarity_search_by_vector(vector, k=3)


def answer_with_sources(query: str):
    docs         = retrieve_docs(query)
    context      = format_docs(docs)
    prompt_value = chat_prompt_template().invoke({"context": context, "question": query})
    response     = llm_openai().invoke(prompt_value)
    return response.content, [doc.page_content for doc in docs]


def rag(query: str) -> str:
    return answer_with_sources(query)[0]

def main():
    for q in [
        "How many casual leaves am I entitled to?",
        "What is the notice period for Band 4 employees?",
        "How long is the probation period?",
        "How many sick leaves am I entitled to?",
    ]:
        print(f"\nQ: {q}\nA: {rag(q)}\n")


if __name__ == "__main__":
    main()
