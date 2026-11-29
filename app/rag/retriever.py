
from pathlib import Path

from app.rag.embeddings import generate_embeddings
from app.rag.faiss_store import (
    load_faiss_store,
    search_faiss_index
)


def retrieve_relevant_chunks(
    query: str,
    store_directory: str | Path,
    top_k: int = 5
) -> list[dict]:
    """
    Retrieve relevant PDF chunks for a user's question.

    Args:
        query: User's question or search query.
        store_directory: Directory containing index.faiss and chunks.json.
        top_k: Maximum number of relevant chunks to retrieve.

    Returns:
        Matching chunks with source metadata and similarity scores.
    """

    if not isinstance(query, str):
        raise TypeError("Query must be a string.")

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    # Load the previously saved FAISS index and metadata.
    index, chunks = load_faiss_store(store_directory)

    if index.ntotal == 0:
        return []

    # Convert the user's question into an embedding.
    query_embedding = generate_embeddings([query])

    # Search FAISS and retrieve the original PDF chunks.
    results = search_faiss_index(
        query_embedding=query_embedding,
        index=index,
        chunks=chunks,
        top_k=top_k
    )

    return results
