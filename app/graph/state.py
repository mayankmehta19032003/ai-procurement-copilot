
from typing import TypedDict


class ProcurementState(TypedDict, total=False):
    # Original extracted input data
    requirement_result: dict
    vendor_result: dict

    # Vendor comparison
    comparison_result: dict

    # Human-provided evidence
    evidence_overrides: dict

    # Independent analysis outputs
    compliance_result: dict
    commercial_result: dict
    risk_result: dict

    # Combined analysis
    final_result: dict

    # Human-in-the-loop review
    review_request: dict
    human_review_result: dict
    review_status: str

