
import logging
from pathlib import Path
from uuid import uuid4
from typing import Any

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.graph.runner import run_procurement_analysis
from app.graph.review import resume_procurement_review


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Procurement Decision Copilot API",
    version="1.0.0",
)

UPLOAD_DIR = Path("data/uploads")
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB per PDF

# Temporary job storage. Records disappear when the API restarts.
jobs: dict[str, dict] = {}


# Fields that require numeric evidence.
INTEGER_FIELDS = {
    "ram",
    "storage",
    "warranty_months",
    "delivery_days",
}

DECIMAL_FIELDS = {
    "quotation_amount",
}

TEXT_FIELDS = {
    "product_name",
    "processor",
    "operating_system",
    "wifi",
    "manufacturer_support",
}


# Request models for human-provided evidence.

class VendorEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vendor_name: str = Field(min_length=1)
    values: dict[str, Any] = Field(default_factory=dict)
    unavailable_fields: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_evidence(self):
        if not self.vendor_name.strip():
            raise ValueError("Vendor name cannot be empty.")

        if not self.values and not self.unavailable_fields:
            raise ValueError(
                "Provide evidence or mark at least one field unavailable."
            )

        if len(self.unavailable_fields) != len(set(self.unavailable_fields)):
            raise ValueError("Duplicate unavailable fields are not allowed.")

        for field_name, value in self.values.items():
            if field_name in self.unavailable_fields:
                raise ValueError(
                    f"Field '{field_name}' cannot have a value "
                    "and be marked unavailable."
                )

            if field_name in INTEGER_FIELDS:
                if (
                    isinstance(value, bool)
                    or not isinstance(value, int)
                    or value < 0
                ):
                    raise ValueError(
                        f"'{field_name}' must be a non-negative whole number."
                    )

            elif field_name in DECIMAL_FIELDS:
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or value < 0
                ):
                    raise ValueError(
                        f"'{field_name}' must be a non-negative number."
                    )

            elif field_name in TEXT_FIELDS:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"'{field_name}' must be non-empty text."
                    )

            else:
                raise ValueError(
                    f"Unsupported evidence field: '{field_name}'."
                )

        for field_name in self.unavailable_fields:
            if field_name not in INTEGER_FIELDS | DECIMAL_FIELDS | TEXT_FIELDS:
                raise ValueError(
                    f"Unsupported unavailable field: '{field_name}'."
                )

        return self


class ProcurementReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence: list[VendorEvidence] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_vendors(self):
        names = [item.vendor_name for item in self.evidence]

        if len(names) != len(set(names)):
            raise ValueError(
                "Each vendor can appear only once in a review submission."
            )

        return self


def run_analysis_task(
    thread_id: str,
    requirement_path: Path,
    vendor_path: Path,
) -> None:
    """Execute procurement analysis in the background."""

    jobs[thread_id]["status"] = "processing"

    try:
        result = run_procurement_analysis(
            requirement_pdf=requirement_path,
            vendor_pdf=vendor_path,
            thread_id=thread_id,
        )

        jobs[thread_id]["result"] = result

        jobs[thread_id]["status"] = (
            "awaiting_review"
            if result.get("review_required")
            else "completed"
        )

    except Exception:
        logger.exception("Procurement analysis failed: %s", thread_id)

        jobs[thread_id]["status"] = "failed"
        jobs[thread_id]["error"] = (
            "Analysis failed. Check the backend logs for details."
        )


async def save_uploaded_pdf(
    upload: UploadFile,
    destination: Path,
) -> None:
    """Validate and save an uploaded PDF without loading it all into memory."""

    if not upload.filename or Path(upload.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted.",
        )

    total_size = 0
    first_chunk = True

    try:
        with destination.open("wb") as output_file:
            while chunk := await upload.read(1024 * 1024):
                if first_chunk:
                    first_chunk = False

                    if not chunk.startswith(b"%PDF-"):
                        raise HTTPException(
                            status_code=400,
                            detail="The uploaded file is not a valid PDF.",
                        )

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Each PDF must be smaller than 20 MB.",
                    )

                output_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty.",
            )

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    finally:
        await upload.close()


@app.get("/")
def home():
    return {
        "message": "AI Procurement Decision Copilot API is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI Procurement Decision Copilot",
    }


@app.post("/api/procurement/analyze", status_code=202)
async def analyze_procurement(
    background_tasks: BackgroundTasks,
    requirement_pdf: UploadFile = File(...),
    vendor_pdf: UploadFile = File(...),
):
    """Accept procurement PDFs and start background analysis."""

    thread_id = str(uuid4())

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    requirement_path = UPLOAD_DIR / f"{thread_id}_requirement.pdf"
    vendor_path = UPLOAD_DIR / f"{thread_id}_vendors.pdf"

    try:
        await save_uploaded_pdf(requirement_pdf, requirement_path)
        await save_uploaded_pdf(vendor_pdf, vendor_path)

    except Exception:
        requirement_path.unlink(missing_ok=True)
        vendor_path.unlink(missing_ok=True)
        raise

    jobs[thread_id] = {
        "thread_id": thread_id,
        "status": "queued",
        "result": None,
        "error": None,
    }

    background_tasks.add_task(
        run_analysis_task,
        thread_id,
        requirement_path,
        vendor_path,
    )

    return {
        "message": "Procurement analysis has been accepted.",
        "thread_id": thread_id,
        "status": "queued",
    }


@app.get("/api/procurement/{thread_id}")
def get_procurement_status(thread_id: str):
    """Retrieve analysis status and results."""

    job = jobs.get(thread_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Procurement analysis not found.",
        )

    return job


@app.post("/api/procurement/{thread_id}/review")
def submit_procurement_review(
    thread_id: str,
    review_request: ProcurementReviewRequest,
):
    """Submit human evidence and resume the paused workflow."""

    job = jobs.get(thread_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Procurement analysis not found.",
        )

    if job["status"] != "awaiting_review":
        raise HTTPException(
            status_code=409,
            detail="This procurement analysis is not waiting for review.",
        )

    review_data = review_request.model_dump(exclude_defaults=True)

    try:
        review_result = resume_procurement_review(
            thread_id=thread_id,
            review_data=review_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    # Preserve the original analysis and add the human review results.
    job["result"].update(review_result)

    job["status"] = (
        "awaiting_review"
        if review_result["review_required"]
        else "completed"
    )

    return {
        "thread_id": thread_id,
        "status": job["status"],
        "review_status": review_result["review_status"],
        "human_review_result": review_result["human_review_result"],
        "final_result": review_result["final_result"],
        "review_required": review_result["review_required"],
    }
