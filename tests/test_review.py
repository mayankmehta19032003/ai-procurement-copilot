
from uuid import uuid4

import pytest

from app.graph.workflow import build_procurement_graph
from app.graph.review import (
    resume_procurement_review,
    _validate_review_data,
)
from app.services.vendor_comparator import compare_vendors


def sample_state():
    requirement_result = {
        "filename": "requirement.pdf",
        "field_sources": {},
        "requirements": {
            "product_name": "Business Laptop",
            "minimum_ram_gb": 16,
            "minimum_storage_gb": 512,
            "required_processor": (
                "Intel Core i5, 12th generation or equivalent or better"
            ),
            "maximum_budget": 65000,
            "minimum_warranty_months": 24,
            "maximum_delivery_days": 14,
            "additional_requirements": [
                "Wi-Fi 6 connectivity.",
                "Windows 11 Pro operating system.",
                "Minimum one-year manufacturer support.",
            ],
        },
    }

    vendor_result = {
        "filename": "vendor.pdf",
        "total_vendors": 1,
        "vendors": [
            {
                "vendor": {
                    "vendor_name": "Alpha Technologies",
                    "product_name": "Business Laptop",
                    "quotation_amount": 62000,
                    "warranty_months": 24,
                    "delivery_days": 10,
                    "payment_terms": "50% advance, 50% on delivery",
                    "technical_specifications": {
                        "RAM": "16 GB",
                        "Storage": "512 GB SSD",
                        "Processor": "Intel Core i5-1335U",
                        "Operating System": "Windows 11 Pro",
                        "Wi-Fi": "Wi-Fi 6",
                    },
                },
                "field_sources": {},
            }
        ],
    }

    comparison_result = compare_vendors(
        requirement_result,
        vendor_result,
    )

    return {
        "requirement_result": requirement_result,
        "vendor_result": vendor_result,
        "comparison_result": comparison_result,
    }


def test_workflow_pauses_for_human_review():
    graph = build_procurement_graph()
    thread_id = str(uuid4())

    result = graph.invoke(
        sample_state(),
        config={"configurable": {"thread_id": thread_id}},
    )

    assert result.get("__interrupt__")
    assert result["final_result"]["vendors"][0]["overall_status"] == "Unknown"
    assert result["final_result"]["vendors"][0]["requires_review"] is True


def test_human_review_request_contains_missing_evidence():
    graph = build_procurement_graph()
    thread_id = str(uuid4())

    result = graph.invoke(
        sample_state(),
        config={"configurable": {"thread_id": thread_id}},
    )

    review_request = result["__interrupt__"][0].value

    assert review_request["message"]
    assert len(review_request["vendors"]) == 1

    vendor = review_request["vendors"][0]

    assert vendor["vendor_name"] == "Alpha Technologies"
    assert any(
        field["evidence_field"] == "manufacturer_support"
        for field in vendor["missing_fields"]
    )


def test_human_evidence_resumes_and_rechecks_workflow():
    thread_id = str(uuid4())
    graph = build_procurement_graph()

    initial_result = graph.invoke(
        sample_state(),
        config={"configurable": {"thread_id": thread_id}},
    )

    assert initial_result.get("__interrupt__")

    review_data = {
        "evidence": [
            {
                "vendor_name": "Alpha Technologies",
                "values": {
                    "manufacturer_support": "1 year manufacturer support"
                },
            }
        ]
    }

    result = resume_procurement_review(
        thread_id=thread_id,
        review_data=review_data,
    )

    assert result["review_status"] == "completed"
    assert result["review_required"] is False

    vendor = result["final_result"]["vendors"][0]

    assert vendor["overall_status"] == "Pass"
    assert vendor["requires_review"] is False

    assert (
        result["human_review_result"]["evidence"][0]["vendor_name"]
        == "Alpha Technologies"
    )


def test_rejects_unknown_vendor():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        }
    ]

    review_data = {
        "evidence": [
            {
                "vendor_name": "Unknown Vendor",
                "values": {
                    "manufacturer_support": "1 year support"
                },
            }
        ]
    }

    with pytest.raises(ValueError, match="Vendor is not pending review"):
        _validate_review_data(review_data, pending_vendors)


def test_rejects_unrequested_evidence_field():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        }
    ]

    review_data = {
        "evidence": [
            {
                "vendor_name": "Alpha Technologies",
                "values": {
                    "warranty_months": 36
                },
            }
        ]
    }

    with pytest.raises(ValueError, match="was not requested"):
        _validate_review_data(review_data, pending_vendors)


def test_rejects_duplicate_vendor_evidence():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        }
    ]

    review_data = {
        "evidence": [
            {
                "vendor_name": "Alpha Technologies",
                "values": {
                    "manufacturer_support": "1 year support"
                },
            },
            {
                "vendor_name": "Alpha Technologies",
                "values": {
                    "manufacturer_support": "2 years support"
                },
            },
        ]
    }

    with pytest.raises(ValueError, match="Duplicate evidence"):
        _validate_review_data(review_data, pending_vendors)


