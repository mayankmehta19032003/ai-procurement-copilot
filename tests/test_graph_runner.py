
import pytest
from unittest.mock import patch

from app.graph.runner import run_procurement_analysis


@patch("app.graph.runner.build_procurement_graph")
@patch("app.graph.runner.compare_vendors")
@patch("app.graph.runner.process_vendor_pdf")
@patch("app.graph.runner.process_requirement_pdf")
def test_run_procurement_analysis_success(
    mock_requirement,
    mock_vendor,
    mock_compare,
    mock_graph,
):
    requirement_result = {
        "requirements": {"maximum_budget": 65000}
    }

    vendor_result = {
        "total_vendors": 1,
        "vendors": [{"vendor": {"vendor_name": "Alpha"}}],
    }

    comparison_result = {
        "comparisons": [{"vendor_name": "Alpha"}]
    }

    graph_result = {
        "compliance_result": {"vendors": []},
        "commercial_result": {"vendors": []},
        "risk_result": {"vendors": []},
        "final_result": {
            "total_vendors": 1,
            "vendors": [],
        },
    }

    mock_requirement.return_value = requirement_result
    mock_vendor.return_value = vendor_result
    mock_compare.return_value = comparison_result
    mock_graph.return_value.invoke.return_value = graph_result

    result = run_procurement_analysis(
        requirement_pdf="requirement.pdf",
        vendor_pdf="vendors.pdf",
    )

    mock_requirement.assert_called_once_with("requirement.pdf")
    mock_vendor.assert_called_once_with("vendors.pdf")

    mock_compare.assert_called_once_with(
        requirement_result=requirement_result,
        vendor_result=vendor_result,
    )

    mock_graph.return_value.invoke.assert_called_once()

    assert result["requirements"] == requirement_result
    assert result["vendor_extraction"] == vendor_result
    assert result["comparison"] == comparison_result
    assert result["final_result"] == graph_result["final_result"]
    assert result["review_required"] is False
    assert result["review_request"] is None


@patch("app.graph.runner.process_requirement_pdf")
def test_runner_stops_if_requirement_extraction_fails(
    mock_requirement,
):
    mock_requirement.side_effect = ValueError("Invalid requirement PDF")

    with pytest.raises(ValueError, match="Invalid requirement PDF"):
        run_procurement_analysis("requirement.pdf", "vendors.pdf")


@patch("app.graph.runner.build_procurement_graph")
@patch("app.graph.runner.compare_vendors")
@patch("app.graph.runner.process_vendor_pdf")
@patch("app.graph.runner.process_requirement_pdf")
def test_runner_rejects_invalid_graph_result(
    mock_requirement,
    mock_vendor,
    mock_compare,
    mock_graph,
):
    mock_requirement.return_value = {}
    mock_vendor.return_value = {}
    mock_compare.return_value = {}

    mock_graph.return_value.invoke.return_value = {
        "compliance_result": {},
    }

    with pytest.raises(
        RuntimeError,
        match="commercial_result",
    ):
        run_procurement_analysis(
            "requirement.pdf",
            "vendors.pdf",
        )
