
from pydantic import BaseModel, Field


class ProcurementRequirement(BaseModel):
    # Basic product information
    product_name: str | None = None

    # Technical requirements
    minimum_ram_gb: int | None = Field(default=None, ge=0)
    minimum_storage_gb: int | None = Field(default=None, ge=0)
    required_processor: str | None = None

    # Commercial requirements
    maximum_budget: float | None = Field(default=None, ge=0)
    minimum_warranty_months: int | None = Field(default=None, ge=0)
    maximum_delivery_days: int | None = Field(default=None, ge=0)

    # Additional requirements
    additional_requirements: list[str] = Field(default_factory=list)
