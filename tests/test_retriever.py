import numpy as np
import pytest

from app.rag import retriever


@pytest.fixture
def mock_faiss_store(tmp_path, monkeypatch):

    chunks = [
        {
            "chunk_id": "chunk_1",
            "filename": "vendor_a.pdf",
            "page_number": 1,
            "text": "Vendor A provides a three-year warranty."
        },
        {
            "chunk_id": "chunk_2",
            "filename": "vendor_b.pdf",
            "page_number": 2,
            "text": "Vendor B provides a one-year warranty."
        }
    ]

    class FakeIndex:
        ntotal = 2
        d = 3

    index = FakeIndex()

    def fake_load_store(directory):
        return index, chunks

    def fake_generate_embeddings(texts):
        assert texts == ["Which vendor offers a three-year warranty?"]

        return np.array(
            [[1.0, 0.0, 0.0]],
            dtype=np.float32
        )

    def fake_search(**kwargs):
        assert kwargs["index"] is index

        return [
            {
                **chunks[0],
                "similarity_score": 1.0
            }
        ]

    monkeypatch.setattr(
        retriever,
        "load_faiss_store",
        fake_load_store
    )

    monkeypatch.setattr(
        retriever,
        "generate_embeddings",
        fake_generate_embeddings
    )

    monkeypatch.setattr(
        retriever,
        "search_faiss_index",
        fake_search
    )

    return tmp_path


def test_retrieve_relevant_chunks(mock_faiss_store):

    results = retriever.retrieve_relevant_chunks(
        query="Which vendor offers a three-year warranty?",
        store_directory=mock_faiss_store,
        top_k=3
    )

    assert len(results) == 1
    assert results[0]["filename"] == "vendor_a.pdf"
    assert results[0]["page_number"] == 1
    assert results[0]["similarity_score"] == 1.0


def test_empty_query_rejected(mock_faiss_store):

    with pytest.raises(ValueError):
        retriever.retrieve_relevant_chunks(
            query=" ",
            store_directory=mock_faiss_store
        )


def test_invalid_query_type_rejected(mock_faiss_store):

    with pytest.raises(TypeError):
        retriever.retrieve_relevant_chunks(
            query=123,
            store_directory=mock_faiss_store
        )


def test_invalid_top_k_rejected(mock_faiss_store):

    with pytest.raises(ValueError):
        retriever.retrieve_relevant_chunks(
            query="Find warranty information",
            store_directory=mock_faiss_store,
            top_k=0
        )


def test_empty_faiss_index_returns_empty_results(
    mock_faiss_store,
    monkeypatch
):

    class EmptyIndex:
        ntotal = 0
        d = 3

    monkeypatch.setattr(
        retriever,
        "load_faiss_store",
        lambda directory: (EmptyIndex(), [])
    )

    results = retriever.retrieve_relevant_chunks(
        query="Find warranty information",
        store_directory=mock_faiss_store
    )

    assert results == []
