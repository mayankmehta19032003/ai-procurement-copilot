
from pydantic import BaseModel, Field


class Vendor(BaseModel):
    # Basic vendor and product information
    vendor_name: str | None = None
    product_name: str | None = None

    # Commercial information
    quotation_amount: float | None = Field(default=None, ge=0)
    warranty_months: int | None = Field(default=None, ge=0)
    delivery_days: int | None = Field(default=None, ge=0)
    payment_terms: str | None = None

    # Technical information
    technical_specifications: dict[str, str] = Field(default_factory=dict)

    # Review flag
    requires_review: bool = False
