import pytest
from pydantic import ValidationError

from app.schemas.vendor import Vendor


def test_valid_quotation():
    vendor = Vendor(
        vendor_name="ABC Technologies",
        quotation_amount=500000
    )

    assert vendor.quotation_amount == 500000
    assert vendor.requires_review is False


def test_zero_quotation_is_allowed():
    vendor = Vendor(
        vendor_name="ABC Technologies",
        quotation_amount=0
    )

    assert vendor.quotation_amount == 0


def test_missing_quotation_is_none():
    vendor = Vendor(
        vendor_name="ABC Technologies"
    )

    assert vendor.quotation_amount is None


def test_negative_quotation_rejected():
    with pytest.raises(ValidationError):
        Vendor(
            vendor_name="ABC Technologies",
            quotation_amount=-500
        )


def test_vendor_with_all_details():
    vendor = Vendor(
        vendor_name="ABC Technologies",
        product_name="Dell Latitude 5450",
        quotation_amount=500000,
        warranty_months=24,
        delivery_days=15,
        payment_terms="50% advance",
        technical_specifications={
            "RAM": "16GB",
            "Storage": "512GB SSD"
        }
    )

    assert vendor.vendor_name == "ABC Technologies"
    assert vendor.delivery_days == 15
    assert vendor.technical_specifications["RAM"] == "16GB"


def test_optional_fields_can_be_missing():
    vendor = Vendor(
        vendor_name="ABC Technologies"
    )

    assert vendor.product_name is None
    assert vendor.quotation_amount is None
    assert vendor.warranty_months is None
    assert vendor.delivery_days is None
    assert vendor.payment_terms is None
    assert vendor.technical_specifications == {}


def test_negative_delivery_days_rejected():
    with pytest.raises(ValidationError):
        Vendor(
            vendor_name="ABC Technologies",
            delivery_days=-5
        )


def test_negative_warranty_rejected():
    with pytest.raises(ValidationError):
        Vendor(
            vendor_name="ABC Technologies",
            warranty_months=-12
        )