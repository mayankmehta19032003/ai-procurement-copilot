
from pathlib import Path

import pymupdf


OUTPUT_DIR = Path("data/demo")


def create_pdf(filename: str, pages: list[str]) -> None:
    """Create searchable PDFs and verify that text fits on every page."""

    document = pymupdf.open()

    try:
        for page_number, page_text in enumerate(pages, start=1):
            page = document.new_page(width=595, height=842)

            spare_height = page.insert_textbox(
                pymupdf.Rect(50, 50, 545, 790),
                page_text,
                fontsize=9,
                lineheight=1.2,
                fontname="helv",
            )

            if spare_height < 0:
                raise ValueError(
                    f"Text does not fit on page {page_number} "
                    f"of {filename}."
                )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = OUTPUT_DIR / filename
        document.save(output_path)

        print(f"Created: {output_path}")

    finally:
        document.close()


def create_requirement_pdf() -> None:
    content = """
DEMO / MOCK DATA
LAPTOP PROCUREMENT REQUIREMENT DOCUMENT

Document ID: DEMO-REQ-001
Date: 30 November 2026

1. PROCUREMENT OVERVIEW

The organization intends to purchase 50 business laptops
for its employees.

2. PRODUCT REQUIREMENTS

Product: Business Laptop
Minimum RAM: 16 GB
Minimum Storage: 512 GB SSD
Required Processor: Intel Core i5, 12th generation or
equivalent or better.

3. COMMERCIAL REQUIREMENTS

Maximum Budget: INR 65,000 per laptop
Minimum Warranty: 24 months
Maximum Delivery Period: 14 calendar days

4. ADDITIONAL REQUIREMENTS

- Wi-Fi 6 connectivity.
- Windows 11 Pro operating system.
- Minimum one-year manufacturer support.

5. EVALUATION NOTE

All vendors must be evaluated against the stated
requirements.

Missing or unclear information must be marked UNKNOWN
and sent for human review.

A vendor must not be rejected solely because information
is missing.

This document is fictional and intended only for software
testing and demonstration.
"""

    create_pdf("demo_requirement.pdf", [content])


def create_vendor_quotations_pdf() -> None:
    vendors = [
        """
DEMO / MOCK DATA
VENDOR QUOTATION

Vendor: Alpha Technologies
Quotation ID: ALPHA-001
Date: 30 November 2026

Product: Business Laptop

Technical Specifications:
RAM: 16 GB
Storage: 512 GB SSD
Processor: Intel Core i5-1335U
Operating System: Windows 11 Pro
Connectivity: Wi-Fi 6

Commercial Information:
Unit Price: INR 62,000
Warranty: 24 months
Delivery: 10 calendar days
Payment Terms: 50% advance, 50% on delivery

Quotation validity: 30 days.

This is fictional demonstration data.
""",
        """
DEMO / MOCK DATA
VENDOR QUOTATION

Vendor: Beta Systems
Quotation ID: BETA-001
Date: 30 November 2026

Product: Business Laptop

Technical Specifications:
RAM: 8 GB
Storage: 512 GB SSD
Processor: Intel Core i5-1235U
Operating System: Windows 11 Pro
Connectivity: Wi-Fi 6

Commercial Information:
Unit Price: INR 59,000
Warranty: 36 months
Delivery: 7 calendar days
Payment Terms: 100% advance

Quotation validity: 30 days.

This is fictional demonstration data.
""",
        """
DEMO / MOCK DATA
VENDOR QUOTATION

Vendor: Gamma Computers
Quotation ID: GAMMA-001
Date: 30 November 2026

Product: Business Laptop

Technical Specifications:
RAM: 16 GB
Storage: 1 TB SSD
Processor: AMD Ryzen 5 7530U
Operating System: Windows 11 Pro
Connectivity: Wi-Fi 6

Commercial Information:
Unit Price: INR 64,500
Warranty: Not specified
Delivery: 12 calendar days
Payment Terms: 30 days credit

Quotation validity: 30 days.

This is fictional demonstration data.
""",
        """
DEMO / MOCK DATA
VENDOR QUOTATION

Vendor: Delta Technologies
Quotation ID: DELTA-001
Date: 30 November 2026

Product: Business Laptop

Technical Specifications:
RAM: 32 GB
Storage: 1 TB SSD
Processor: Intel Core i7-1355U
Operating System: Windows 11 Pro
Connectivity: Wi-Fi 6

Commercial Information:
Unit Price: INR 68,000
Warranty: 36 months
Delivery: 20 calendar days
Payment Terms: 50% advance, 50% on delivery

Quotation validity: 30 days.

This is fictional demonstration data.
""",
    ]

    create_pdf("demo_vendor_quotations.pdf", vendors)


def main() -> None:
    create_requirement_pdf()
    create_vendor_quotations_pdf()

    print("\nDemo documents created successfully.")


if __name__ == "__main__":
    main()
