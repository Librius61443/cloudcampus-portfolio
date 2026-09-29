from enum import Enum
from typing import Annotated, Any, Self

from pydantic import ( 
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    model_validator,
)


def validate_non_blank(value: str) -> str:
    """Reject strings containing only whitespace."""
    if not value.strip():
        raise ValueError("value must contain non-whitespace text")
    return value


NonBlankString = Annotated[str, AfterValidator(validate_non_blank)]
PositiveStrictInt = Annotated[StrictInt, Field(gt=0)]


class ResourceStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class ResourceCreate(BaseModel):
    """Request body for POST /resources."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
    )

    resource_id: NonBlankString = Field(alias="resourceId")
    name: NonBlankString
    type: NonBlankString
    building: NonBlankString
    capacity: PositiveStrictInt
    features: list[NonBlankString]
    status: ResourceStatus


class Resource(ResourceCreate):
    """Complete public Resource representation."""

    pass


class ResourceUpdate(BaseModel):
    """Request body for PATCH /resources/{resourceId}."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
    )

    name: NonBlankString | None = None
    type: NonBlankString | None = None
    building: NonBlankString | None = None
    capacity: PositiveStrictInt | None = None
    features: list[NonBlankString] | None = None
    status: ResourceStatus | None = None

    @model_validator(mode="before")
    @classmethod
    def validate_patch_body(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if not data:
            raise ValueError("PATCH body must contain at least one supported field")

        if any(value is None for value in data.values()):
            raise ValueError("PATCH fields cannot be null")

        return data