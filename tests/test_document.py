
import pytest
from pydantic import ValidationError

from app.schemas.document import ProcurementRequirement


def test_valid_requirement():
    requirement = ProcurementRequirement(
        product_name="Laptop",
        minimum_ram_gb=16,
        minimum_storage_gb=512,
        required_processor="Intel Core i7",
        maximum_budget=70000,
        minimum_warranty_months=24,
        maximum_delivery_days=20
    )

    assert requirement.product_name == "Laptop"
    assert requirement.minimum_ram_gb == 16
    assert requirement.maximum_budget == 70000


def test_optional_fields_can_be_missing():
    requirement = ProcurementRequirement(
        product_name="Laptop"
    )

    assert requirement.minimum_ram_gb is None
    assert requirement.maximum_budget is None
    assert requirement.required_processor is None


def test_additional_requirements_default_to_empty_list():
    requirement = ProcurementRequirement(
        product_name="Laptop"
    )

    assert requirement.additional_requirements == []


def test_negative_ram_rejected():
    with pytest.raises(ValidationError):
        ProcurementRequirement(
            product_name="Laptop",
            minimum_ram_gb=-16
        )


def test_negative_budget_rejected():
    with pytest.raises(ValidationError):
        ProcurementRequirement(
            product_name="Laptop",
            maximum_budget=-70000
        )
