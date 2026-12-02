from langgraph.types import interrupt

from app.graph.state import ProcurementState
from app.services.vendor_comparator import compare_vendors

COMMERCIAL_KEYWORDS = (
    "budget",
    "price",
    "quotation",
    "cost",
    "warranty",
    "delivery",
    "payment",
)

TECHNICAL_KEYWORDS = (
    "product",
    "ram",
    "memory",
    "storage",
    "processor",
    "wi-fi",
    "wifi",
    "windows",
    "manufacturer support",
    "technical",
)


def _get_comparisons(state: ProcurementState) -> list[dict]:
    """Retrieve and validate vendor comparison results."""

    comparison_result = state.get("comparison_result")

    if not isinstance(comparison_result, dict):
        raise ValueError("Vendor comparison results are missing.")

    comparisons = comparison_result.get("comparisons")

    if not isinstance(comparisons, list):
        raise ValueError("Invalid vendor comparison results.")

    return comparisons


def _get_status(criteria: list[dict]) -> str:
    """Calculate an aggregate status from individual criteria."""

    if not isinstance(criteria, list):
        raise ValueError("Criteria must be a list.")

    if not criteria:
        return "Unknown"

    statuses = []

    for item in criteria:
        if not isinstance(item, dict):
            raise ValueError("Each criterion must be a dictionary.")

        status = item.get("status")

        if status not in ("Pass", "Fail", "Unknown"):
            raise ValueError(f"Invalid criterion status: {status}")

        statuses.append(status)

    if "Fail" in statuses:
        return "Fail"

    if "Unknown" in statuses:
        return "Unknown"

    return "Pass"


def _index_vendors_by_name(
    vendors: list[dict],
    source: str,
) -> dict[str, dict]:
    """Create a vendor lookup and reject missing or duplicate names."""

    if not isinstance(vendors, list) or not vendors:
        raise ValueError(f"{source} vendor results are missing or invalid.")

    indexed_vendors = {}

    for vendor in vendors:
        if not isinstance(vendor, dict):
            raise ValueError(f"Invalid vendor entry in {source} results.")

        vendor_name = vendor.get("vendor_name")

        if not isinstance(vendor_name, str) or not vendor_name.strip():
            raise ValueError(f"Vendor name is missing in {source} results.")

        if vendor_name in indexed_vendors:
            raise ValueError(
                f"Duplicate vendor name in {source} results: {vendor_name}"
            )

        indexed_vendors[vendor_name] = vendor

    return indexed_vendors


def _get_evidence_field(criterion_name: str) -> str | None:
    """Map an unknown criterion to its supported evidence input field."""

    direct_fields = {
        "product_name": "product_name",
        "minimum_ram_gb": "ram",
        "minimum_storage_gb": "storage",
        "processor": "processor",
        "maximum_budget": "quotation_amount",
        "minimum_warranty_months": "warranty_months",
        "maximum_delivery_days": "delivery_days",
    }

    if criterion_name in direct_fields:
        return direct_fields[criterion_name]

    normalized = criterion_name.lower()

    if "wi-fi 6" in normalized or "wifi 6" in normalized:
        return "wifi"

    if "windows 11 pro" in normalized:
        return "operating_system"

    if "manufacturer support" in normalized:
        return "manufacturer_support"

    return None


def _get_missing_fields(criteria: list[dict]) -> list[dict]:
    """Build a focused list of unknown criteria for human review."""

    missing_fields = []

    for criterion in criteria:
        if criterion.get("status") != "Unknown":
            continue

        criterion_name = criterion.get("criterion", "")

        missing_fields.append({
            "criterion": criterion_name,
            "required": criterion.get("required"),
            "current_value": criterion.get("actual"),
            "reason": criterion.get("reason"),
            "evidence_field": _get_evidence_field(criterion_name),
            "sources": criterion.get("sources", []),
        })

    return missing_fields


