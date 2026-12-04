
import re


PASS = "Pass"
FAIL = "Fail"
UNKNOWN = "Unknown"


def _normalise(value: str) -> str:
    return " ".join(value.lower().strip().split())


def _get_sources(
    requirement_result: dict,
    vendor_result: dict,
    requirement_fields: list[str] | None = None,
    vendor_fields: list[str] | None = None,
) -> list[dict]:
    sources = []
    requirement_fields = requirement_fields or []
    vendor_fields = vendor_fields or []

    for field in requirement_fields:
        for page in requirement_result.get("field_sources", {}).get(field, []):
            source = {
                "filename": requirement_result.get("filename", "Unknown"),
                "page_number": page,
            }
            if source not in sources:
                sources.append(source)

    for field in vendor_fields:
        for page in vendor_result.get("field_sources", {}).get(field, []):
            source = {
                "filename": vendor_result.get("filename", "Unknown"),
                "page_number": page,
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
    sources: list[dict],
) -> dict:
    return {
        "criterion": criterion,
        "required": required,
        "actual": actual,
        "status": status,
        "reason": reason,
        "sources": sources,
    }


def _get_spec(specifications: dict, keywords: list[str]) -> str | None:
    for key, value in specifications.items():
        searchable_text = f"{key} {value}".lower()
        if any(keyword in searchable_text for keyword in keywords):
            return str(value)
    return None


def _apply_evidence_overrides(
    vendor: dict,
    overrides: dict,
) -> tuple[dict, set[str]]:
    """Apply reviewer evidence to a copy of the extracted vendor record."""

    updated_vendor = {
        **vendor,
        "technical_specifications": {
            **(vendor.get("technical_specifications") or {})
        },
    }

    applied_fields = set()

    direct_fields = {
        "product_name",
        "quotation_amount",
        "warranty_months",
        "delivery_days",
    }

    specification_fields = {
        "processor": "Processor",
        "ram": "RAM",
        "storage": "Storage",
        "operating_system": "Operating System",
        "wifi": "Wi-Fi",
        "manufacturer_support": "Manufacturer Support",
    }

    for field, value in overrides.items():

        if field in direct_fields:
            updated_vendor[field] = value
            applied_fields.add(field)

        elif field == "technical_specifications":
            if not isinstance(value, dict):
                raise ValueError(
                    "technical_specifications evidence must be a dictionary."
                )

            updated_vendor["technical_specifications"].update(value)
            applied_fields.add("technical_specifications")

        elif field in specification_fields:
            updated_vendor["technical_specifications"][
                specification_fields[field]
            ] = value

            applied_fields.add(field)

        else:
            raise ValueError(f"Unsupported evidence field: {field}")

    return updated_vendor, applied_fields


def _parse_capacity(value) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)

    if not isinstance(value, str):
        return None

    match = re.search(r"(\d+(?:\.\d+)?)\s*(tb|gb)?", value.lower())

    if not match:
        return None

    amount = float(match.group(1))

    if match.group(2) == "tb":
        amount *= 1024

    return amount


def _compare_capacity(
    criterion: str,
    required,
    actual,
    requirement_result: dict,
    vendor_result: dict,
    requirement_field: str,
    vendor_field: str,
) -> dict:
    sources = _get_sources(
        requirement_result,
        vendor_result,
        [requirement_field],
        [vendor_field],
    )

    if required is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The requirement value is missing.", sources,
        )

    if actual is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The vendor has not provided this information.", sources,
        )

    required_value = _parse_capacity(required)
    actual_value = _parse_capacity(actual)

    if required_value is None or actual_value is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The capacity value could not be reliably interpreted.",
            sources,
        )

    status = PASS if actual_value >= required_value else FAIL

    reason = (
        f"Vendor offers {actual} and the minimum required is {required}."
    )

    return _result(
        criterion, required, actual, status, reason, sources,
    )


