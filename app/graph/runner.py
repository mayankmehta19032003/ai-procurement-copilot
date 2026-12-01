
from pathlib import Path
from uuid import uuid4

from app.services.requirement_pipeline import process_requirement_pdf
from app.services.vendor_pipeline import process_vendor_pdf
from app.services.vendor_comparator import compare_vendors
from app.graph.workflow import build_procurement_graph


def _validate_graph_result(result: dict) -> None:
    """Validate that LangGraph returned the expected output structure."""

    if not isinstance(result, dict):
        raise RuntimeError("LangGraph returned an invalid result.")

    required_sections = (
        "compliance_result",
        "commercial_result",
        "risk_result",
        "final_result",
    )

    for section in required_sections:
        if not isinstance(result.get(section), dict):
            raise RuntimeError(
                f"LangGraph result is missing or has an invalid '{section}' section."
            )


def run_procurement_analysis(
    requirement_pdf: str | Path,
    vendor_pdf: str | Path,
    thread_id: str | None = None,
) -> dict:
    """Run the complete procurement analysis workflow."""

    # Generate a unique ID if the caller hasn't supplied one.
    thread_id = thread_id or str(uuid4())

    # Step 1: Extract procurement requirements.
    requirement_result = process_requirement_pdf(requirement_pdf)

    # Step 2: Extract vendor information.
    vendor_result = process_vendor_pdf(vendor_pdf)

    # Step 3: Compare vendors against requirements.
    comparison_result = compare_vendors(
        requirement_result=requirement_result,
        vendor_result=vendor_result,
    )

    # Step 4: Prepare LangGraph input.
    initial_state = {
        "requirement_result": requirement_result,
        "vendor_result": vendor_result,
        "comparison_result": comparison_result,
    }

    # Step 5: Execute the workflow with checkpoint configuration.
    graph = build_procurement_graph()

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    result = graph.invoke(initial_state, config=config)

    # Step 6: Validate graph output.
    _validate_graph_result(result)

    # Step 7: Check whether human review was requested.
    interrupts = result.get("__interrupt__", [])
    review_required = bool(interrupts)

    review_request = (
        interrupts[0].value
        if review_required
        else None
    )

    return {
        "thread_id": thread_id,
        "requirements": requirement_result,
        "vendor_extraction": vendor_result,
        "comparison": comparison_result,
        "analysis": {
            "compliance": result["compliance_result"],
            "commercial": result["commercial_result"],
            "risk": result["risk_result"],
        },
        "final_result": result["final_result"],
        "review_required": review_required,
        "review_request": review_request,
    }