def _normalize_evidence_value(field_name: str, value):
    """Convert evidence into the type expected by the comparator."""

    numeric_fields = {
        "ram",
        "storage",
        "quotation_amount",
        "warranty_months",
        "delivery_days",
    }

    if value is None or isinstance(value, bool):
        raise ValueError(f"Invalid evidence value for '{field_name}'.")

    if field_name in numeric_fields:
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(
                f"'{field_name}' must be a valid number. "
                "Enter numbers only, without units."
            )

        if not __import__("math").isfinite(number) or number < 0:
            raise ValueError(
                f"'{field_name}' must be a non-negative finite number."
            )

        if field_name in {"ram", "storage", "warranty_months", "delivery_days"}:
            if not number.is_integer():
                raise ValueError(f"'{field_name}' must be a whole number.")
            return int(number)

        return number

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"'{field_name}' must be a non-empty text value."
        )

    return value.strip()


def _apply_unavailable_decisions(
    comparison_result: dict,
    unavailable_by_vendor: dict[str, set[str]],
) -> dict:
    """Mark reviewer-declared unavailable criteria as human-declared failures."""

    for comparison in comparison_result.get("comparisons", []):
        vendor_name = comparison.get("vendor_name")
        unavailable_fields = unavailable_by_vendor.get(vendor_name, set())

        for criterion in comparison.get("criteria", []):
            field_name = _get_evidence_field(criterion.get("criterion", ""))

            if field_name not in unavailable_fields:
                continue

            criterion["status"] = "Fail"
            criterion["reason"] = (
                "The human reviewer marked this evidence as unavailable. "
                "The vendor is excluded from eligibility based on this review decision."
            )
            criterion["sources"] = list(criterion.get("sources") or [])
            decision_source = {
                "source_type": "human_unavailable",
                "description": (
                    "Human reviewer declared that the required evidence "
                    "was unavailable."
                ),
                "evidence_field": field_name,
            }

            if decision_source not in criterion["sources"]:
                criterion["sources"].append(decision_source)

        statuses = [
            item.get("status")
            for item in comparison.get("criteria", [])
        ]

        if "Fail" in statuses:
            comparison["overall_status"] = "Fail"
        elif "Unknown" in statuses:
            comparison["overall_status"] = "Unknown"
        else:
            comparison["overall_status"] = "Pass"

        comparison["requires_review"] = (
            comparison["overall_status"] != "Fail"
            and "Unknown" in statuses
        )

    return comparison_result


