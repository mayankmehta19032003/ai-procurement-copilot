
from pathlib import Path

from app.document_processing.pdf_extractor import extract_pdf_text
from app.document_processing.chunker import chunk_pdf_text
from app.rag.embeddings import generate_embeddings
from app.rag.faiss_store import (
    build_faiss_index,
    save_faiss_store
)


def build_document_index(
    pdf_path: str | Path,
    store_directory: str | Path,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> dict:
    """
    Extract a PDF, generate embeddings, and save its FAISS index.
    """

    # Step 1: Extract text from the PDF.
    extraction_result = extract_pdf_text(pdf_path)

    # Step 2: Divide the extracted text into chunks.
    chunks = chunk_pdf_text(
        extraction_result=extraction_result,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    if not chunks:
        raise ValueError(
            "No extractable text found in the PDF. "
            "The document may be empty or scanned."
        )

    # Step 3: Generate embeddings for all chunks.
    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    # Step 4: Build the FAISS index.
    index = build_faiss_index(
        chunks=chunks,
        embeddings=embeddings
    )

    # Step 5: Save the index and metadata.
    save_faiss_store(
        index=index,
        chunks=chunks,
        directory=store_directory
    )

    return {
        "filename": extraction_result["filename"],
        "total_pages": extraction_result["total_pages"],
        "total_chunks": len(chunks),
        "embedding_dimension": int(embeddings.shape[1]),
        "index_directory": str(store_directory)
    }
