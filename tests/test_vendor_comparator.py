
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
            "additional_requirements": [1],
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
                "Minimum one-year manufacturer support.",
            ],
        },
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
                "Wi-Fi": "Wi-Fi 6",
            },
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
                "Wi-Fi": "Wi-Fi 6",
            },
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
                "Wi-Fi": "Wi-Fi 6",
            },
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
                "Wi-Fi": "Wi-Fi 6",
            },
        },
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
                    "warranty_months": (
                        [page] if vendor["warranty_months"] is not None else []
                    ),
                    "delivery_days": [page],
                    "technical_specifications": [page],
                },
            }
            for page, vendor in enumerate(vendors, start=1)
        ],
    }


def get_criterion(vendor, criterion_name):
    return next(
        item for item in vendor["criteria"]
        if item["criterion"] == criterion_name
    )


def test_compare_all_demo_vendors(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)

    assert result["total_vendors"] == 4

    statuses = {
        item["vendor_name"]: item["overall_status"]
        for item in result["comparisons"]
    }

    assert statuses == {
        "Alpha Technologies": "Unknown",
        "Beta Systems": "Fail",
        "Gamma Computers": "Unknown",
        "Delta Technologies": "Fail",
    }


def test_alpha_meets_known_requirements(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)
    alpha = result["comparisons"][0]

    assert get_criterion(alpha, "minimum_ram_gb")["status"] == "Pass"
    assert get_criterion(alpha, "minimum_storage_gb")["status"] == "Pass"
    assert get_criterion(alpha, "processor")["status"] == "Pass"
    assert get_criterion(alpha, "maximum_budget")["status"] == "Pass"
    assert get_criterion(alpha, "minimum_warranty_months")["status"] == "Pass"
    assert get_criterion(alpha, "maximum_delivery_days")["status"] == "Pass"


def test_beta_fails_ram_requirement(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)
    beta = result["comparisons"][1]

    ram_result = get_criterion(beta, "minimum_ram_gb")

    assert ram_result["status"] == "Fail"
    assert ram_result["actual"] == "8 GB"


def test_gamma_missing_warranty_is_unknown(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)
    gamma = result["comparisons"][2]

    assert (
        get_criterion(gamma, "minimum_warranty_months")["status"]
        == "Unknown"
    )


def test_unsupported_processor_family_is_unknown(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(requirement_result, vendor_result)
    gamma = result["comparisons"][2]

    assert get_criterion(gamma, "processor")["status"] == "Unknown"


def test_delta_fails_budget_and_delivery(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)
    delta = result["comparisons"][3]

    assert get_criterion(delta, "maximum_budget")["status"] == "Fail"
    assert get_criterion(delta, "maximum_delivery_days")["status"] == "Fail"


def test_additional_requirements_are_compared(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(requirement_result, vendor_result)
    alpha = result["comparisons"][0]

    assert get_criterion(alpha, "Wi-Fi 6 connectivity.")["status"] == "Pass"
    assert (
        get_criterion(alpha, "Windows 11 Pro operating system.")["status"]
        == "Pass"
    )
    assert (
        get_criterion(
            alpha, "Minimum one-year manufacturer support."
        )["status"]
        == "Unknown"
    )


def test_source_references_are_preserved(requirement_result, vendor_result):
    result = compare_vendors(requirement_result, vendor_result)
    alpha = result["comparisons"][0]

    ram_result = get_criterion(alpha, "minimum_ram_gb")

    assert {
        "filename": "demo_requirement.pdf",
        "page_number": 1,
    } in ram_result["sources"]

    assert {
        "filename": "demo_vendor_quotations.pdf",
        "page_number": 1,
    } in ram_result["sources"]


def test_missing_vendor_value_is_unknown(requirement_result, vendor_result):
    vendor_result["vendors"][0]["vendor"]["quotation_amount"] = None

    result = compare_vendors(requirement_result, vendor_result)
    alpha = result["comparisons"][0]

    assert get_criterion(alpha, "maximum_budget")["status"] == "Unknown"


def test_empty_vendor_list_is_rejected(requirement_result):
    with pytest.raises(ValueError, match="No vendor records"):
        compare_vendors(requirement_result, {"vendors": []})


def test_invalid_requirement_input_is_rejected():
    with pytest.raises(TypeError):
        compare_vendors("invalid", {"vendors": []})


def test_missing_requirement_data_is_rejected(vendor_result):
    with pytest.raises(ValueError, match="Requirement data"):
        compare_vendors({"requirements": None}, vendor_result)


def test_failed_vendor_does_not_require_human_review(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(requirement_result, vendor_result)

    beta = result["comparisons"][1]

    assert beta["overall_status"] == "Fail"
    assert beta["requires_review"] is False


def test_unknown_vendor_without_failure_requires_review(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(requirement_result, vendor_result)

    alpha = result["comparisons"][0]
    gamma = result["comparisons"][2]

    assert alpha["overall_status"] == "Unknown"
    assert alpha["requires_review"] is True

    assert gamma["overall_status"] == "Unknown"
    assert gamma["requires_review"] is True


def test_fully_compliant_vendor_does_not_require_review(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(
        requirement_result,
        vendor_result,
        evidence_overrides={
            "Alpha Technologies": {
                "manufacturer_support": "1 year manufacturer support"
            }
        },
    )

    alpha = result["comparisons"][0]

    assert alpha["overall_status"] == "Pass"
    assert alpha["requires_review"] is False


def test_human_evidence_can_resolve_missing_warranty(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(
        requirement_result,
        vendor_result,
        evidence_overrides={
            "Gamma Computers": {
                "warranty_months": 24,
            }
        },
    )

    gamma = result["comparisons"][2]
    warranty = get_criterion(gamma, "minimum_warranty_months")

    assert warranty["status"] == "Pass"
    assert any(
        source.get("source_type") == "human_provided"
        for source in warranty["sources"]
    )


def test_human_evidence_does_not_change_original_vendor_data(
    requirement_result,
    vendor_result,
):
    compare_vendors(
        requirement_result,
        vendor_result,
        evidence_overrides={
            "Gamma Computers": {
                "warranty_months": 24,
            }
        },
    )

    assert vendor_result["vendors"][2]["vendor"]["warranty_months"] is None


def test_human_evidence_does_not_hide_existing_failure(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(
        requirement_result,
        vendor_result,
        evidence_overrides={
            "Beta Systems": {
                "warranty_months": 36,
            }
        },
    )

    beta = result["comparisons"][1]

    assert get_criterion(beta, "minimum_ram_gb")["status"] == "Fail"
    assert beta["overall_status"] == "Fail"


def test_human_evidence_can_fill_ram_specification(
    requirement_result,
    vendor_result,
):
    result = compare_vendors(
        requirement_result,
        vendor_result,
        evidence_overrides={
            "Beta Systems": {
                "ram": "16 GB",
            }
        },
    )

    beta = result["comparisons"][1]

    assert get_criterion(beta, "minimum_ram_gb")["status"] == "Pass"


def test_unsupported_evidence_field_is_rejected(
    requirement_result,
    vendor_result,
):
    with pytest.raises(ValueError, match="Unsupported evidence field"):
        compare_vendors(
            requirement_result,
            vendor_result,
            evidence_overrides={
                "Gamma Computers": {
                    "approval_status": "approved",
                }
            },
        )