def apply_evidence_node(state: ProcurementState) -> dict:
    """Validate human evidence, apply it, and rerun vendor comparison."""

    requirement_result = state.get("requirement_result")
    vendor_result = state.get("vendor_result")
    human_review_result = state.get("human_review_result")
    comparison_result = state.get("comparison_result")

    if not isinstance(requirement_result, dict):
        raise ValueError("Original requirement data is missing.")

    if not isinstance(vendor_result, dict):
        raise ValueError("Original vendor data is missing.")

    if not isinstance(human_review_result, dict):
        raise ValueError("Human review evidence is missing.")

    if not isinstance(comparison_result, dict):
        raise ValueError("Vendor comparison data is missing.")

    evidence_items = human_review_result.get("evidence")

    if not isinstance(evidence_items, list) or not evidence_items:
        raise ValueError("Evidence must contain at least one vendor entry.")

    # Build the fields currently eligible for review.
    pending_fields = {}

    for comparison in _get_comparisons({
        "comparison_result": comparison_result
    }):
        vendor_name = comparison.get("vendor_name")
        criteria = comparison.get("criteria", [])

        if not isinstance(vendor_name, str):
            continue

        # Confirmed failures must never enter human review.
        if _get_status(criteria) == "Fail":
            continue

        missing_fields = _get_missing_fields(criteria)

        if missing_fields:
            pending_fields[vendor_name] = {
                field["evidence_field"]
                for field in missing_fields
                if isinstance(field.get("evidence_field"), str)
            }

    # Preserve evidence from previous review rounds.
    evidence_overrides = {
        name: dict(values)
        for name, values in state.get("evidence_overrides", {}).items()
    }

    # Preserve prior human decisions that evidence was unavailable.
    unavailable_by_vendor = {}
    for comparison in _get_comparisons({
        "comparison_result": comparison_result
    }):
        name = comparison.get("vendor_name")
        for criterion in comparison.get("criteria", []):
            for source in criterion.get("sources") or []:
                if (
                    isinstance(source, dict)
                    and source.get("source_type") == "human_unavailable"
                ):
                    field_name = source.get("evidence_field")
                    if isinstance(name, str) and isinstance(field_name, str):
                        unavailable_by_vendor.setdefault(name, set()).add(field_name)

    # Validate vendor names against original extracted vendor data.
    known_vendors = set()
    for item in vendor_result.get("vendors", []):
        if not isinstance(item, dict):
            continue
        vendor = item.get("vendor", {})
        if isinstance(vendor, dict):
            name = vendor.get("vendor_name")
            if isinstance(name, str):
                known_vendors.add(name)

    submitted_vendors = set()

    for item in evidence_items:
        if not isinstance(item, dict):
            raise ValueError("Invalid vendor evidence entry.")

        vendor_name = item.get("vendor_name")
        values = item.get("values", {})
        unavailable_fields = item.get("unavailable_fields", [])

        if vendor_name not in known_vendors:
            raise ValueError(f"Unknown vendor: {vendor_name}")

        if vendor_name not in pending_fields:
            raise ValueError(
                f"Vendor is not eligible for human review: {vendor_name}"
            )

        if vendor_name in submitted_vendors:
            raise ValueError(
                f"Duplicate evidence submitted for: {vendor_name}"
            )

        if not isinstance(values, dict):
            raise ValueError(f"Evidence values must be an object for {vendor_name}.")

        if not isinstance(unavailable_fields, list):
            raise ValueError(
                f"unavailable_fields must be a list for {vendor_name}."
            )

        if not values and not unavailable_fields:
            raise ValueError(
                f"Provide evidence or mark at least one field unavailable for {vendor_name}."
            )

        allowed_fields = pending_fields[vendor_name]

        normalized_values = {}
        for field_name, value in values.items():
            if field_name not in allowed_fields:
                raise ValueError(
                    f"Field '{field_name}' was not requested for vendor '{vendor_name}'."
                )
            normalized_values[field_name] = _normalize_evidence_value(
                field_name,
                value,
            )

        if len(unavailable_fields) != len(set(unavailable_fields)):
            raise ValueError(
                f"Duplicate unavailable fields submitted for {vendor_name}."
            )

        for field_name in unavailable_fields:
            if field_name not in allowed_fields:
                raise ValueError(
                    f"Field '{field_name}' was not requested for vendor '{vendor_name}'."
                )
            if field_name in normalized_values:
                raise ValueError(
                    f"Field '{field_name}' cannot have a value and be marked unavailable."
                )

        existing_values = evidence_overrides.setdefault(vendor_name, {})
        existing_values.update(normalized_values)

        if unavailable_fields:
            unavailable_by_vendor.setdefault(vendor_name, set()).update(
                unavailable_fields
            )

        submitted_vendors.add(vendor_name)

    # Re-evaluate against original extracted documents using typed values.
    updated_comparison = compare_vendors(
        requirement_result=requirement_result,
        vendor_result=vendor_result,
        evidence_overrides=evidence_overrides,
    )

    # Reapply reviewer-declared unavailable decisions after comparison.
    updated_comparison = _apply_unavailable_decisions(
        updated_comparison,
        unavailable_by_vendor,
    )

    return {
        "evidence_overrides": evidence_overrides,
        "comparison_result": updated_comparison,
    }



def compliance_node(state: ProcurementState) -> dict:
    """Analyze technical compliance for each vendor."""

    comparisons = _get_comparisons(state)
    vendor_results = []

    for vendor in comparisons:
        criteria = vendor.get("criteria", [])

        technical_criteria = [
            item
            for item in criteria
            if any(
                keyword in item.get("criterion", "").lower()
                for keyword in TECHNICAL_KEYWORDS
            )
        ]

        vendor_results.append({
            "vendor_name": vendor.get("vendor_name"),
            "status": _get_status(technical_criteria),
            "criteria": technical_criteria,
        })

    return {
        "compliance_result": {
            "vendors": vendor_results
        }
    }


