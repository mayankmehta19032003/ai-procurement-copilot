
from pathlib import Path

from app.document_processing.pdf_extractor import extract_pdf_text
from app.services.vendor_extractor import extract_vendors


def process_vendor_pdf(pdf_path: str | Path) -> dict:
    """
    Extract vendor information from a quotation PDF.

    Steps:
    1. Extract text from the PDF.
    2. Extract and validate vendor information.
    3. Return document metadata and vendor records.
    """

    # Step 1: Extract PDF text.
    extraction_result = extract_pdf_text(pdf_path)

    # Step 2: Extract structured vendor information.
    vendor_result = extract_vendors(extraction_result)

    # Step 3: Combine document metadata and vendor information.
    return {
        "filename": extraction_result["filename"],
        "total_pages": extraction_result["total_pages"],
        **vendor_result
    }
