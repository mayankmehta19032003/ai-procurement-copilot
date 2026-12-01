
from langgraph.types import Command

from app.graph.workflow import build_procurement_graph


ALLOWED_DECISIONS = {
    "verified",
    "not_verified",
    "needs_more_information",
}


def _validate_review_data(
    review_data: dict,
    pending_vendors: list[dict],
) -> dict:
    if not isinstance(review_data, dict):
        raise ValueError("Review data must be a dictionary.")

    decisions = review_data.get("decisions")

    if not isinstance(decisions, list) or not decisions:
        raise ValueError(
            "Review data must contain a non-empty decisions list."
        )

    pending_names = {
        vendor.get("vendor_name")
        for vendor in pending_vendors
        if isinstance(vendor.get("vendor_name"), str)
        and vendor.get("vendor_name").strip()
    }

    submitted_names = set()

    for item in decisions:
        if not isinstance(item, dict):
            raise ValueError("Each decision must be a dictionary.")

        vendor_name = item.get("vendor_name")
        decision = item.get("decision")
        comments = item.get("comments", "")

        if not isinstance(vendor_name, str) or not vendor_name.strip():
            raise ValueError(
                "Every decision must include a valid vendor_name."
            )

        if vendor_name not in pending_names:
            raise ValueError(
                f"Vendor is not pending review: {vendor_name}"
            )

        if vendor_name in submitted_names:
            raise ValueError(
                f"Duplicate review submitted for: {vendor_name}"
            )

        if not isinstance(decision, str) or decision not in ALLOWED_DECISIONS:
            raise ValueError(f"Unsupported decision: {decision}")

        if not isinstance(comments, str):
            raise ValueError("Comments must be a string.")

        submitted_names.add(vendor_name)

    missing_names = pending_names - submitted_names

    if missing_names:
        raise ValueError(
            f"Missing review decisions for: {', '.join(sorted(missing_names))}"
        )

    return review_data


def resume_procurement_review(
    thread_id: str,
    review_data: dict,
) -> dict:
    if not isinstance(thread_id, str) or not thread_id.strip():
        raise ValueError("A valid thread_id is required.")

    graph = build_procurement_graph()

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # Retrieve the saved workflow state.
    snapshot = graph.get_state(config)

    if not snapshot.values:
        raise ValueError(
            "No paused procurement workflow found for this thread."
        )

    # Ensure the workflow is waiting at the human review node.
    if "human_review" not in snapshot.next:
        raise ValueError(
            "The workflow is not currently waiting for human review."
        )

    # Identify vendors that require human review.
    final_result = snapshot.values.get("final_result", {})

    pending_vendors = [
        vendor
        for vendor in final_result.get("vendors", [])
        if vendor.get("requires_review", False)
    ]

    if not pending_vendors:
        raise ValueError(
            "No vendors are currently pending human review."
        )

    # Validate the submitted human decisions.
    validated_data = _validate_review_data(
        review_data,
        pending_vendors,
    )

    # Resume the paused workflow.
    result = graph.invoke(
        Command(resume=validated_data),
        config=config,
    )

    return {
        "thread_id": thread_id,
        "review_status": result.get("review_status"),
        "human_review_result": result.get("human_review_result"),
        "final_result": result.get("final_result"),
        "review_required": bool(result.get("__interrupt__")),
    }