def commercial_node(state: ProcurementState) -> dict:
    """Analyze price and commercial conditions for each vendor."""

    comparisons = _get_comparisons(state)
    vendor_results = []

    for vendor in comparisons:
        criteria = vendor.get("criteria", [])

        commercial_criteria = [
            item
            for item in criteria
            if any(
                keyword in item.get("criterion", "").lower()
                for keyword in COMMERCIAL_KEYWORDS
            )
        ]

        vendor_results.append({
            "vendor_name": vendor.get("vendor_name"),
            "quotation_amount": vendor.get("quotation_amount"),
            "payment_terms": vendor.get("payment_terms"),
            "status": _get_status(commercial_criteria),
            "criteria": commercial_criteria,
        })

    return {
        "commercial_result": {
            "vendors": vendor_results
        }
    }


def risk_node(state: ProcurementState) -> dict:
    """Identify failed and unknown criteria for each vendor."""

    comparisons = _get_comparisons(state)
    vendor_results = []

    for vendor in comparisons:
        criteria = vendor.get("criteria", [])

        risk_criteria = [
            item
            for item in criteria
            if item.get("status") in ("Fail", "Unknown")
        ]

        vendor_results.append({
            "vendor_name": vendor.get("vendor_name"),
            "overall_status": vendor.get("overall_status"),
            "requires_review": (
                vendor.get("overall_status") != "Fail"
                and any(
                    item.get("status") == "Unknown"
                    for item in criteria
                )
            ),
            "risk_criteria": risk_criteria,
        })

    return {
        "risk_result": {
            "vendors": vendor_results
        }
    }


def combine_node(state: ProcurementState) -> dict:
    """Combine analysis results and validate vendor consistency."""

    compliance = state.get("compliance_result", {}).get("vendors", [])
    commercial = state.get("commercial_result", {}).get("vendors", [])
    risks = state.get("risk_result", {}).get("vendors", [])

    compliance_by_name = _index_vendors_by_name(
        compliance,
        "Compliance",
    )

    commercial_by_name = _index_vendors_by_name(
        commercial,
        "Commercial",
    )

    risks_by_name = _index_vendors_by_name(
        risks,
        "Risk",
    )

    compliance_names = set(compliance_by_name)
    commercial_names = set(commercial_by_name)
    risk_names = set(risks_by_name)

    if not (
        compliance_names == commercial_names == risk_names
    ):
        raise ValueError(
            "Vendor names do not match across the three analysis results."
        )

    final_vendors = []

    for vendor_name, compliance_vendor in compliance_by_name.items():
        commercial_vendor = commercial_by_name[vendor_name]
        risk_vendor = risks_by_name[vendor_name]

        final_vendors.append({
            "vendor_name": vendor_name,
            "overall_status": risk_vendor["overall_status"],
            "requires_review": risk_vendor["requires_review"],
            "compliance": compliance_vendor,
            "commercial": commercial_vendor,
            "risk": risk_vendor,
        })

    return {
        "final_result": {
            "total_vendors": len(final_vendors),
            "vendors": final_vendors,
        }
    }


def human_review_node(state: ProcurementState) -> dict:
    """Pause the workflow and request only missing evidence."""

    comparisons = _get_comparisons(state)
    review_vendors = []

    for vendor in comparisons:
        # A vendor with any confirmed failure must not enter review.
        if vendor.get("overall_status") == "Fail":
            continue

        missing_fields = _get_missing_fields(
            vendor.get("criteria", [])
        )

        if not missing_fields:
            continue

        review_vendors.append({
            "vendor_name": vendor.get("vendor_name"),
            "missing_fields": missing_fields,
        })

    review_request = {
        "message": "Additional vendor information is required.",
        "vendors": review_vendors,
        "instructions": (
            "Provide values for the missing fields. "
            "These values will be treated as human-provided evidence "
            "and evaluated again against the original requirements."
        ),
    }

    review_response = interrupt(review_request)

    return {
        "review_request": review_request,
        "human_review_result": review_response,
        "review_status": "completed",
    }


def route_after_combine(state: ProcurementState) -> str:
    """Decide whether human review is required."""

    vendors = state.get("final_result", {}).get("vendors", [])

    if any(
        vendor.get("requires_review", False)
        and vendor.get("overall_status") != "Fail"
        for vendor in vendors
    ):
        return "human_review"

    return "end"
