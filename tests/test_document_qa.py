import pytest

from app.rag import document_qa


def test_run_document_qa_success(monkeypatch, tmp_path):
    def mock_build_document_index(**kwargs):
        return {
            "filename": "quotation.pdf",
            "total_pages": 2,
            "total_chunks": 4,
            "embedding_dimension": 384,
            "index_directory": str(tmp_path)
        }

    def mock_answer_with_rag(**kwargs):
        return {
            "answer": "The vendor offers a 24-month warranty.",
            "sources": [
                {
                    "filename": "quotation.pdf",
                    "page_number": 1
                }
            ]
        }

    monkeypatch.setattr(
        document_qa,
        "build_document_index",
        mock_build_document_index
    )

    monkeypatch.setattr(
        document_qa,
        "answer_with_rag",
        mock_answer_with_rag
    )

    result = document_qa.run_document_qa(
        pdf_path="quotation.pdf",
        question="What is the warranty?",
        store_directory=tmp_path
    )

    assert result["document"]["filename"] == "quotation.pdf"
    assert result["answer"] == "The vendor offers a 24-month warranty."
    assert result["sources"][0]["page_number"] == 1


def test_run_document_qa_rejects_non_string_question():
    with pytest.raises(TypeError):
        document_qa.run_document_qa(
            pdf_path="quotation.pdf",
            question=123,
            store_directory="data/index"
        )


def test_run_document_qa_rejects_empty_question():
    with pytest.raises(ValueError):
        document_qa.run_document_qa(
            pdf_path="quotation.pdf",
            question="   ",
            store_directory="data/index"
        )


def test_run_document_qa_rejects_invalid_top_k():
    with pytest.raises(ValueError):
        document_qa.run_document_qa(
            pdf_path="quotation.pdf",
            question="What is the warranty?",
            store_directory="data/index",
            top_k=0
        )


def test_run_document_qa_stops_if_indexing_fails(monkeypatch):
    def mock_build_document_index(**kwargs):
        raise ValueError("No extractable text found.")

    def unexpected_rag_call(**kwargs):
        pytest.fail("RAG should not run if indexing fails.")

    monkeypatch.setattr(
        document_qa,
        "build_document_index",
        mock_build_document_index
    )

    monkeypatch.setattr(
        document_qa,
        "answer_with_rag",
        unexpected_rag_call
    )

    with pytest.raises(ValueError, match="No extractable text found"):
        document_qa.run_document_qa(
            pdf_path="scanned.pdf",
            question="What is the warranty?",
            store_directory="data/index"
        )