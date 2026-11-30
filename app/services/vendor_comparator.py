
import re


PASS = "Pass"
FAIL = "Fail"
UNKNOWN = "Unknown"


def _normalise(value: str) -> str:
    """Normalise text for case-insensitive comparisons."""
    return " ".join(value.lower().strip().split())


def _get_sources(
    requirement_result: dict,
    vendor_result: dict,
    requirement_fields: list[str] | None = None,
    vendor_fields: list[str] | None = None
) -> list[dict]:
    """Collect source document names and page numbers."""
    sources = []

    requirement_fields = requirement_fields or []
    vendor_fields = vendor_fields or []

    requirement_filename = requirement_result.get("filename", "Unknown")
    vendor_filename = vendor_result.get("filename", "Unknown")

    requirement_field_sources = requirement_result.get(
        "field_sources", {}
    )
    vendor_field_sources = vendor_result.get(
        "field_sources", {}
    )

    for field in requirement_fields:
        for page in requirement_field_sources.get(field, []):
            source = {
                "filename": requirement_filename,
                "page_number": page
            }

            if source not in sources:
                sources.append(source)

    for field in vendor_fields:
        for page in vendor_field_sources.get(field, []):
            source = {
                "filename": vendor_filename,
                "page_number": page
            }

            if source not in sources:
                sources.append(source)

    return sources


def _result(
    criterion: str,
    required,
    actual,
    status: str,
    reason: str,
    sources: list[dict]
) -> dict:
    """Create a consistent comparison result."""
    return {
        "criterion": criterion,
        "required": required,
        "actual": actual,
        "status": status,
        "reason": reason,
        "sources": sources
    }


def _get_spec(
    specifications: dict,
    keywords: list[str]
) -> str | None:
    """Find a technical specification using its key or value."""
    for key, value in specifications.items():
        searchable_text = f"{key} {value}".lower()

        if any(keyword in searchable_text for keyword in keywords):
            return str(value)

    return None


