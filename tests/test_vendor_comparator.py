
import pytest

from app.services.vendor_comparator import compare_vendors


@pytest.fixture
def requirement_result():
    return {
        "filename": "demo_requirement.pdf",
        "field_sources": {
            "product_name": [1],
            "minimum_ram_gb": [1],
            "minimum_storage_gb": [1],
            "required_processor": [1],
            "maximum_budget": [1],
            "minimum_warranty_months": [1],
            "maximum_delivery_days": [1],
            "additional_requirements": [1]
        },
        "requirements": {
            "product_name": "Business Laptop",
            "minimum_ram_gb": 16,
            "minimum_storage_gb": 512,
            "required_processor": (
                "Intel Core i5, 12th generation or equivalent or better"
            ),
            "maximum_budget": 65000,
            "minimum_warranty_months": 24,
            "maximum_delivery_days": 14,
            "additional_requirements": [
                "Wi-Fi 6 connectivity.",
                "Windows 11 Pro operating system.",
                "Minimum one-year manufacturer support."
            ]
        }
    }


@pytest.fixture
def vendor_result():
    vendors = [
        {
            "vendor_name": "Alpha Technologies",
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
                "Wi-Fi": "Wi-Fi 6"
            }
        },
        {
            "vendor_name": "Beta Systems",
            "product_name": "Business Laptop",
            "quotation_amount": 59000,
            "warranty_months": 36,
            "delivery_days": 7,
            "payment_terms": "100% advance",
            "technical_specifications": {
                "RAM": "8 GB",
                "Storage": "512 GB SSD",
                "Processor": "Intel Core i5-1235U",
                "Operating System": "Windows 11 Pro",
                "Wi-Fi": "Wi-Fi 6"
            }
        },
        {
            "vendor_name": "Gamma Computers",
            "product_name": "Business Laptop",
            "quotation_amount": 64500,
            "warranty_months": None,
            "delivery_days": 12,
            "payment_terms": "30 days credit",
            "technical_specifications": {
                "RAM": "16 GB",
                "Storage": "1 TB SSD",
                "Processor": "AMD Ryzen 5 7530U",
                "Operating System": "Windows 11 Pro",
                "Wi-Fi": "Wi-Fi 6"
            }
        },
        {
            "vendor_name": "Delta Technologies",
            "product_name": "Business Laptop",
            "quotation_amount": 68000,
            "warranty_months": 36,
            "delivery_days": 20,
            "payment_terms": "50% advance, 50% on delivery",
            "technical_specifications": {
                "RAM": "32 GB",
                "Storage": "1 TB SSD",
                "Processor": "Intel Core i7-1355U",
                "Operating System": "Windows 11 Pro",
                "Wi-Fi": "Wi-Fi 6"
            }
        }
    ]

    return {
        "filename": "demo_vendor_quotations.pdf",
        "total_vendors": len(vendors),
        "vendors": [
            {
                "vendor": vendor,
                "field_sources": {
                    "product_name": [page],
                    "quotation_amount": [page],
                    "warranty_months": [page] if vendor["warranty_months"] is not None else [],
                    "delivery_days": [page],
                    "technical_specifications": [page]
                }
            }
            for page, vendor in enumerate(vendors, start=1)
        ]
    }


def test_compare_all_demo_vendors(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)

    assert result["total_vendors"] == 4

    statuses = {
        item["vendor_name"]: item["overall_status"]
        for item in result["comparisons"]
    }

    assert statuses["Alpha Technologies"] == "Unknown"
    assert statuses["Beta Systems"] == "Fail"
    assert statuses["Gamma Computers"] == "Unknown"
    assert statuses["Delta Technologies"] == "Fail"


def test_alpha_meets_known_requirements(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)

    alpha = result["comparisons"][0]

    criteria = {
        item["criterion"]: item["status"]
        for item in alpha["criteria"]
    }

    assert criteria["minimum_ram_gb"] == "Pass"
    assert criteria["minimum_storage_gb"] == "Pass"
    assert criteria["processor"] == "Pass"
    assert criteria["maximum_budget"] == "Pass"
    assert criteria["minimum_warranty_months"] == "Pass"
    assert criteria["maximum_delivery_days"] == "Pass"


