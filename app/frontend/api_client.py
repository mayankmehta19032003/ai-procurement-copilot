
import os

import requests


API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
)

REQUEST_TIMEOUT = 30


def start_analysis(requirement_file, vendor_file):
    """Upload PDFs and start procurement analysis."""

    files = {
        "requirement_pdf": (
            requirement_file.name,
            requirement_file.getvalue(),
            "application/pdf",
        ),
        "vendor_pdf": (
            vendor_file.name,
            vendor_file.getvalue(),
            "application/pdf",
        ),
    }

    response = requests.post(
        f"{API_BASE_URL}/api/procurement/analyze",
        files=files,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()
    return response.json()


def get_analysis_status(thread_id):
    """Retrieve procurement analysis status and results."""

    response = requests.get(
        f"{API_BASE_URL}/api/procurement/{thread_id}",
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()
    return response.json()



def submit_review(thread_id, evidence):
    """Submit human-provided evidence for vendor reevaluation."""

    response = requests.post(
        f"{API_BASE_URL}/api/procurement/{thread_id}/review",
        json={"evidence": evidence},
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()
    return response.json()

