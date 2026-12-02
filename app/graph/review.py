
import math

from langgraph.types import Command

from app.graph.workflow import build_procurement_graph


NUMERIC_FIELDS = {
    "ram",
    "storage",
    "quotation_amount",
    "warranty_months",
    "delivery_days",
}


def _validate_review_data(
    review_data: dict,
    pending_vendors: list[dict],
) -> dict:
    """Validate supplied values and unavailable decisions against pending fields."""

    if not isinstance(review_data, dict):
        raise ValueError("Review data must be a dictionary.")

    evidence_items = review_data.get("evidence")
    if not isinstance(evidence_items, list) or not evidence_items:
        raise ValueError("Review data must contain a non-empty evidence list.")

    pending_fields = {}

    for vendor in pending_vendors:
        if not isinstance(vendor, dict):
            continue

        vendor_name = vendor.get("vendor_name")
        if not isinstance(vendor_name, str) or not vendor_name.strip():
            continue

        fields = {
            field.get("evidence_field")
            for field in vendor.get("missing_fields", [])
            if isinstance(field, dict)
            and isinstance(field.get("evidence_field"), str)
        }

        pending_fields[vendor_name] = fields

    submitted_names = set()
    validated_evidence = []

    for item in evidence_items:
        if not isinstance(item, dict):
            raise ValueError("Each evidence entry must be a dictionary.")

        vendor_name = item.get("vendor_name")
        values = item.get("values", {})
        unavailable_fields = item.get("unavailable_fields", [])

        if not isinstance(vendor_name, str) or not vendor_name.strip():
            raise ValueError("Every entry must include a valid vendor_name.")

        if vendor_name not in pending_fields:
            raise ValueError(f"Vendor is not pending review: {vendor_name}")

        if vendor_name in submitted_names:
            raise ValueError(
                f"Duplicate evidence submitted for: {vendor_name}"
            )

        if not isinstance(values, dict):
            raise ValueError(
                f"Evidence values must be an object for {vendor_name}."
            )

        if not isinstance(unavailable_fields, list) or any(
            not isinstance(field, str) or not field.strip()
            for field in unavailable_fields
        ):
            raise ValueError(
                f"unavailable_fields must be a list of field names for {vendor_name}."
            )

        if not values and not unavailable_fields:
            raise ValueError(
                f"Provide evidence or mark at least one field unavailable for {vendor_name}."
            )

        if len(unavailable_fields) != len(set(unavailable_fields)):
            raise ValueError(
                f"Duplicate unavailable fields submitted for {vendor_name}."
            )

        allowed_fields = pending_fields[vendor_name]

        for field_name, value in values.items():
            if field_name not in allowed_fields:
                raise ValueError(
                    f"Field '{field_name}' was not requested for vendor '{vendor_name}'."
                )

            if value is None or isinstance(value, bool):
                raise ValueError(
                    f"Invalid evidence value for '{field_name}'."
                )

            if field_name in NUMERIC_FIELDS:
                if isinstance(value, str):
                    if not value.strip():
                        raise ValueError(
                            f"Invalid evidence value for '{field_name}'."
                        )

                    try:
                        number = float(value)
                    except ValueError:
                        raise ValueError(
                            f"'{field_name}' must be a valid number. Enter numbers only."
                        )
                elif isinstance(value, (int, float)):
                    number = float(value)
                else:
                    raise ValueError(
                        f"'{field_name}' must be a valid number."
                    )

                if not math.isfinite(number) or number < 0:
                    raise ValueError(
                        f"'{field_name}' must be a non-negative finite number."
                    )

                if field_name in {
                    "ram",
                    "storage",
                    "warranty_months",
                    "delivery_days",
                }:
                    if not number.is_integer():
                        raise ValueError(
                            f"'{field_name}' must be a whole number."
                        )

            elif not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Invalid evidence value for '{field_name}': "
                    "must be a non-empty text value."
                )

        for field_name in unavailable_fields:
            if field_name not in allowed_fields:
                raise ValueError(
                    f"Field '{field_name}' was not requested for vendor '{vendor_name}'."
                )

            if field_name in values:
                raise ValueError(
                    f"Field '{field_name}' cannot have a value and be marked unavailable."
                )

        validated_evidence.append({
            "vendor_name": vendor_name,
            "values": values,
            "unavailable_fields": unavailable_fields,
        })

        submitted_names.add(vendor_name)

    # Partial submissions are allowed. Any omitted fields remain Unknown.
    return {"evidence": validated_evidence}


def _get_pending_vendors(snapshot) -> list[dict]:
    """Read the review request from the interrupted LangGraph task."""

    for task in snapshot.tasks:
        for interruption in task.interrupts:
            request = interruption.value

            if isinstance(request, dict):
                vendors = request.get("vendors", [])

                if isinstance(vendors, list):
                    return vendors

    return []


def resume_procurement_review(
    thread_id: str,
    review_data: dict,
) -> dict:
    """Resume a paused workflow with human-provided evidence or decisions."""

    if not isinstance(thread_id, str) or not thread_id.strip():
        raise ValueError("A valid thread_id is required.")

    graph = build_procurement_graph()

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    snapshot = graph.get_state(config)

    if not snapshot.values:
        raise ValueError(
            "No paused procurement workflow found for this thread."
        )

    if "human_review" not in snapshot.next:
        raise ValueError(
            "The workflow is not currently waiting for human review."
        )

    pending_vendors = _get_pending_vendors(snapshot)

    if not pending_vendors:
        raise ValueError(
            "No vendors are currently pending human review."
        )

    validated_data = _validate_review_data(
        review_data,
        pending_vendors,
    )

    result = graph.invoke(
        Command(resume=validated_data),
        config=config,
    )

    review_required = bool(result.get("__interrupt__"))

    return {
        "thread_id": thread_id,
        "review_status": (
            "awaiting_evidence" if review_required else "completed"
        ),
        "human_review_result": result.get("human_review_result"),
        "final_result": result.get("final_result"),
        "review_required": review_required,
    }
