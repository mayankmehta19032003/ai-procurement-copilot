
from pydantic import BaseModel, Field, model_validator


class Vendor(BaseModel):
    vendor_name: str
    quotation_amount: float | None = Field(default=None, ge=0)
    warranty_months: int | None = None
    requires_review: bool = False

    @model_validator(mode="after")
    def check_review_status(self):
        self.requires_review = (
            self.quotation_amount is None
            or self.quotation_amount == 0
        )
        return self