def _parse_capacity(value) -> float | None:
    """Convert RAM and storage values into GB."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)

    if not isinstance(value, str):
        return None

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(tb|gb)?",
        value.lower()
    )

    if not match:
        return None

    amount = float(match.group(1))
    unit = match.group(2)

    if unit == "tb":
        amount *= 1024

    return amount


def _compare_capacity(
    criterion: str,
    required,
    actual,
    requirement_result: dict,
    vendor_result: dict,
    requirement_field: str,
    vendor_field: str
) -> dict:
    """Compare RAM or storage capacity."""
    sources = _get_sources(
        requirement_result,
        vendor_result,
        [requirement_field],
        [vendor_field]
    )

    if required is None:
        return _result(
            criterion,
            required,
            actual,
            UNKNOWN,
            "The requirement value is missing.",
            sources
        )

    if actual is None:
        return _result(
            criterion,
            required,
            actual,
            UNKNOWN,
            "The vendor has not provided this information.",
            sources
        )

    required_value = _parse_capacity(required)
    actual_value = _parse_capacity(actual)

    if required_value is None or actual_value is None:
        return _result(
            criterion,
            required,
            actual,
            UNKNOWN,
            "The capacity value could not be reliably interpreted.",
            sources
        )

    status = PASS if actual_value >= required_value else FAIL

    reason = (
        f"Vendor offers {actual} and the minimum required is {required}."
    )

    return _result(
        criterion,
        required,
        actual,
        status,
        reason,
        sources
    )


def _compare_processor(
    required: str | None,
    actual: str | None,
    requirement_result: dict,
    vendor_result: dict
) -> dict:
    """Apply a conservative Intel processor compatibility rule."""
    sources = _get_sources(
        requirement_result,
        vendor_result,
        ["required_processor"],
        ["technical_specifications"]
    )

    criterion = "processor"

    if not required:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The required processor is not specified.",
            sources
        )

    if not actual:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The vendor has not specified a processor.",
            sources
        )

    required_text = required.lower()
    actual_text = actual.lower()

    required_match = re.search(
        r"i([3579]).*?(\d{1,2})(?:st|nd|rd|th)\s+generation",
        required_text
    )

    actual_match = re.search(
        r"i([3579])\s*[- ]\s*(\d{4,5})",
        actual_text
    )

    if "intel" not in actual_text:
        return _result(
            criterion, required, actual, UNKNOWN,
            "This processor family needs an approved equivalence policy "
            "before it can be compared reliably.",
            sources
        )

    if not required_match or not actual_match:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The processor model or generation could not be reliably parsed.",
            sources
        )

    required_tier = int(required_match.group(1))
    required_generation = int(required_match.group(2))

    actual_tier = int(actual_match.group(1))
    model_number = actual_match.group(2)
    actual_generation = int(model_number[:2])

    if (
        actual_generation >= required_generation
        and actual_tier >= required_tier
    ):
        status = PASS
        reason = (
            f"Vendor offers an Intel Core i{actual_tier} "
            f"{actual_generation}th generation processor."
        )
    else:
        status = FAIL
        reason = (
            f"Vendor offers an Intel Core i{actual_tier} "
            f"{actual_generation}th generation processor, below "
            f"the required i{required_tier} {required_generation}th "
            "generation threshold."
        )

    return _result(
        criterion, required, actual, status, reason, sources
    )


def _compare_numeric(
    criterion: str,
    required,
    actual,
    comparison: str,
    requirement_result: dict,
    vendor_result: dict,
    requirement_field: str,
    vendor_field: str
) -> dict:
    """Compare numeric commercial requirements."""
    sources = _get_sources(
        requirement_result,
        vendor_result,
        [requirement_field],
        [vendor_field]
    )

    if required is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The requirement value is missing.",
            sources
        )

    if actual is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The vendor has not provided this information.",
            sources
        )

    if comparison == "maximum":
        status = PASS if actual <= required else FAIL
        rule = "at or below"
    else:
        status = PASS if actual >= required else FAIL
        rule = "at or above"

    return _result(
        criterion,
        required,
        actual,
        status,
        f"Vendor offers {actual}; the required value is {rule} {required}.",
        sources
    )


def _compare_additional_requirement(
    requirement: str,
    specifications: dict,
    requirement_result: dict,
    vendor_result: dict
) -> dict:
    """Compare supported additional technical requirements."""
    text = requirement.lower()

    sources = _get_sources(
        requirement_result,
        vendor_result,
        ["additional_requirements"],
        ["technical_specifications"]
    )

    actual = None
    status = UNKNOWN
    reason = "This requirement could not be reliably evaluated."

    if "wi-fi 6" in text or "wifi 6" in text:
        actual = _get_spec(specifications, ["wi-fi", "wifi"])

        if actual:
            combined = actual.lower()

            if "wi-fi 6" in combined or "wifi 6" in combined:
                status = PASS
                reason = "Vendor specifies Wi-Fi 6."
            elif "wi-fi 5" in combined or "wifi 5" in combined:
                status = FAIL
                reason = "Vendor specifies Wi-Fi 5, not Wi-Fi 6."
            else:
                reason = "The Wi-Fi version is unclear."

    elif "windows 11 pro" in text:
        actual = _get_spec(
            specifications,
            ["operating system", "windows"]
        )

        if actual:
            combined = actual.lower()

            if "windows 11 pro" in combined:
                status = PASS
                reason = "Vendor specifies Windows 11 Pro."
            elif "windows" in combined:
                status = FAIL
                reason = "Vendor specifies a different Windows version."
            else:
                reason = "The operating system is unclear."

    elif "manufacturer support" in text:
        actual = _get_spec(
            specifications,
            ["manufacturer support", "manufacturer service"]
        )

        if actual:
            combined = actual.lower()

            duration_match = re.search(
                r"(\d+(?:\.\d+)?)\s*(year|years|month|months)",
                combined
            )

            if "support" in combined and duration_match:
                duration = float(duration_match.group(1))
                unit = duration_match.group(2)

                months = (
                    duration * 12
                    if unit.startswith("year")
                    else duration
                )

                if months >= 12:
                    status = PASS
                    reason = (
                        "Vendor specifies at least one year of "
                        "manufacturer support."
                    )
                else:
                    status = FAIL
                    reason = (
                        "Manufacturer support is less than one year."
                    )
            else:
                reason = "Manufacturer support duration is unclear."

    return _result(
        requirement,
        requirement,
        actual,
        status,
        reason,
        sources
    )


def compare_vendors(
    requirement_result: dict,
    vendor_result: dict
) -> dict:
    """
    Compare every extracted vendor against procurement requirements.

    Returns individual criterion results and overall statuses.
    Does not select or approve a vendor.
    """
    if not isinstance(requirement_result, dict):
        raise TypeError("Requirement result must be a dictionary.")

    if not isinstance(vendor_result, dict):
        raise TypeError("Vendor result must be a dictionary.")

    requirements = requirement_result.get("requirements")
    vendors = vendor_result.get("vendors")

    if not isinstance(requirements, dict):
        raise ValueError("Requirement data is missing or invalid.")

    if not isinstance(vendors, list) or not vendors:
        raise ValueError("No vendor records were provided.")

    comparisons = []

    for vendor_record in vendors:
        if not isinstance(vendor_record, dict):
            raise ValueError("Each vendor record must be a dictionary.")

        vendor = vendor_record.get("vendor")

        if not isinstance(vendor, dict):
            raise ValueError("Vendor information is missing or invalid.")

        # FIX: Add the parent vendor PDF filename to the source record.
        vendor_source_record = {
            **vendor_record,
            "filename": vendor_result.get("filename", "Unknown")
        }

        specifications = vendor.get("technical_specifications") or {}

        if not isinstance(specifications, dict):
            raise ValueError(
                "Vendor technical specifications must be a dictionary."
            )

        criteria = []

        # Product name
        required_product = requirements.get("product_name")
        actual_product = vendor.get("product_name")

        product_sources = _get_sources(
            requirement_result,
            vendor_source_record,
            ["product_name"],
            ["product_name"]
        )

        if not required_product or not actual_product:
            product_status = UNKNOWN
            product_reason = "Product information is missing."
        elif _normalise(required_product) == _normalise(actual_product):
            product_status = PASS
            product_reason = "Vendor offers the required product."
        else:
            product_status = FAIL
            product_reason = (
                "Vendor product does not match the required product."
            )

        criteria.append(_result(
            "product_name",
            required_product,
            actual_product,
            product_status,
            product_reason,
            product_sources
        ))

        # RAM
        actual_ram = _get_spec(specifications, ["ram", "memory"])

        criteria.append(_compare_capacity(
            "minimum_ram_gb",
            requirements.get("minimum_ram_gb"),
            actual_ram,
            requirement_result,
            vendor_source_record,
            "minimum_ram_gb",
            "technical_specifications"
        ))

        # Storage
        actual_storage = _get_spec(
            specifications,
            ["storage", "ssd", "hard drive"]
        )

        criteria.append(_compare_capacity(
            "minimum_storage_gb",
            requirements.get("minimum_storage_gb"),
            actual_storage,
            requirement_result,
            vendor_source_record,
            "minimum_storage_gb",
            "technical_specifications"
        ))

        # Processor
        actual_processor = _get_spec(
            specifications,
            ["processor", "cpu"]
        )

        criteria.append(_compare_processor(
            requirements.get("required_processor"),
            actual_processor,
            requirement_result,
            vendor_source_record
        ))

        # Price
        criteria.append(_compare_numeric(
            "maximum_budget",
            requirements.get("maximum_budget"),
            vendor.get("quotation_amount"),
            "maximum",
            requirement_result,
            vendor_source_record,
            "maximum_budget",
            "quotation_amount"
        ))

        # Warranty
        criteria.append(_compare_numeric(
            "minimum_warranty_months",
            requirements.get("minimum_warranty_months"),
            vendor.get("warranty_months"),
            "minimum",
            requirement_result,
            vendor_source_record,
            "minimum_warranty_months",
            "warranty_months"
        ))

        # Delivery
        criteria.append(_compare_numeric(
            "maximum_delivery_days",
            requirements.get("maximum_delivery_days"),
            vendor.get("delivery_days"),
            "maximum",
            requirement_result,
            vendor_source_record,
            "maximum_delivery_days",
            "delivery_days"
        ))

        # Additional requirements
        additional_requirements = requirements.get(
            "additional_requirements", []
        )

        for requirement in additional_requirements:
            criteria.append(_compare_additional_requirement(
                requirement,
                specifications,
                requirement_result,
                vendor_source_record
            ))

        statuses = [item["status"] for item in criteria]

        if FAIL in statuses:
            overall_status = FAIL
        elif UNKNOWN in statuses:
            overall_status = UNKNOWN
        else:
            overall_status = PASS

        comparisons.append({
            "vendor_name": vendor.get("vendor_name") or "Unknown vendor",
            "quotation_amount": vendor.get("quotation_amount"),
            "payment_terms": vendor.get("payment_terms"),
            "overall_status": overall_status,
            "requires_review": UNKNOWN in statuses,
            "criteria": criteria
        })

    return {
        "total_vendors": len(comparisons),
        "comparisons": comparisons,
        "decision_note": (
            "These results are an evidence-based comparison, not an "
            "automatic vendor approval or procurement decision."
        )
    }
