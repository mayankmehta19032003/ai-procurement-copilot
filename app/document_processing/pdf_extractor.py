
from pathlib import Path

import pymupdf


def extract_pdf_text(pdf_path: str | Path) -> dict:
    """
    Extract text from a PDF while preserving page numbers.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    try:
        with pymupdf.open(pdf_path) as pdf:
            if pdf.is_encrypted:
                raise ValueError("Encrypted PDF files are not supported.")

            extracted_pages = []

            for page_number, page in enumerate(pdf, start=1):
                page_text = page.get_text("text").strip()

                extracted_pages.append({
                    "page_number": page_number,
                    "text": page_text,
                    "is_empty": not bool(page_text)
                })

            return {
                "filename": pdf_path.name,
                "total_pages": len(pdf),
                "pages": extracted_pages
            }

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            f"Unable to read PDF file: {pdf_path.name}"
        ) from error