def _compare_processor(
    required: str | None,
    actual: str | None,
    requirement_result: dict,
    vendor_result: dict,
) -> dict:
    sources = _get_sources(
        requirement_result,
        vendor_result,
        ["required_processor"],
        ["technical_specifications"],
    )

    criterion = "processor"

    if not required:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The required processor is not specified.", sources,
        )

    if not actual:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The vendor has not specified a processor.", sources,
        )

    required_match = re.search(
        r"i([3579]).*?(\d{1,2})(?:st|nd|rd|th)\s+generation",
        required.lower(),
    )

    actual_match = re.search(
        r"i([3579])\s*[- ]\s*(\d{4,5})",
        actual.lower(),
    )

    if "intel" not in actual.lower():
        return _result(
            criterion, required, actual, UNKNOWN,
            "This processor family needs an approved equivalence policy "
            "before it can be compared reliably.",
            sources,
        )

    if not required_match or not actual_match:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The processor model or generation could not be reliably parsed.",
            sources,
        )

    required_tier = int(required_match.group(1))
    required_generation = int(required_match.group(2))

    actual_tier = int(actual_match.group(1))
    actual_generation = int(actual_match.group(2)[:2])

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
        criterion, required, actual, status, reason, sources,
    )


def _compare_numeric(
    criterion: str,
    required,
    actual,
    comparison: str,
    requirement_result: dict,
    vendor_result: dict,
    requirement_field: str,
    vendor_field: str,
) -> dict:
    sources = _get_sources(
        requirement_result,
        vendor_result,
        [requirement_field],
        [vendor_field],
    )

    if required is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The requirement value is missing.", sources,
        )

    if actual is None:
        return _result(
            criterion, required, actual, UNKNOWN,
            "The vendor has not provided this information.", sources,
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
        sources,
    )


def _compare_additional_requirement(
    requirement: str,
    specifications: dict,
    requirement_result: dict,
    vendor_result: dict,
    manufacturer_support_human_provided: bool = False,
) -> dict:
    text = requirement.lower()

    sources = _get_sources(
        requirement_result,
        vendor_result,
        ["additional_requirements"],
        ["technical_specifications"],
    )

    # A generic technical-specification page is not evidence of
    # manufacturer support when that value came from human review.
    if (
        "manufacturer support" in text
        and manufacturer_support_human_provided
    ):
        sources = _get_sources(
            requirement_result,
            vendor_result,
            ["additional_requirements"],
            [],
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
            ["operating system", "windows"],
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
            ["manufacturer support", "manufacturer service"],
        )

        if actual:
            combined = actual.lower()

            duration_match = re.search(
                r"(\d+(?:\.\d+)?)\s*(year|years|month|months)",
                combined,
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
        sources,
    )


