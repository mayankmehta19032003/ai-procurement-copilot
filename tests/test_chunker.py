
import pytest

from app.document_processing.chunker import chunk_pdf_text


def test_text_is_split_into_multiple_chunks():
    extraction_result = {
        "filename": "vendor.pdf",
        "pages": [
            {
                "page_number": 1,
                "text": "abcdefghijklmnopqrstuvwxyz"
            }
        ]
    }

    chunks = chunk_pdf_text(
        extraction_result,
        chunk_size=10,
        chunk_overlap=2
    )

    assert len(chunks) == 3
    assert chunks[0]["text"] == "abcdefghij"
    assert chunks[1]["text"] == "ijklmnopqr"
    assert chunks[2]["text"] == "qrstuvwxyz"


def test_chunk_metadata_is_preserved():
    extraction_result = {
        "filename": "quotation.pdf",
        "pages": [
            {
                "page_number": 2,
                "text": "Vendor quotation details"
            }
        ]
    }

    chunks = chunk_pdf_text(extraction_result)

    assert chunks[0]["filename"] == "quotation.pdf"
    assert chunks[0]["page_number"] == 2
    assert chunks[0]["chunk_id"] == "quotation.pdf_page_2_chunk_1"


def test_empty_pages_are_skipped():
    extraction_result = {
        "filename": "vendor.pdf",
        "pages": [
            {
                "page_number": 1,
                "text": ""
            },
            {
                "page_number": 2,
                "text": "Vendor information"
            }
        ]
    }

    chunks = chunk_pdf_text(extraction_result)

    assert len(chunks) == 1
    assert chunks[0]["page_number"] == 2


def test_overlap_is_preserved():
    extraction_result = {
        "filename": "vendor.pdf",
        "pages": [
            {
                "page_number": 1,
                "text": "abcdefghijklmnopqrstuvwxyz"
            }
        ]
    }

    chunks = chunk_pdf_text(
        extraction_result,
        chunk_size=10,
        chunk_overlap=2
    )

    assert chunks[0]["text"][-2:] == chunks[1]["text"][:2]


def test_invalid_chunk_size_rejected():
    extraction_result = {
        "filename": "vendor.pdf",
        "pages": []
    }

    with pytest.raises(ValueError):
        chunk_pdf_text(extraction_result, chunk_size=0)


def test_overlap_must_be_smaller_than_chunk_size():
    extraction_result = {
        "filename": "vendor.pdf",
        "pages": []
    }

    with pytest.raises(ValueError):
        chunk_pdf_text(
            extraction_result,
            chunk_size=100,
            chunk_overlap=100
        )


def test_invalid_extraction_result_rejected():
    with pytest.raises(TypeError):
        chunk_pdf_text("not a dictionary")
