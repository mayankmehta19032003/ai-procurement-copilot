from pathlib import Path

from app.rag.index_builder import build_document_index
from app.rag.rag_service import answer_with_rag


def run_document_qa(
    pdf_path: str | Path,
    question: str,
    store_directory: str | Path,
    top_k: int = 5,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> dict:
    """
    Build a PDF search index and answer a question using RAG.

    Args:
        pdf_path: Path to the PDF document.
        question: User's question about the document.
        store_directory: Directory where the FAISS index is saved.
        top_k: Maximum number of relevant chunks to retrieve.
        chunk_size: Maximum character length of each chunk.
        chunk_overlap: Number of overlapping characters between chunks.

    Returns:
        A dictionary containing document indexing details,
        the generated answer, and source references.
    """

    if not isinstance(question, str):
        raise TypeError("Question must be a string.")

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")

    # Step 1: Extract, chunk, embed, and index the PDF.
    document_info = build_document_index(
        pdf_path=pdf_path,
        store_directory=store_directory,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    # Step 2: Retrieve evidence and generate an answer.
    rag_result = answer_with_rag(
        question=question,
        store_directory=store_directory,
        top_k=top_k
    )

    # Step 3: Combine the results.
    return {
        "document": document_info,
        "answer": rag_result["answer"],
        "sources": rag_result["sources"]
    }