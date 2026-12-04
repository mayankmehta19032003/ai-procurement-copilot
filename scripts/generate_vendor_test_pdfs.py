import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data/benchmark/test_vendors"
GROUND_TRUTH = ROOT / "data/benchmark/test_vendors_ground_truth.json"

CASES = [
    {
        "vendor_name": "Layout One Technologies",
        "product_name": "Business Laptop",
        "quotation_amount": 61000,
        "warranty_months": 24,
        "delivery_days": 10,
        "payment_terms": "50% advance, 50% on delivery",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-1335U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "VENDOR: Layout One Technologies",
            "PRODUCT: Business Laptop",
            "RAM: 16 GB",
            "STORAGE: 512 GB SSD",
            "PROCESSOR: Intel Core i5-1335U",
            "OPERATING SYSTEM: Windows 11 Pro",
            "CONNECTIVITY: Wi-Fi 6",
            "PRICE: INR 61,000",
            "WARRANTY: 24 months",
            "DELIVERY: 10 calendar days",
            "PAYMENT TERMS: 50% advance, 50% on delivery"
        ]
    },
    {
        "vendor_name": "Layout Two Systems",
        "product_name": "Business Laptop",
        "quotation_amount": 62500,
        "warranty_months": 36,
        "delivery_days": 14,
        "payment_terms": "Net 30 days",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "1 TB SSD",
            "Processor": "Intel Core i5-1340P",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "QUOTATION SUMMARY",
            "Supplier: Layout Two Systems",
            "Payment: Net 30 days",
            "Total payable: Rs. 62,500",
            "",
            "Product supplied: Business Laptop",
            "Technical details:",
            "Processor - Intel Core i5-1340P",
            "Storage - 1 TB SSD",
            "Connectivity - Wi-Fi 6",
            "Memory - 16 GB RAM",
            "OS - Windows 11 Pro",
            "",
            "Delivery commitment: 14 calendar days",
            "Warranty coverage: 36 months"
        ]
    },
    {
        "vendor_name": "Layout Three Enterprises",
        "product_name": "Business Laptop",
        "quotation_amount": 58999.50,
        "warranty_months": 24,
        "delivery_days": 7,
        "payment_terms": "100% advance",
        "technical_specifications": {
            "RAM": "8 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-1235U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "Commercial Offer",
            "Layout Three Enterprises",
            "Business Laptop",
            "Amount: INR 58,999.50 (excluding optional accessories)",
            "Memory installed: 8 GB",
            "Drive: 512 GB Solid State Drive",
            "CPU: Intel Core i5-1235U",
            "Wireless: Wi-Fi 6",
            "Software: Windows 11 Pro",
            "Warranty period: Two years",
            "Dispatch and delivery: Within 7 days",
            "Payment condition: 100% advance"
        ]
    },
    {
        "vendor_name": "Layout Four Solutions",
        "product_name": "Business Laptop",
        "quotation_amount": 64000,
        "warranty_months": 12,
        "delivery_days": 21,
        "payment_terms": "50% advance, balance before dispatch",
        "technical_specifications": {
            "RAM": "32 GB",
            "Storage": "1 TB SSD",
            "Processor": "AMD Ryzen 7 7730U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "LAYOUT FOUR SOLUTIONS",
            "Offer for Business Laptop",
            "Commercials",
            "Price per unit: INR 64,000",
            "Warranty: 1 year",
            "Lead time: 3 weeks",
            "Payment terms: 50% advance, balance before dispatch",
            "",
            "Configuration",
            "32 GB RAM",
            "1 TB SSD storage",
            "AMD Ryzen 7 7730U processor",
            "Windows 11 Pro",
            "Wi-Fi 6 wireless connectivity"
        ]
    },
    {
        "vendor_name": "Layout Five Technologies",
        "product_name": "Business Laptop",
        "quotation_amount": 60000,
        "warranty_months": 24,
        "delivery_days": 10,
        "payment_terms": "Net 15 days",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-13420H",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "LAYOUT FIVE TECHNOLOGIES - BUSINESS LAPTOP OFFER",
            "This offer is valid for 30 days.",
            "The supplier provides installation assistance.",
            "Customer support is available Monday to Friday.",
            "Quoted amount: INR 60,000",
            "Product: Business Laptop",
            "Configuration: Intel Core i5-13420H processor, 16 GB RAM,",
            "512 GB SSD, Windows 11 Pro and Wi-Fi 6 connectivity.",
            "Warranty coverage: 24 months from invoice date.",
            "Delivery commitment: 10 calendar days.",
            "Payment: Net 15 days."
        ]
    },
    {
        "vendor_name": "Layout Six Systems",
        "product_name": "Business Laptop",
        "quotation_amount": 61500,
        "warranty_months": None,
        "delivery_days": 8,
        "payment_terms": "100% on delivery",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-1335U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "Supplier: Layout Six Systems",
            "Item: Business Laptop",
            "Price: INR 61,500",
            "Delivery: 8 days",
            "Payment: 100% on delivery",
            "Specifications:",
            "RAM: 16 GB",
            "Storage: 512 GB SSD",
            "Processor: Intel Core i5-1335U",
            "OS: Windows 11 Pro",
            "Wireless: Wi-Fi 6",
            "Support information is available on request."
        ]
    },
    {
        "vendor_name": "Layout Seven Computers",
        "product_name": "Business Laptop",
        "quotation_amount": 63000,
        "warranty_months": 36,
        "delivery_days": None,
        "payment_terms": "50% advance, 50% after installation",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "1 TB SSD",
            "Processor": "Intel Core i7-1355U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "LAYOUT SEVEN COMPUTERS",
            "Quotation: Business Laptop",
            "Price INR 63,000",
            "Warranty: 3 years",
            "Delivery schedule will be mutually agreed after order confirmation.",
            "Payment: 50% advance and 50% after installation.",
            "Technical specifications:",
            "Memory: 16 GB RAM",
            "Storage capacity: 1 TB SSD",
            "Processor: Intel Core i7-1355U",
            "Operating system: Windows 11 Pro",
            "Connectivity: Wi-Fi 6"
        ]
    },
    {
        "vendor_name": "Layout Eight Enterprises",
        "product_name": "Business Laptop",
        "quotation_amount": 60500,
        "warranty_months": 24,
        "delivery_days": 12,
        "payment_terms": "Net 30 days",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-1340P",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "TECHNICAL AND COMMERCIAL PROPOSAL",
            "Vendor: Layout Eight Enterprises",
            "Product: Business Laptop",
            "Commercial value per unit: Rs. 60,500",
            "Payment terms: Net 30 days",
            "Technical configuration:",
            "The proposed unit contains 16 GB of RAM.",
            "A 512 GB SSD is included for storage.",
            "The CPU is an Intel Core i5-1340P.",
            "The operating system supplied is Windows 11 Pro.",
            "Wireless connectivity is provided through Wi-Fi 6.",
            "Warranty is valid for 24 months.",
            "The committed delivery period is 12 calendar days."
        ]
    },
    {
        "vendor_name": "Layout Nine Technologies",
        "product_name": "Business Laptop",
        "quotation_amount": 62000,
        "warranty_months": 24,
        "delivery_days": 10,
        "payment_terms": "50% advance, 50% on delivery",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-1335U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "Vendor: Layout Nine Technologies",
            "Product: Business Laptop",
            "Price: INR 62,000",
            "Warranty: 24 months",
            "Delivery: 10 days",
            "Payment: 50% advance, 50% on delivery",
            "RAM: 16 GB",
            "Storage: 512 GB SSD",
            "Processor: Intel Core i5-1335U",
            "OS: Windows 11 Pro",
            "Connectivity: Wi-Fi 6",
            "Additional note: An older draft mentioned INR 59,000.",
            "The current signed quotation amount is INR 62,000."
        ]
    },
    {
        "vendor_name": "Layout Ten Systems",
        "product_name": "Business Laptop",
        "quotation_amount": None,
        "warranty_months": 24,
        "delivery_days": 10,
        "payment_terms": "Net 15 days",
        "technical_specifications": {
            "RAM": "16 GB",
            "Storage": "512 GB SSD",
            "Processor": "Intel Core i5-1335U",
            "Operating System": "Windows 11 Pro",
            "Connectivity": "Wi-Fi 6"
        },
        "lines": [
            "Vendor: Layout Ten Systems",
            "Product: Business Laptop",
            "Price in initial summary: INR 61,000",
            "Revised price in commercial schedule: INR 63,000",
            "Both amounts are shown in this document without a clear indication of which is final.",
            "Warranty: 24 months",
            "Delivery: 10 calendar days",
            "Payment: Net 15 days",
            "RAM: 16 GB",
            "Storage: 512 GB SSD",
            "Processor: Intel Core i5-1335U",
            "Operating System: Windows 11 Pro",
            "Connectivity: Wi-Fi 6"
        ]
    }
]


def create_pdf(path, lines):
    pdf = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4

    y = height - 55

    for line in lines:
        if y < 55:
            pdf.showPage()
            y = height - 55

        pdf.setFont("Helvetica", 10)
        pdf.drawString(45, y, line)
        y -= 23

    pdf.save()


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    all_lines = []
    truth = []

    for index, case in enumerate(CASES, start=1):
        filename = f"vendor_{index:02d}.pdf"
        create_pdf(OUTPUT_DIR / filename, case["lines"])

        all_lines.extend([
            f"TEST QUOTATION {index}",
            *case["lines"],
            "",
            "-" * 45,
            ""
        ])

        truth.append({
            key: value
            for key, value in case.items()
            if key != "lines"
        })

    create_pdf(OUTPUT_DIR / "all_vendors.pdf", all_lines)

    with GROUND_TRUTH.open("w", encoding="utf-8") as file:
        json.dump(truth, file, indent=2, ensure_ascii=False)

    print(f"Created {len(CASES)} individual vendor PDFs.")
    print("Created combined PDF: all_vendors.pdf")
    print(f"Ground truth saved to: {GROUND_TRUTH}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
