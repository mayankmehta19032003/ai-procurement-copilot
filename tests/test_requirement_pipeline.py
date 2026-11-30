
import pytest

from app.services import requirement_pipeline


def test_process_requirement_pdf_success(monkeypatch):
    # Mock PDF extraction
    def mock_extract_pdf_text(pdf_path):
        return {
            "filename": "requirements.pdf",
            "total_pages": 2,
            "pages": [
                {"page_number": 1, "text": "Minimum RAM: 16 GB"},
                {"page_number": 2, "text": "Warranty: 24 months"}
            ]
        }

    # Mock structured requirement extraction
    def mock_extract_requirements(extraction_result):
        return {
            "requirements": {
                "product_name": "Business Laptop",
                "minimum_ram_gb": 16,
                "minimum_storage_gb": None,
                "required_processor": None,
                "maximum_budget": None,
                "minimum_warranty_months": 24,
                "maximum_delivery_days": None,
                "additional_requirements": []
            },
            "field_sources": {
                "minimum_ram_gb": [1],
                "minimum_warranty_months": [2]
            },
            "pages_processed": [1, 2],
            "missing_fields": ["maximum_budget"],
            "requires_review": True
        }

    monkeypatch.setattr(
        requirement_pipeline,
        "extract_pdf_text",
        mock_extract_pdf_text
    )

    monkeypatch.setattr(
        requirement_pipeline,
        "extract_procurement_requirements",
        mock_extract_requirements
    )

    result = requirement_pipeline.process_requirement_pdf(
        "requirements.pdf"
    )

    assert result["filename"] == "requirements.pdf"
    assert result["total_pages"] == 2
    assert result["requirements"]["minimum_ram_gb"] == 16
    assert result["missing_fields"] == ["maximum_budget"]
    assert result["requires_review"] is True


def test_pdf_extraction_failure_stops_pipeline(monkeypatch):
    def mock_extract_pdf_text(pdf_path):
        raise ValueError("Invalid PDF file.")

    def unexpected_requirement_extraction(extraction_result):
        pytest.fail("Requirement extraction should not run.")

    monkeypatch.setattr(
        requirement_pipeline,
        "extract_pdf_text",
        mock_extract_pdf_text
    )

    monkeypatch.setattr(
        requirement_pipeline,
        "extract_procurement_requirements",
        unexpected_requirement_extraction
    )

    with pytest.raises(ValueError, match="Invalid PDF file"):
        requirement_pipeline.process_requirement_pdf(
            "invalid.pdf"
        )


def test_requirement_extraction_failure_propagates(monkeypatch):
    def mock_extract_pdf_text(pdf_path):
        return {
            "filename": "requirements.pdf",
            "total_pages": 1,
            "pages": [
                {"page_number": 1, "text": "Minimum RAM: 16 GB"}
            ]
        }

    def mock_extract_requirements(extraction_result):
        raise ValueError("Gemini returned invalid JSON.")

    monkeypatch.setattr(
        requirement_pipeline,
        "extract_pdf_text",
        mock_extract_pdf_text
    )

    monkeypatch.setattr(
        requirement_pipeline,
        "extract_procurement_requirements",
        mock_extract_requirements
    )

    with pytest.raises(ValueError, match="invalid JSON"):
        requirement_pipeline.process_requirement_pdf(
            "requirements.pdf"
        )
