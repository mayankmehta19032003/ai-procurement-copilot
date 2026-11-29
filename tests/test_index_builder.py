from unittest.mock import patch

import numpy as np
import pytest

from app.rag.index_builder import build_document_index


@patch("app.rag.index_builder.save_faiss_store")
@patch("app.rag.index_builder.build_faiss_index")
@patch("app.rag.index_builder.generate_embeddings")
@patch("app.rag.index_builder.chunk_pdf_text")
@patch("app.rag.index_builder.extract_pdf_text")
def test_build_document_index_success(
    mock_extract,
    mock_chunk,
    mock_embeddings,
    mock_build_index,
    mock_save
):
    mock_extract.return_value = {
        "filename": "quotation.pdf",
        "total_pages": 2,
        "pages": []
    }

    mock_chunk.return_value = [
        {
            "chunk_id": "chunk_1",
            "filename": "quotation.pdf",
            "page_number": 1,
            "text": "Vendor A offers a 24-month warranty."
        }
    ]

    mock_embeddings.return_value = np.zeros((1, 384))
    mock_build_index.return_value = "fake_index"

    result = build_document_index(
        pdf_path="quotation.pdf",
        store_directory="data/faiss_index"
    )

    assert result["filename"] == "quotation.pdf"
    assert result["total_pages"] == 2
    assert result["total_chunks"] == 1
    assert result["embedding_dimension"] == 384

    mock_save.assert_called_once()


@patch("app.rag.index_builder.chunk_pdf_text")
@patch("app.rag.index_builder.extract_pdf_text")
def test_build_document_index_rejects_empty_pdf(
    mock_extract,
    mock_chunk
):
    mock_extract.return_value = {
        "filename": "empty.pdf",
        "total_pages": 1,
        "pages": []
    }

    mock_chunk.return_value = []

    with pytest.raises(ValueError, match="No extractable text"):
        build_document_index(
            pdf_path="empty.pdf",
            store_directory="data/faiss_index"
        )
