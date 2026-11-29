
import pymupdf
import pytest

from app.document_processing.pdf_extractor import extract_pdf_text


def create_test_pdf(file_path, pages):
    """Create a PDF with the supplied page text."""

    pdf = pymupdf.open()

    for page_text in pages:
        page = pdf.new_page()

        if page_text:
            page.insert_text((50, 50), page_text)

    pdf.save(file_path)
    pdf.close()


def test_extract_text_from_single_page_pdf(tmp_path):
    pdf_path = tmp_path / "vendor.pdf"

    create_test_pdf(pdf_path, ["Vendor: ABC Technologies"])

    result = extract_pdf_text(pdf_path)

    assert result["filename"] == "vendor.pdf"
    assert result["total_pages"] == 1
    assert result["pages"][0]["page_number"] == 1
    assert "ABC Technologies" in result["pages"][0]["text"]
    assert result["pages"][0]["is_empty"] is False


def test_extract_text_from_multiple_pages(tmp_path):
    pdf_path = tmp_path / "quotation.pdf"

    create_test_pdf(
        pdf_path,
        [
            "Vendor Information",
            "Product Specifications",
            "Quotation Amount"
        ]
    )

    result = extract_pdf_text(pdf_path)

    assert result["total_pages"] == 3
    assert result["pages"][0]["page_number"] == 1
    assert result["pages"][1]["page_number"] == 2
    assert result["pages"][2]["page_number"] == 3

    assert "Vendor Information" in result["pages"][0]["text"]
    assert "Product Specifications" in result["pages"][1]["text"]
    assert "Quotation Amount" in result["pages"][2]["text"]


def test_empty_pdf_page_is_detected(tmp_path):
    pdf_path = tmp_path / "empty_page.pdf"

    create_test_pdf(
        pdf_path,
        [
            "Vendor Information",
            "",
            "Quotation Details"
        ]
    )

    result = extract_pdf_text(pdf_path)

    assert result["total_pages"] == 3
    assert result["pages"][1]["text"] == ""
    assert result["pages"][1]["is_empty"] is True


def test_missing_pdf_file():
    with pytest.raises(FileNotFoundError):
        extract_pdf_text("nonexistent.pdf")


def test_invalid_pdf_file(tmp_path):
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_text("This is not a valid PDF file.")

    with pytest.raises(ValueError):
        extract_pdf_text(pdf_path)