def compare_vendors(
    requirement_result: dict,
    vendor_result: dict,
    evidence_overrides: dict | None = None,
) -> dict:
    """
    Compare vendors against procurement requirements.

    Human evidence is applied to a temporary copy of vendor data.
    Original extracted PDF data is never modified.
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

    evidence_overrides = evidence_overrides or {}

    if not isinstance(evidence_overrides, dict):
        raise TypeError("Evidence overrides must be a dictionary.")

    comparisons = []

    for vendor_record in vendors:

        if not isinstance(vendor_record, dict):
            raise ValueError("Each vendor record must be a dictionary.")

        original_vendor = vendor_record.get("vendor")

        if not isinstance(original_vendor, dict):
            raise ValueError("Vendor information is missing or invalid.")

        vendor_name = original_vendor.get("vendor_name") or "Unknown vendor"

        overrides = evidence_overrides.get(vendor_name, {})

        if not isinstance(overrides, dict):
            raise ValueError(
                f"Evidence for {vendor_name} must be a dictionary."
            )

        vendor, human_evidence_fields = _apply_evidence_overrides(
            original_vendor,
            overrides,
        )

        vendor_source_record = {
            **vendor_record,
            "filename": vendor_result.get("filename", "Unknown"),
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
            ["product_name"],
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
            product_sources,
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
            "technical_specifications",
        ))

        # Storage
        actual_storage = _get_spec(
            specifications,
            ["storage", "ssd", "hard drive"],
        )

        criteria.append(_compare_capacity(
            "minimum_storage_gb",
            requirements.get("minimum_storage_gb"),
            actual_storage,
            requirement_result,
            vendor_source_record,
            "minimum_storage_gb",
            "technical_specifications",
        ))

        # Processor
        actual_processor = _get_spec(
            specifications,
            ["processor", "cpu"],
        )

        criteria.append(_compare_processor(
            requirements.get("required_processor"),
            actual_processor,
            requirement_result,
            vendor_source_record,
        ))

        # Price
        price_criterion = _compare_numeric(
            "maximum_budget",
            requirements.get("maximum_budget"),
            vendor.get("quotation_amount"),
            "maximum",
            requirement_result,
            vendor_source_record,
            "maximum_budget",
            "quotation_amount",
        )

        # Show extraction conflict details unless a human supplied the price.
        if (
            vendor.get("quotation_amount") is None
            and "quotation_amount" not in human_evidence_fields
        ):
            field_issues = vendor_source_record.get("field_issues", {})
            price_issue = (
                field_issues.get("quotation_amount", {})
                if isinstance(field_issues, dict)
                else {}
            )

            if isinstance(price_issue, dict):
                issue_reason = price_issue.get("reason")
                if isinstance(issue_reason, str) and issue_reason.strip():
                    price_criterion["reason"] = issue_reason.strip()

        criteria.append(price_criterion)

        # Warranty
        criteria.append(_compare_numeric(
            "minimum_warranty_months",
            requirements.get("minimum_warranty_months"),
            vendor.get("warranty_months"),
            "minimum",
            requirement_result,
            vendor_source_record,
            "minimum_warranty_months",
            "warranty_months",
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
            "delivery_days",
        ))

        # Additional requirements
        for requirement in requirements.get("additional_requirements", []):
            criteria.append(_compare_additional_requirement(
                requirement,
                specifications,
                requirement_result,
                vendor_source_record,
                manufacturer_support_human_provided=(
                    "manufacturer_support" in human_evidence_fields
                ),
            ))

        # Identify criteria that used human-provided evidence.
        human_field_criteria = {
            "product_name": {"product_name"},
            "minimum_ram_gb": {"ram", "technical_specifications"},
            "minimum_storage_gb": {"storage", "technical_specifications"},
            "processor": {"processor", "technical_specifications"},
            "maximum_budget": {"quotation_amount"},
            "minimum_warranty_months": {"warranty_months"},
            "maximum_delivery_days": {"delivery_days"},
        }

        for criterion in criteria:
            criterion_name = criterion["criterion"]
            relevant_fields = human_field_criteria.get(
                criterion_name,
                set(),
            )

            is_human_evidence = bool(
                relevant_fields.intersection(human_evidence_fields)
            )

            if (
                "manufacturer support" in criterion_name.lower()
                and "manufacturer_support" in human_evidence_fields
            ):
                is_human_evidence = True

            if is_human_evidence:
                criterion["sources"].append({
                    "source_type": "human_provided",
                    "description": "Value entered during human review",
                })

        statuses = [item["status"] for item in criteria]

        if FAIL in statuses:
            overall_status = FAIL
        elif UNKNOWN in statuses:
            overall_status = UNKNOWN
        else:
            overall_status = PASS

        comparisons.append({
            "vendor_name": vendor_name,
            "quotation_amount": vendor.get("quotation_amount"),
            "payment_terms": vendor.get("payment_terms"),
            "overall_status": overall_status,
            "requires_review": (
                overall_status != FAIL and UNKNOWN in statuses
            ),
            "criteria": criteria,
        })

    return {
        "total_vendors": len(comparisons),
        "comparisons": comparisons,
        "decision_note": (
            "These results are an evidence-based comparison, not an "
            "automatic vendor approval or procurement decision."
        ),
    }
