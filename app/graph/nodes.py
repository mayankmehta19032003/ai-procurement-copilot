
from langgraph.types import interrupt

from app.graph.state import ProcurementState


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
            raise ValueError(
                f"Vendor name is missing in {source} results."
            )

        if vendor_name in indexed_vendors:
            raise ValueError(
                f"Duplicate vendor name in {source} results: {vendor_name}"
            )

        indexed_vendors[vendor_name] = vendor

    return indexed_vendors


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
    """Identify failed criteria, unknown criteria and review requirements."""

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
            "requires_review": vendor.get("requires_review", False),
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

    # Preserve the original compliance result order.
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
    """Pause the workflow and request human review."""

    final_result = state.get("final_result", {})
    vendors = final_result.get("vendors", [])

    vendors_requiring_review = [
        vendor
        for vendor in vendors
        if vendor.get("requires_review", False)
    ]

    review_response = interrupt({
        "message": "Human review is required before proceeding.",
        "vendors": vendors_requiring_review,
        "instructions": (
            "Review unresolved criteria and provide your "
            "decision or corrections for each relevant vendor."
        ),
    })

    return {
        "human_review_result": review_response,
        "review_status": "completed",
    }


def route_after_combine(state: ProcurementState) -> str:
    """Decide whether human review is required."""

    vendors = state.get("final_result", {}).get("vendors", [])

    if any(vendor.get("requires_review", False) for vendor in vendors):
        return "human_review"

    return "end"
