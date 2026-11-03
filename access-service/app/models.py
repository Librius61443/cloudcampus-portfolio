"""Access record data and validation models.

TODO(deliverable-2): Implement the exact Access representation from handout
Section 14. Model the three supported statuses, all eight documented
properties, camel-case JSON names, non-empty identifiers, timezone-aware UTC
datetimes, and strict reservation versions. Reject unknown properties.

Some requirements depend on more than one property. Validate that
``validUntil`` is exactly one hour after ``validFrom``, that credential
presence agrees with the Access status, and that status/version combinations
follow the lifecycle rules in Section 17.

These models describe Access application state. They must not contain MongoDB
queries, RabbitMQ delivery metadata, provider HTTP logic, or route behavior.
Lifecycle event wire models remain in ``events.py``.
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

def validate_non_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("value must contain non-whitespace text")
    return value

NonBlankString = Annotated[str, AfterValidator(validate_non_blank)]

class AccessStatus(StrEnum):
    PENDING = "PENDING"
    GRANTED = "GRANTED"
    REVOKED = "REVOKED"

class AccessRecord(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
    )

    reservation_id: NonBlankString = Field(alias="reservationId")
    user_id: NonBlankString = Field(alias="userId")
    resource_id: NonBlankString = Field(alias="resourceId")
    slot: datetime
    valid_from: datetime = Field(alias="validFrom")
    valid_until: datetime = Field(alias="validUntil")
    status: AccessStatus
    credential_id: NonBlankString | None = Field(
        default=None,
        alias="credentialId",
    )
    reservation_version: Literal[1, 2] = Field(alias="reservationVersion")

    
    