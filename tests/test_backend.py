
import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create an isolated API test environment."""

    monkeypatch.setattr(backend, "UPLOAD_DIR", tmp_path)
    backend.jobs.clear()

    with TestClient(backend.app) as test_client:
        yield test_client

    backend.jobs.clear()


def valid_pdf():
    """Return minimal PDF-like test content."""
    return b"%PDF-1.4\nMock PDF content\n"


def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "API is running" in response.json()["message"]


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_analysis_accepts_valid_pdfs(client, monkeypatch):
    monkeypatch.setattr(
        backend,
        "run_procurement_analysis",
        lambda **kwargs: {"review_required": True},
    )

    response = client.post(
        "/api/procurement/analyze",
        files={
            "requirement_pdf": (
                "requirements.pdf",
                valid_pdf(),
                "application/pdf",
            ),
            "vendor_pdf": (
                "vendors.pdf",
                valid_pdf(),
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "queued"
    assert data["thread_id"] in backend.jobs

    # TestClient executes background tasks before returning.
    assert backend.jobs[data["thread_id"]]["status"] == "awaiting_review"


def test_analysis_rejects_non_pdf_file(client):
    response = client.post(
        "/api/procurement/analyze",
        files={
            "requirement_pdf": (
                "requirements.txt",
                b"Some text",
                "text/plain",
            ),
            "vendor_pdf": (
                "vendors.pdf",
                valid_pdf(),
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only PDF files are accepted."


def test_analysis_rejects_invalid_pdf_signature(client):
    response = client.post(
        "/api/procurement/analyze",
        files={
            "requirement_pdf": (
                "requirements.pdf",
                b"This is not a PDF",
                "application/pdf",
            ),
            "vendor_pdf": (
                "vendors.pdf",
                valid_pdf(),
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "The uploaded file is not a valid PDF."
    )


def test_analysis_rejects_empty_pdf(client):
    response = client.post(
        "/api/procurement/analyze",
        files={
            "requirement_pdf": (
                "requirements.pdf",
                b"",
                "application/pdf",
            ),
            "vendor_pdf": (
                "vendors.pdf",
                valid_pdf(),
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded PDF is empty."


def test_analysis_rejects_oversized_pdf(client):
    oversized_pdf = b"%PDF-1.4\n" + (
        b"A" * (backend.MAX_FILE_SIZE + 1)
    )

    response = client.post(
        "/api/procurement/analyze",
        files={
            "requirement_pdf": (
                "requirements.pdf",
                oversized_pdf,
                "application/pdf",
            ),
            "vendor_pdf": (
                "vendors.pdf",
                valid_pdf(),
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 413


def test_get_unknown_procurement_returns_404(client):
    response = client.get("/api/procurement/unknown-id")

    assert response.status_code == 404


def test_review_rejected_when_job_is_not_waiting(client):
    thread_id = "test-thread"

    backend.jobs[thread_id] = {
        "thread_id": thread_id,
        "status": "processing",
        "result": {},
        "error": None,
    }

    response = client.post(
        f"/api/procurement/{thread_id}/review",
        json={
            "decisions": [
                {
                    "vendor_name": "Alpha Technologies",
                    "decision": "verified",
                    "comments": "Checked",
                }
            ]
        },
    )

    assert response.status_code == 409


def test_review_resumes_workflow(client, monkeypatch):
    thread_id = "test-thread"

    backend.jobs[thread_id] = {
        "thread_id": thread_id,
        "status": "awaiting_review",
        "result": {"review_required": True},
        "error": None,
    }

    expected_result = {
        "review_status": "completed",
        "human_review_result": {
            "decisions": [
                {
                    "vendor_name": "Alpha Technologies",
                    "decision": "verified",
                    "comments": "Checked",
                }
            ]
        },
        "review_required": False,
        "final_result": {"total_vendors": 1, "vendors": []},
    }

    monkeypatch.setattr(
        backend,
        "resume_procurement_review",
        lambda **kwargs: expected_result,
    )

    response = client.post(
        f"/api/procurement/{thread_id}/review",
        json={
            "decisions": [
                {
                    "vendor_name": "Alpha Technologies",
                    "decision": "verified",
                    "comments": "Checked",
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["review_status"] == "completed"
    assert response.json()["review_required"] is False


def test_review_rejects_unsupported_decision(client):
    thread_id = "test-thread"

    backend.jobs[thread_id] = {
        "thread_id": thread_id,
        "status": "awaiting_review",
        "result": {},
        "error": None,
    }

    response = client.post(
        f"/api/procurement/{thread_id}/review",
        json={
            "decisions": [
                {
                    "vendor_name": "Alpha Technologies",
                    "decision": "approved",
                    "comments": "Looks good",
                }
            ]
        },
    )

    assert response.status_code == 422


def test_review_returns_400_for_invalid_review_data(
    client,
    monkeypatch,
):
    thread_id = "test-thread"

    backend.jobs[thread_id] = {
        "thread_id": thread_id,
        "status": "awaiting_review",
        "result": {},
        "error": None,
    }

    def raise_validation_error(**kwargs):
        raise ValueError("Vendor is not pending review.")

    monkeypatch.setattr(
        backend,
        "resume_procurement_review",
        raise_validation_error,
    )

    response = client.post(
        f"/api/procurement/{thread_id}/review",
        json={
            "decisions": [
                {
                    "vendor_name": "Unknown Vendor",
                    "decision": "verified",
                    "comments": "Checked",
                }
            ]
        },
    )

    assert response.status_code == 400
    assert "Vendor is not pending review" in response.json()["detail"]



def test_review_returns_404_for_unknown_job(client):
    response = client.post(
        "/api/procurement/unknown-id/review",
        json={
            "decisions": [
                {
                    "vendor_name": "Alpha Technologies",
                    "decision": "verified",
                    "comments": "Checked",
                }
            ]
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Procurement analysis not found."


def test_background_analysis_failure_updates_job_status(
    tmp_path,
    monkeypatch,
):
    thread_id = "failed-analysis-test"

    backend.jobs[thread_id] = {
        "thread_id": thread_id,
        "status": "queued",
        "result": None,
        "error": None,
    }

    def raise_analysis_error(**kwargs):
        raise RuntimeError("Simulated analysis failure")

    monkeypatch.setattr(
        backend,
        "run_procurement_analysis",
        raise_analysis_error,
    )

    backend.run_analysis_task(
        thread_id,
        tmp_path / "requirements.pdf",
        tmp_path / "vendors.pdf",
    )

    assert backend.jobs[thread_id]["status"] == "failed"
    assert backend.jobs[thread_id]["error"] == (
        "Analysis failed. Check the backend logs for details."
    )
