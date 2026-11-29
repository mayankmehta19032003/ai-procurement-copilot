
import numpy as np
import pytest

from app.rag.faiss_store import (
    build_faiss_index,
    search_faiss_index,
    save_faiss_store,
    load_faiss_store
)


@pytest.fixture
def sample_data():
    chunks = [
        {
            "chunk_id": "chunk_1",
            "filename": "vendor_a.pdf",
            "page_number": 1,
            "text": "Vendor A provides a two-year warranty."
        },
        {
            "chunk_id": "chunk_2",
            "filename": "vendor_b.pdf",
            "page_number": 2,
            "text": "Vendor B delivers within seven days."
        },
        {
            "chunk_id": "chunk_3",
            "filename": "vendor_c.pdf",
            "page_number": 3,
            "text": "Vendor C provides a three-year warranty."
        }
    ]

    embeddings = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.9, 0.1, 0.0]
        ],
        dtype=np.float32
    )

    return chunks, embeddings


def test_build_faiss_index(sample_data):
    chunks, embeddings = sample_data

    index = build_faiss_index(chunks, embeddings)

    assert index.ntotal == 3
    assert index.d == 3


def test_search_returns_most_similar_chunk(sample_data):
    chunks, embeddings = sample_data

    index = build_faiss_index(chunks, embeddings)

    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)

    results = search_faiss_index(query, index, chunks, top_k=1)

    assert len(results) == 1
    assert results[0]["chunk_id"] == "chunk_1"
    assert results[0]["filename"] == "vendor_a.pdf"
    assert results[0]["page_number"] == 1


def test_search_respects_top_k(sample_data):
    chunks, embeddings = sample_data

    index = build_faiss_index(chunks, embeddings)

    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)

    results = search_faiss_index(query, index, chunks, top_k=2)

    assert len(results) == 2


def test_search_rejects_invalid_top_k(sample_data):
    chunks, embeddings = sample_data

    index = build_faiss_index(chunks, embeddings)

    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)

    with pytest.raises(ValueError):
        search_faiss_index(query, index, chunks, top_k=0)


def test_build_rejects_mismatched_chunks_and_embeddings(sample_data):
    chunks, embeddings = sample_data

    with pytest.raises(ValueError):
        build_faiss_index(chunks[:2], embeddings)


def test_save_and_load_faiss_store(sample_data, tmp_path):
    chunks, embeddings = sample_data

    index = build_faiss_index(chunks, embeddings)

    save_faiss_store(index, chunks, tmp_path)

    loaded_index, loaded_chunks = load_faiss_store(tmp_path)

    assert loaded_index.ntotal == 3
    assert loaded_chunks == chunks


def test_load_rejects_missing_store(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_faiss_store(tmp_path)
