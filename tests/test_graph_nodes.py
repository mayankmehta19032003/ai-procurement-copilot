
import pytest

from app.graph.nodes import (
    _get_status,
    compliance_node,
    commercial_node,
    risk_node,
    combine_node,
)


def sample_state():
    return {
        "comparison_result": {
            "comparisons": [
                {
                    "vendor_name": "Alpha Technologies",
                    "quotation_amount": 62000,
                    "payment_terms": "50% advance, 50% on delivery",
                    "overall_status": "Unknown",
                    "requires_review": True,
                    "criteria": [
                        {
                            "criterion": "RAM",
                            "status": "Pass",
                        },
                        {
                            "criterion": "Budget",
                            "status": "Pass",
                        },
                        {
                            "criterion": "Warranty",
                            "status": "Unknown",
                        },
                    ],
                }
            ]
        }
    }


def test_compliance_node_extracts_technical_criteria():
    result = compliance_node(sample_state())

    vendor = result["compliance_result"]["vendors"][0]

    assert vendor["vendor_name"] == "Alpha Technologies"
    assert vendor["status"] == "Pass"
    assert len(vendor["criteria"]) == 1


def test_commercial_node_extracts_commercial_criteria():
    result = commercial_node(sample_state())

    vendor = result["commercial_result"]["vendors"][0]

    assert vendor["vendor_name"] == "Alpha Technologies"
    assert vendor["quotation_amount"] == 62000
    assert vendor["payment_terms"] == "50% advance, 50% on delivery"
    assert vendor["status"] == "Unknown"
    assert len(vendor["criteria"]) == 2


def test_risk_node_identifies_unknown_criteria():
    result = risk_node(sample_state())

    vendor = result["risk_result"]["vendors"][0]

    assert vendor["overall_status"] == "Unknown"
    assert vendor["requires_review"] is True
    assert len(vendor["risk_criteria"]) == 1
    assert vendor["risk_criteria"][0]["criterion"] == "Warranty"


def test_nodes_reject_missing_comparison_results():
    state = {}

    for node in (compliance_node, commercial_node, risk_node):
        with pytest.raises(ValueError):
            node(state)


def test_combine_node_merges_all_analysis_results():
    state = sample_state()

    state.update(compliance_node(state))
    state.update(commercial_node(state))
    state.update(risk_node(state))

    result = combine_node(state)

    assert result["final_result"]["total_vendors"] == 1

    vendor = result["final_result"]["vendors"][0]

    assert vendor["vendor_name"] == "Alpha Technologies"
    assert vendor["overall_status"] == "Unknown"
    assert vendor["requires_review"] is True
    assert "compliance" in vendor
    assert "commercial" in vendor
    assert "risk" in vendor


def test_combine_node_rejects_duplicate_vendor_names():
    state = {
        "compliance_result": {
            "vendors": [
                {"vendor_name": "Alpha Technologies"},
                {"vendor_name": "Alpha Technologies"},
            ]
        },
        "commercial_result": {
            "vendors": [
                {"vendor_name": "Alpha Technologies"}
            ]
        },
        "risk_result": {
            "vendors": [
                {
                    "vendor_name": "Alpha Technologies",
                    "overall_status": "Pass",
                    "requires_review": False,
                }
            ]
        },
    }

    with pytest.raises(ValueError, match="Duplicate vendor name"):
        combine_node(state)


def test_combine_node_rejects_mismatched_vendor_lists():
    state = {
        "compliance_result": {
            "vendors": [
                {"vendor_name": "Alpha Technologies"}
            ]
        },
        "commercial_result": {
            "vendors": [
                {"vendor_name": "Beta Systems"}
            ]
        },
        "risk_result": {
            "vendors": [
                {
                    "vendor_name": "Alpha Technologies",
                    "overall_status": "Pass",
                    "requires_review": False,
                }
            ]
        },
    }

    with pytest.raises(
        ValueError,
        match="Vendor names do not match",
    ):
        combine_node(state)


def test_get_status_rejects_invalid_status():
    criteria = [
        {"criterion": "RAM", "status": "Invalid"}
    ]

    with pytest.raises(ValueError, match="Invalid criterion status"):
        _get_status(criteria)


def test_get_status_rejects_non_dictionary_criterion():
    criteria = ["invalid criterion"]

    with pytest.raises(
        ValueError,
        match="Each criterion must be a dictionary",
    ):
        _get_status(criteria)
