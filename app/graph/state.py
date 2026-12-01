
from typing import TypedDict


class ProcurementState(TypedDict, total=False):
    # Input data
    requirement_result: dict
    vendor_result: dict
    comparison_result: dict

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
