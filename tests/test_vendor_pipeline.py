
import pytest

from app.services import vendor_pipeline


def test_process_vendor_pdf_success(monkeypatch):
    extraction_result = {
        "filename": "quotations.pdf",
        "total_pages": 2,
        "pages": [
            {"page_number": 1, "text": "Vendor Alpha quotation"},
            {"page_number": 2, "text": "Vendor Beta quotation"}
        ]
    }

    vendor_result = {
        "total_vendors": 2,
        "pages_processed": [1, 2],
        "vendors": [
            {
                "vendor": {"vendor_name": "Vendor Alpha"},
                "field_sources": {},
                "missing_fields": []
            },
            {
                "vendor": {"vendor_name": "Vendor Beta"},
                "field_sources": {},
                "missing_fields": []
            }
        ]
    }

    monkeypatch.setattr(
        vendor_pipeline,
        "extract_pdf_text",
        lambda pdf_path: extraction_result
    )

    monkeypatch.setattr(
        vendor_pipeline,
        "extract_vendors",
        lambda result: vendor_result
    )

    result = vendor_pipeline.process_vendor_pdf("quotations.pdf")

    assert result["filename"] == "quotations.pdf"
    assert result["total_pages"] == 2
    assert result["total_vendors"] == 2
    assert len(result["vendors"]) == 2


def test_pdf_extraction_failure_stops_pipeline(monkeypatch):
    def raise_error(pdf_path):
        raise FileNotFoundError("PDF not found")

    monkeypatch.setattr(
        vendor_pipeline,
        "extract_pdf_text",
        raise_error
    )

    monkeypatch.setattr(
        vendor_pipeline,
        "extract_vendors",
        lambda result: pytest.fail(
            "Vendor extraction should not run."
        )
    )

    with pytest.raises(FileNotFoundError):
        vendor_pipeline.process_vendor_pdf("missing.pdf")


def test_vendor_extraction_failure_propagates(monkeypatch):
    monkeypatch.setattr(
        vendor_pipeline,
        "extract_pdf_text",
        lambda pdf_path: {
            "filename": "quotations.pdf",
            "total_pages": 1,
            "pages": [{"page_number": 1, "text": "Quotation"}]
        }
    )

    def raise_error(result):
        raise ValueError("Vendor extraction failed")

    monkeypatch.setattr(
        vendor_pipeline,
        "extract_vendors",
        raise_error
    )

    with pytest.raises(ValueError, match="Vendor extraction failed"):
        vendor_pipeline.process_vendor_pdf("quotations.pdf")
