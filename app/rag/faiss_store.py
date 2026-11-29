
import json
from pathlib import Path

import faiss
import numpy as np


def _validate_embeddings(embeddings: np.ndarray) -> np.ndarray:
    """Validate and normalize embedding vectors."""

    embeddings = np.asarray(embeddings, dtype=np.float32)

    if embeddings.ndim != 2:
        raise ValueError("Embeddings must be a 2D array.")

    if embeddings.shape[0] == 0 or embeddings.shape[1] == 0:
        raise ValueError("Embeddings cannot be empty.")

    if not np.isfinite(embeddings).all():
        raise ValueError("Embeddings must contain only finite values.")

    embeddings = embeddings.copy()
    faiss.normalize_L2(embeddings)

    return embeddings


def build_faiss_index(
    chunks: list[dict],
    embeddings: np.ndarray
) -> faiss.Index:
    """
    Build a FAISS index from PDF chunks and their embeddings.
    """

    if not isinstance(chunks, list) or not chunks:
        raise ValueError("Chunks must be a non-empty list.")

    if len(chunks) != len(embeddings):
        raise ValueError("Number of chunks and embeddings must match.")

    for chunk in chunks:
        if not isinstance(chunk, dict) or not isinstance(chunk.get("text"), str):
            raise ValueError("Every chunk must be a dictionary containing text.")

    embeddings = _validate_embeddings(embeddings)

    dimension = embeddings.shape[1]

    # Inner product on normalized vectors gives cosine similarity.
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    return index


def search_faiss_index(
    query_embedding: np.ndarray,
    index: faiss.Index,
    chunks: list[dict],
    top_k: int = 5
) -> list[dict]:
    """
    Retrieve the most similar chunks from the FAISS index.
    """

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if index.ntotal != len(chunks):
        raise ValueError("Index and chunk metadata are out of sync.")

    query_embedding = np.asarray(query_embedding, dtype=np.float32)

    if query_embedding.ndim == 1:
        query_embedding = query_embedding.reshape(1, -1)

    if query_embedding.ndim != 2 or query_embedding.shape[0] != 1:
        raise ValueError("Query embedding must contain exactly one vector.")

    if query_embedding.shape[1] != index.d:
        raise ValueError("Query embedding dimension does not match the index.")

    if not np.isfinite(query_embedding).all():
        raise ValueError("Query embedding must contain only finite values.")

    query_embedding = query_embedding.copy()
    faiss.normalize_L2(query_embedding)

    result_count = min(top_k, index.ntotal)

    scores, indices = index.search(query_embedding, result_count)

    results = []

    for score, chunk_index in zip(scores[0], indices[0]):
        if chunk_index == -1:
            continue

        results.append({
            **chunks[int(chunk_index)],
            "similarity_score": float(score)
        })

    return results


def save_faiss_store(
    index: faiss.Index,
    chunks: list[dict],
    directory: str | Path
) -> None:
    """Save the FAISS index and its corresponding chunk metadata."""

    if index.ntotal != len(chunks):
        raise ValueError("Index and chunk metadata are out of sync.")

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    faiss.write_index(index, str(directory / "index.faiss"))

    with (directory / "chunks.json").open("w", encoding="utf-8") as file:
        json.dump(chunks, file, indent=4, ensure_ascii=False)


def load_faiss_store(
    directory: str | Path
) -> tuple[faiss.Index, list[dict]]:
    """Load the FAISS index and its corresponding chunk metadata."""

    directory = Path(directory)

    index_path = directory / "index.faiss"
    chunks_path = directory / "chunks.json"

    if not index_path.is_file() or not chunks_path.is_file():
        raise FileNotFoundError("FAISS index or chunk metadata not found.")

    index = faiss.read_index(str(index_path))

    with chunks_path.open("r", encoding="utf-8") as file:
        chunks = json.load(file)

    if not isinstance(chunks, list) or index.ntotal != len(chunks):
        raise ValueError("Saved FAISS index and chunk metadata do not match.")

    return index, chunks
