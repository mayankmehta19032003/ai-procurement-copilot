
import pytest

from app.services.vendor_extractor import extract_vendors


@pytest.fixture
def extraction_result():
    return {
        "filename": "vendor_quotations.pdf",
        "pages": [
            {
                "page_number": 1,
                "text": "Vendor Alpha quotation: Laptop, 16GB RAM, Rs. 50000."
            },
            {
                "page_number": 2,
                "text": "Vendor Beta quotation: Laptop, 32GB RAM, Rs. 60000."
            }
        ]
    }


@pytest.fixture
def gemini_response():
    return {
        "vendors": [
            {
                "vendor_name": "Vendor Alpha",
                "product_name": "Laptop",
                "quotation_amount": 50000,
                "warranty_months": 24,
                "delivery_days": 10,
                "payment_terms": "50% advance",
                "technical_specifications": {"RAM": "16 GB"},
                "field_sources": {
                    "vendor_name": [1],
                    "product_name": [1],
                    "quotation_amount": [1],
                    "warranty_months": [1],
                    "delivery_days": [1],
                    "payment_terms": [1],
                    "technical_specifications": [1]
                }
            },
            {
                "vendor_name": "Vendor Beta",
                "product_name": "Laptop",
                "quotation_amount": 60000,
                "warranty_months": None,
                "delivery_days": 15,
                "payment_terms": None,
                "technical_specifications": {"RAM": "32 GB"},
                "field_sources": {
                    "vendor_name": [2],
                    "product_name": [2],
                    "quotation_amount": [2],
                    "warranty_months": [],
                    "delivery_days": [2],
                    "payment_terms": [],
                    "technical_specifications": [2]
                }
            }
        ]
    }


def test_extract_multiple_vendors(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: __import__("json").dumps(gemini_response)
    )

    result = extract_vendors(extraction_result)

    assert result["total_vendors"] == 2
    assert result["vendors"][0]["vendor"]["vendor_name"] == "Vendor Alpha"
    assert result["vendors"][1]["vendor"]["vendor_name"] == "Vendor Beta"


def test_missing_fields_require_review(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: __import__("json").dumps(gemini_response)
    )

    result = extract_vendors(extraction_result)

    beta = result["vendors"][1]

    assert beta["vendor"]["requires_review"] is True
    assert "warranty_months" in beta["missing_fields"]
    assert "payment_terms" in beta["missing_fields"]


def test_invalid_json_is_rejected(extraction_result, monkeypatch):
    from app.services import vendor_extractor

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: "not valid json"
    )

    with pytest.raises(ValueError, match="invalid JSON"):
        extract_vendors(extraction_result)


def test_markdown_json_is_supported(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor
    import json

    response = f"```json\n{json.dumps(gemini_response)}\n```"

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: response
    )

    result = extract_vendors(extraction_result)

    assert result["total_vendors"] == 2


def test_invalid_numeric_value_is_rejected(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor
    import json

    gemini_response["vendors"][0]["quotation_amount"] = -500

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: json.dumps(gemini_response)
    )

    with pytest.raises(ValueError):
        extract_vendors(extraction_result)


def test_invalid_page_references_are_filtered(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor
    import json

    gemini_response["vendors"][0]["vendor_name"] = "Vendor Alpha"
    gemini_response["vendors"][0]["field_sources"]["vendor_name"] = [
        1, 99, "invalid", True
    ]

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: json.dumps(gemini_response)
    )

    result = extract_vendors(extraction_result)

    assert result["vendors"][0]["field_sources"]["vendor_name"] == [1]


def test_empty_document_is_rejected():
    extraction_result = {
        "filename": "empty.pdf",
        "pages": [
            {"page_number": 1, "text": ""}
        ]
    }

    with pytest.raises(ValueError, match="No extractable text"):
        extract_vendors(extraction_result)


def test_invalid_input_is_rejected():
    with pytest.raises(TypeError):
        extract_vendors("invalid input")


def test_quotation_conflict_metadata_is_validated(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor
    import json

    gemini_response["vendors"][0]["quotation_amount"] = None
    gemini_response["vendors"][0]["field_issues"] = {
        "quotation_amount": {
            "reason": "Two conflicting final amounts were found.",
            "source_pages": [1, 2, 99, "invalid", True]
        }
    }

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: json.dumps(gemini_response)
    )

    result = extract_vendors(extraction_result)
    alpha = result["vendors"][0]

    assert alpha["vendor"]["quotation_amount"] is None
    assert alpha["field_issues"]["quotation_amount"]["reason"] == (
        "Two conflicting final amounts were found."
    )
    assert alpha["field_issues"]["quotation_amount"]["source_pages"] == [1, 2]


def test_missing_conflict_metadata_defaults_to_empty(
    extraction_result, gemini_response, monkeypatch
):
    from app.services import vendor_extractor
    import json

    monkeypatch.setattr(
        vendor_extractor,
        "generate_response",
        lambda prompt: json.dumps(gemini_response)
    )

    result = extract_vendors(extraction_result)

    assert result["vendors"][0]["field_issues"] == {}