def test_beta_fails_ram_requirement(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)

    beta = result["comparisons"][1]

    ram_result = next(
        item for item in beta["criteria"]
        if item["criterion"] == "minimum_ram_gb"
    )

    assert ram_result["status"] == "Fail"
    assert ram_result["actual"] == "8 GB"


def test_gamma_missing_warranty_is_unknown(
    requirement_result,
    vendor_result
):
    result = compare_vendors(requirement_result, vendor_result)

    gamma = result["comparisons"][2]

    warranty_result = next(
        item for item in gamma["criteria"]
        if item["criterion"] == "minimum_warranty_months"
    )

    assert warranty_result["status"] == "Unknown"


def test_unsupported_processor_family_is_unknown(
    requirement_result,
    vendor_result
):
    result = compare_vendors(requirement_result, vendor_result)

    gamma = result["comparisons"][2]

    processor_result = next(
        item for item in gamma["criteria"]
        if item["criterion"] == "processor"
    )

    assert processor_result["status"] == "Unknown"


def test_delta_fails_budget_and_delivery(
    requirement_result,
    vendor_result
):
    result = compare_vendors(requirement_result, vendor_result)

    delta = result["comparisons"][3]

    criteria = {
        item["criterion"]: item["status"]
        for item in delta["criteria"]
    }

    assert criteria["maximum_budget"] == "Fail"
    assert criteria["maximum_delivery_days"] == "Fail"


def test_additional_requirements_are_compared(
    requirement_result,
    vendor_result
):
    result = compare_vendors(requirement_result, vendor_result)

    alpha = result["comparisons"][0]

    criteria = {
        item["criterion"]: item["status"]
        for item in alpha["criteria"]
    }

    assert criteria["Wi-Fi 6 connectivity."] == "Pass"
    assert criteria["Windows 11 Pro operating system."] == "Pass"
    assert criteria["Minimum one-year manufacturer support."] == "Unknown"


def test_source_references_are_preserved(
    requirement_result,
    vendor_result
):
    result = compare_vendors(requirement_result, vendor_result)

    alpha = result["comparisons"][0]

    ram_result = next(
        item for item in alpha["criteria"]
        if item["criterion"] == "minimum_ram_gb"
    )

    assert {
        "filename": "demo_requirement.pdf",
        "page_number": 1
    } in ram_result["sources"]

    assert {
        "filename": "demo_vendor_quotations.pdf",
        "page_number": 1
    } in ram_result["sources"]


def test_missing_vendor_value_is_unknown(
    requirement_result,
    vendor_result
):
    vendor_result["vendors"][0]["vendor"]["quotation_amount"] = None

    result = compare_vendors(requirement_result, vendor_result)

    alpha = result["comparisons"][0]

    price_result = next(
        item for item in alpha["criteria"]
        if item["criterion"] == "maximum_budget"
    )

    assert price_result["status"] == "Unknown"


def test_empty_vendor_list_is_rejected(requirement_result):
    with pytest.raises(ValueError, match="No vendor records"):
        compare_vendors(
            requirement_result,
            {"vendors": []}
        )


def test_invalid_requirement_input_is_rejected():
    with pytest.raises(TypeError):
        compare_vendors(
            "invalid",
            {"vendors": []}
        )


def test_missing_requirement_data_is_rejected(vendor_result):
    with pytest.raises(ValueError, match="Requirement data"):
        compare_vendors(
            {"requirements": None},
            vendor_result
        )

def test_unknown_criteria_require_review_even_if_vendor_fails(
    requirement_result,
    vendor_result
):
    result = compare_vendors(requirement_result, vendor_result)

    beta = result["comparisons"][1]

    assert beta["overall_status"] == "Fail"
    assert beta["requires_review"] is True