def test_rejects_empty_evidence():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        }
    ]

    with pytest.raises(ValueError, match="non-empty evidence list"):
        _validate_review_data(
            {"evidence": []},
            pending_vendors,
        )


def test_rejects_invalid_evidence_value():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        }
    ]

    review_data = {
        "evidence": [
            {
                "vendor_name": "Alpha Technologies",
                "values": {
                    "manufacturer_support": "   "
                },
            }
        ]
    }

    with pytest.raises(ValueError, match="Invalid evidence value"):
        _validate_review_data(review_data, pending_vendors)


def test_partial_evidence_submission_is_allowed():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        },
        {
            "vendor_name": "Gamma Computers",
            "missing_fields": [
                {"evidence_field": "warranty_months"}
            ],
        },
    ]

    review_data = {
        "evidence": [
            {
                "vendor_name": "Alpha Technologies",
                "values": {
                    "manufacturer_support": "1 year support"
                },
            }
        ]
    }

    result = _validate_review_data(
        review_data,
        pending_vendors,
    )

    assert len(result["evidence"]) == 1
    assert result["evidence"][0]["vendor_name"] == "Alpha Technologies"


def test_failed_vendor_is_not_eligible_for_review():
    pending_vendors = [
        {
            "vendor_name": "Alpha Technologies",
            "missing_fields": [
                {"evidence_field": "manufacturer_support"}
            ],
        }
    ]

    review_data = {
        "evidence": [
            {
                "vendor_name": "Beta Systems",
                "values": {
                    "ram": "16 GB"
                },
            }
        ]
    }

    with pytest.raises(ValueError, match="Vendor is not pending review"):
        _validate_review_data(review_data, pending_vendors)


def test_original_vendor_data_is_not_modified():
    state = sample_state()

    original_warranty = (
        state["vendor_result"]["vendors"][0]["vendor"]["warranty_months"]
    )

    compare_vendors(
        state["requirement_result"],
        state["vendor_result"],
        evidence_overrides={
            "Alpha Technologies": {
                "manufacturer_support": "1 year manufacturer support"
            }
        },
    )

    assert (
        state["vendor_result"]["vendors"][0]["vendor"]["warranty_months"]
        == original_warranty
    )


def test_workflow_preserves_evidence_across_multiple_review_rounds():
    thread_id = str(uuid4())
    state = sample_state()

    # Create two Unknown criteria: manufacturer support and warranty.
    state["vendor_result"]["vendors"][0]["vendor"]["warranty_months"] = None

    state["comparison_result"] = compare_vendors(
        state["requirement_result"],
        state["vendor_result"],
    )

    graph = build_procurement_graph()

    # Initial analysis pauses for human review.
    initial_result = graph.invoke(
        state,
        config={"configurable": {"thread_id": thread_id}},
    )

    assert initial_result.get("__interrupt__")

    # First review resolves manufacturer support only.
    first_review = resume_procurement_review(
        thread_id=thread_id,
        review_data={
            "evidence": [
                {
                    "vendor_name": "Alpha Technologies",
                    "values": {
                        "manufacturer_support": "1 year manufacturer support"
                    },
                }
            ]
        },
    )

    assert first_review["review_status"] == "awaiting_evidence"
    assert first_review["review_required"] is True

    # Second review resolves warranty.
    second_review = resume_procurement_review(
        thread_id=thread_id,
        review_data={
            "evidence": [
                {
                    "vendor_name": "Alpha Technologies",
                    "values": {
                        "warranty_months": 24
                    },
                }
            ]
        },
    )

    assert second_review["review_status"] == "completed"
    assert second_review["review_required"] is False

    vendor = second_review["final_result"]["vendors"][0]

    assert vendor["overall_status"] == "Pass"
    assert vendor["requires_review"] is False

    # Read detailed criterion results from the graph checkpoint.
    snapshot = graph.get_state(
        {"configurable": {"thread_id": thread_id}}
    )

    comparison = snapshot.values["comparison_result"]["comparisons"][0]
    criteria = comparison["criteria"]

    manufacturer_criterion = next(
        criterion
        for criterion in criteria
        if criterion["criterion"] == "Minimum one-year manufacturer support."
    )

    warranty_criterion = next(
        criterion
        for criterion in criteria
        if criterion["criterion"] == "minimum_warranty_months"
    )

    assert manufacturer_criterion["status"] == "Pass"
    assert warranty_criterion["status"] == "Pass"

    assert any(
        source.get("source_type") == "human_provided"
        for source in manufacturer_criterion["sources"]
    )

    assert any(
        source.get("source_type") == "human_provided"
        for source in warranty_criterion["sources"]
    )
