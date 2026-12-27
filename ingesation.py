from docling.document_converter import DocumentConverter
from docling_core.transforms.chunker import HierarchicalChunker
from hierarchical.postprocessor import ResultPostprocessor
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from openai import embeddings



SOURCE = "https://raw.githubusercontent.com/tnahddisttud/sample-doc/refs/heads/main/AtliqAI_HR_Policies.pdf"

def load_document(source: str):
    """
    Parse a PDF using Docling.
    Returns a DoclingDocument object — not a plain string.
    """
    converter = DocumentConverter()
    result = converter.convert(source)
    #return result.document
    ResultPostprocessor(result).process()
    return result.document



def hirarchical_chunk_document(doc):
    """
    Chunk a DoclingDocument using the HierarchicalChunker.
    Returns a list of chunks, each with headings and content.
    """
    
    chunker = HierarchicalChunker()
    doc_chunks = list(chunker.chunk(doc))
    print(doc_chunks[:3])  # print the first 3 chunks
    print(f"Total chunks: {len(doc_chunks)}")

    # Inspect a raw DocChunk
    sample = doc_chunks[3]
    print(f"headings : {sample.meta.headings}")
    print(f"text     : {sample.text[:200]}…")

    return doc_chunks




def convert_chunk(doc_chunk) -> dict:
    """
    Convert a Docling DocChunk into a plain dict.

    headings   → list preserved as-is
    content    → paragraph text
    chunk_text → breadcrumb + content  (what gets embedded)
    """
    headings   = doc_chunk.meta.headings or []
    content    = doc_chunk.text.strip()
    breadcrumb = " > ".join(headings)
    chunk_text = f"{breadcrumb}\n\n{content}" if breadcrumb else content

    return {
        "headings":   headings,
        "content":    content,
        "chunk_text": chunk_text,
    }

def embedder():
    """
    Create an embedding model using HuggingFaceEmbeddings.
    Returns the embedder object.
    """
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    




def vector_store(chunks, embedder):
    """
    Store chunks and their embeddings in a QdrantVectorStore.
    Returns the vector store object.
    """
    # Convert chunks into LangChain documents
    docs = [
        Document(
            page_content=chunk["chunk_text"],
            metadata={"headings": chunk["headings"]}
        )
        for chunk in chunks
    ]

    from pathlib import Path

    BASE_DIR = Path(__file__).resolve().parent

    # Create vector store
    vectorstore = QdrantVectorStore.from_documents(
        documents=docs,
        embedding=embedder,
        path=str(BASE_DIR / "qdrant_db"),
        collection_name="hr_docs",
        ids=list(range(len(docs))),
    )

    print("Vector store created successfully!")






if __name__ == "__main__":
    doc = load_document(SOURCE)
    print(f"Document loaded: {doc.name}")

    # markdown_doc = doc.export_to_markdown()

    # print(markdown_doc[:100])

    chunks = [convert_chunk(c) for c in hirarchical_chunk_document(doc)]

    vector_store = vector_store(chunks, embedder())