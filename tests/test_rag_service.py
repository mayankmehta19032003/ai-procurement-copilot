
from unittest.mock import patch

import pytest

from app.rag.rag_service import answer_with_rag


@patch("app.rag.rag_service.generate_response")
@patch("app.rag.rag_service.retrieve_relevant_chunks")
def test_answer_with_rag_success(mock_retrieve, mock_generate):
    mock_retrieve.return_value = [
        {
            "filename": "quotation.pdf",
            "page_number": 2,
            "text": "Vendor A provides a 24-month warranty."
        }
    ]

    mock_generate.return_value = (
        "Vendor A provides a 24-month warranty. "
        "[Source: quotation.pdf, page 2]"
    )

    result = answer_with_rag(
        question="What is Vendor A's warranty?",
        store_directory="data/faiss_index"
    )

    assert "24-month warranty" in result["answer"]

    assert result["sources"] == [
        {
            "filename": "quotation.pdf",
            "page_number": 2
        }
    ]

    mock_retrieve.assert_called_once()
    mock_generate.assert_called_once()


@patch("app.rag.rag_service.generate_response")
@patch("app.rag.rag_service.retrieve_relevant_chunks")
def test_answer_with_rag_deduplicates_sources(
    mock_retrieve,
    mock_generate
):
    mock_retrieve.return_value = [
        {
            "filename": "quotation.pdf",
            "page_number": 2,
            "text": "Warranty information."
        },
        {
            "filename": "quotation.pdf",
            "page_number": 2,
            "text": "Additional warranty information."
        },
        {
            "filename": "quotation.pdf",
            "page_number": 3,
            "text": "Delivery information."
        }
    ]

    mock_generate.return_value = "Answer based on documents."

    result = answer_with_rag(
        question="Tell me about the vendor.",
        store_directory="data/faiss_index"
    )

    assert len(result["sources"]) == 2


@patch("app.rag.rag_service.generate_response")
@patch("app.rag.rag_service.retrieve_relevant_chunks")
def test_answer_with_rag_no_relevant_chunks(
    mock_retrieve,
    mock_generate
):
    mock_retrieve.return_value = []

    result = answer_with_rag(
        question="What is the vendor warranty?",
        store_directory="data/faiss_index"
    )

    assert result["answer"] == (
        "I could not find relevant information in the available documents."
    )

    assert result["sources"] == []

    mock_generate.assert_not_called()


def test_answer_with_rag_rejects_non_string_question():
    with pytest.raises(TypeError, match="Question must be a string"):
        answer_with_rag(
            question=123,
            store_directory="data/faiss_index"
        )


def test_answer_with_rag_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        answer_with_rag(
            question="   ",
            store_directory="data/faiss_index"
        )


def test_answer_with_rag_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k must be greater than zero"):
        answer_with_rag(
            question="What is the warranty?",
            store_directory="data/faiss_index",
            top_k=0
        )
clear
