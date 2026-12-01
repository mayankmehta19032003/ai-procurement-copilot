
from uuid import uuid4

from app.graph.workflow import build_procurement_graph
from app.graph.review import resume_procurement_review

from app.graph.review import _validate_review_data


def sample_state():
    return {
        "comparison_result": {
            "comparisons": [
                {
                    "vendor_name": "Alpha Technologies",
                    "overall_status": "Unknown",
                    "requires_review": True,
                    "quotation_amount": 62000,
                    "payment_terms": "50% advance, 50% on delivery",
                    "criteria": [
                        {
                            "criterion": "RAM",
                            "status": "Pass",
                            "details": "16 GB RAM meets the requirement.",
                        },
                        {
                            "criterion": "Budget",
                            "status": "Pass",
                            "details": "Quotation is within budget.",
                        },
                        {
                            "criterion": "Warranty",
                            "status": "Unknown",
                            "details": "Warranty evidence needs verification.",
                        },
                    ],
                }
            ]
        }
    }


def test_workflow_pauses_for_human_review():
    graph = build_procurement_graph()
    thread_id = str(uuid4())

    result = graph.invoke(
        sample_state(),
        config={"configurable": {"thread_id": thread_id}},
    )

    assert result.get("__interrupt__")
    assert result["final_result"]["vendors"][0]["requires_review"] is True


def test_human_review_request_contains_vendor_information():
    graph = build_procurement_graph()
    thread_id = str(uuid4())

    result = graph.invoke(
        sample_state(),
        config={"configurable": {"thread_id": thread_id}},
    )

    review_request = result["__interrupt__"][0].value

    assert review_request["message"]
    assert len(review_request["vendors"]) == 1
    assert (
        review_request["vendors"][0]["vendor_name"]
        == "Alpha Technologies"
    )


def test_human_response_resumes_workflow():
    graph = build_procurement_graph()
    thread_id = str(uuid4())

    initial_result = graph.invoke(
        sample_state(),
        config={"configurable": {"thread_id": thread_id}},
    )

    assert initial_result.get("__interrupt__")

    review_data = {
    "decisions": [
        {
            "vendor_name": "Alpha Technologies",
            "decision": "verified",
            "comments": (
                "Warranty details verified against "
                "the official document."
            ),
        }
    ]
}

    result = resume_procurement_review(
        thread_id=thread_id,
        review_data=review_data,
    )

    assert result["review_status"] == "completed"
    assert result["human_review_result"] == review_data
    assert result["review_required"] is False


import pytest


PENDING_VENDORS = [
    {"vendor_name": "Alpha Technologies"},
    {"vendor_name": "Gamma Computers"},
]


def test_rejects_unknown_vendor():
    review_data = {
        "decisions": [
            {
                "vendor_name": "Unknown Vendor",
                "decision": "verified",
                "comments": "Checked",
            }
        ]
    }

    with pytest.raises(ValueError, match="Vendor is not pending review"):
        _validate_review_data(review_data, PENDING_VENDORS)


def test_rejects_unsupported_decision():
    review_data = {
        "decisions": [
            {
                "vendor_name": "Alpha Technologies",
                "decision": "approved",
                "comments": "Looks good",
            },
            {
                "vendor_name": "Gamma Computers",
                "decision": "verified",
                "comments": "Checked",
            },
        ]
    }

    with pytest.raises(ValueError, match="Unsupported decision"):
        _validate_review_data(review_data, PENDING_VENDORS)


def test_rejects_duplicate_vendor_decisions():
    review_data = {
        "decisions": [
            {
                "vendor_name": "Alpha Technologies",
                "decision": "verified",
                "comments": "Checked",
            },
            {
                "vendor_name": "Alpha Technologies",
                "decision": "not_verified",
                "comments": "Not confirmed",
            },
        ]
    }

    with pytest.raises(ValueError, match="Duplicate review"):
        _validate_review_data(review_data, PENDING_VENDORS)


def test_rejects_missing_vendor_decision():
    review_data = {
        "decisions": [
            {
                "vendor_name": "Alpha Technologies",
                "decision": "verified",
                "comments": "Checked",
            }
        ]
    }

    with pytest.raises(ValueError, match="Missing review decisions"):
        _validate_review_data(review_data, PENDING_VENDORS)


def test_rejects_non_string_decision():
    review_data = {
        "decisions": [
            {
                "vendor_name": "Alpha Technologies",
                "decision": ["verified"],
                "comments": "Checked",
            },
            {
                "vendor_name": "Gamma Computers",
                "decision": "verified",
                "comments": "Checked",
            },
        ]
    }

    with pytest.raises(ValueError, match="Unsupported decision"):
        _validate_review_data(review_data, PENDING_VENDORS)