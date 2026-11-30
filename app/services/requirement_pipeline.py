
from pathlib import Path

from app.document_processing.pdf_extractor import extract_pdf_text
from app.services.requirement_extractor import (
    extract_procurement_requirements,
)


def process_requirement_pdf(pdf_path: str | Path) -> dict:
    """
    Extract and structure procurement requirements from a PDF.

    Args:
        pdf_path: Path to the procurement requirement PDF.

    Returns:
        Document metadata and structured procurement requirements.
    """

    # Step 1: Extract text from the PDF.
    extraction_result = extract_pdf_text(pdf_path)

    # Step 2: Extract structured procurement requirements.
    requirement_result = extract_procurement_requirements(
        extraction_result
    )

    # Step 3: Combine document metadata and extracted requirements.
    return {
        "filename": extraction_result["filename"],
        "total_pages": extraction_result["total_pages"],
        **requirement_result
    }
