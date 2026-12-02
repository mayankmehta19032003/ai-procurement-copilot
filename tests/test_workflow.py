
from app.graph.workflow import build_procurement_graph
from uuid import uuid4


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
                },
                {
                    "vendor_name": "Beta Systems",
                    "quotation_amount": 59000,
                    "payment_terms": "100% advance",
                    "overall_status": "Fail",
                    "requires_review": True,
                    "criteria": [
                        {
                            "criterion": "RAM",
                            "status": "Fail",
                        },
                        {
                            "criterion": "Budget",
                            "status": "Pass",
                        },
                    ],
                },
            ]
        }
    }


def test_procurement_graph_runs_all_parallel_branches():
    graph = build_procurement_graph()

    result = graph.invoke(
    sample_state(),
    config={
        "configurable": {
            "thread_id": str(uuid4())
        }
    },
)

    assert "compliance_result" in result
    assert "commercial_result" in result
    assert "risk_result" in result
    assert "final_result" in result

    assert result["final_result"]["total_vendors"] == 2

    vendor_names = [
        vendor["vendor_name"]
        for vendor in result["final_result"]["vendors"]
    ]

    assert vendor_names == ["Alpha Technologies", "Beta Systems"]


def test_procurement_graph_preserves_vendor_statuses():
    graph = build_procurement_graph()

    result = graph.invoke(
    sample_state(),
    config={
        "configurable": {
            "thread_id": str(uuid4())
        }
    },
)

    vendors = result["final_result"]["vendors"]

    assert vendors[0]["overall_status"] == "Unknown"
    assert vendors[0]["requires_review"] is True

    assert vendors[1]["overall_status"] == "Fail"
    assert vendors[1]["requires_review"] is False


def test_procurement_graph_returns_all_analysis_results():
    graph = build_procurement_graph()

    result = graph.invoke(
    sample_state(),
    config={
        "configurable": {
            "thread_id": str(uuid4())
        }
    },
)

    assert len(result["compliance_result"]["vendors"]) == 2
    assert len(result["commercial_result"]["vendors"]) == 2
    assert len(result["risk_result"]["vendors"]) == 2
