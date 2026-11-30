
import pytest

from app.services import requirement_extractor


def sample_extraction_result():
    return {
        "filename": "requirements.pdf",
        "total_pages": 2,
        "pages": [
            {
                "page_number": 1,
                "text": "Required laptop with minimum 16 GB RAM."
            },
            {
                "page_number": 2,
                "text": "Minimum warranty must be 24 months."
            }
        ]
    }


def sample_gemini_response():
    return """
    {
        "requirements": {
            "product_name": "Business Laptop",
            "minimum_ram_gb": 16,
            "minimum_storage_gb": null,
            "required_processor": null,
            "maximum_budget": null,
            "minimum_warranty_months": 24,
            "maximum_delivery_days": null,
            "additional_requirements": []
        },
        "field_sources": {
            "product_name": [1],
            "minimum_ram_gb": [1],
            "minimum_warranty_months": [2]
        }
    }
    """


def test_extract_procurement_requirements_success(monkeypatch):
    monkeypatch.setattr(
        requirement_extractor,
        "generate_response",
        lambda prompt: sample_gemini_response()
    )

    result = requirement_extractor.extract_procurement_requirements(
        sample_extraction_result()
    )

    assert result["requirements"]["product_name"] == "Business Laptop"
    assert result["requirements"]["minimum_ram_gb"] == 16
    assert result["requirements"]["minimum_warranty_months"] == 24
    assert result["field_sources"]["minimum_ram_gb"] == [1]
    assert result["pages_processed"] == [1, 2]


def test_missing_fields_are_flagged_for_review(monkeypatch):
    monkeypatch.setattr(
        requirement_extractor,
        "generate_response",
        lambda prompt: sample_gemini_response()
    )

    result = requirement_extractor.extract_procurement_requirements(
        sample_extraction_result()
    )

    assert "maximum_budget" in result["missing_fields"]
    assert result["requires_review"] is True


def test_invalid_json_response_rejected(monkeypatch):
    monkeypatch.setattr(
        requirement_extractor,
        "generate_response",
        lambda prompt: "This is not JSON"
    )

    with pytest.raises(ValueError, match="invalid JSON"):
        requirement_extractor.extract_procurement_requirements(
            sample_extraction_result()
        )


def test_markdown_json_response_supported(monkeypatch):
    response = f"```json\n{sample_gemini_response()}\n```"

    monkeypatch.setattr(
        requirement_extractor,
        "generate_response",
        lambda prompt: response
    )

    result = requirement_extractor.extract_procurement_requirements(
        sample_extraction_result()
    )

    assert result["requirements"]["minimum_ram_gb"] == 16


def test_invalid_requirement_data_rejected(monkeypatch):
    response = """
    {
        "requirements": {
            "product_name": "Business Laptop",
            "minimum_ram_gb": -16
        },
        "field_sources": {}
    }
    """

    monkeypatch.setattr(
        requirement_extractor,
        "generate_response",
        lambda prompt: response
    )

    with pytest.raises(ValueError):
        requirement_extractor.extract_procurement_requirements(
            sample_extraction_result()
        )


def test_empty_document_text_rejected():
    extraction_result = {
        "filename": "empty.pdf",
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "text": ""
            }
        ]
    }

    with pytest.raises(ValueError, match="No extractable text"):
        requirement_extractor.extract_procurement_requirements(
            extraction_result
        )


def test_invalid_page_references_are_filtered(monkeypatch):
    response = """
    {
        "requirements": {
            "product_name": "Business Laptop",
            "minimum_ram_gb": 16
        },
        "field_sources": {
            "minimum_ram_gb": [1, 5, 99, "2"]
        }
    }
    """

    monkeypatch.setattr(
        requirement_extractor,
        "generate_response",
        lambda prompt: response
    )

    result = requirement_extractor.extract_procurement_requirements(
        sample_extraction_result()
    )

    assert result["field_sources"]["minimum_ram_gb"] == [1]


def test_non_dictionary_input_rejected():
    with pytest.raises(TypeError):
        requirement_extractor.extract_procurement_requirements(
            "requirements.pdf"
        )
