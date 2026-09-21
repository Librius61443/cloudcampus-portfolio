"""Pydantic models for the unrelated Widget example."""

from typing import Self

from pydantic import BaseModel, Field, model_validator


class WidgetCreate(BaseModel):
    sku: str = Field(
        min_length=3,
        max_length=40,
        pattern=r"^[A-Z0-9-]+$",
    )
    quantity: int = Field(
        ge=0,
        le=10_000,
    )


class Widget(WidgetCreate):
    widget_id: str


class StoredWidget(Widget):
    """Internal warehouse representation not exposed by the API."""

    warehouse_bin: str = Field(pattern=r"^[A-Z]-\d{2}$")
    reserved_quantity: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_reserved_quantity(self) -> Self:
        if self.reserved_quantity > self.quantity:
            raise ValueError("reserved quantity cannot exceed total quantity")

        return self
