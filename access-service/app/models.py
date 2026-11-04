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

from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)

NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
class AccessStatus(StrEnum):
    PENDING = "PENDING"
    GRANTED = "GRANTED"
    REVOKED = "REVOKED"

class AccessRecord(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
    )

    reservation_id: NonEmptyString = Field(alias="reservationId")
    resource_id: NonEmptyString = Field(alias="resourceId")
    user_id: NonEmptyString = Field(alias="userId")

    valid_from: datetime = Field(alias="validFrom")
    valid_until: datetime = Field(alias="validUntil")
    status: AccessStatus

    credential_id: NonEmptyString | None = Field(alias="credentialId")
    reservation_version: StrictInt = Field(alias="reservationVersion")

    @field_validator("valid_from", "valid_until")
    @classmethod
    def normalize_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("datetime must be timezone-aware")
        return value.astimezone(UTC)    

    @model_validator(mode="after")
    def validate_access_record(self) -> Self:
        if self.valid_until != self.valid_from + timedelta(hours=1):
            raise ValueError("validUntil must be exactly one hour after validFrom")

        if self.status == AccessStatus.PENDING:
            if self.reservation_version != 1:
                raise ValueError("PENDING requires reservationVersion 1")

            if self.credential_id is not None:
                raise ValueError("PENDING must have a null credentialId")

        elif self.status == AccessStatus.GRANTED:
            if self.reservation_version != 1:
                raise ValueError("GRANTED requires reservationVersion 1")

            if self.credential_id is None:
                raise ValueError("GRANTED requires a credentialId")

        elif self.status == AccessStatus.REVOKED:
            if self.reservation_version != 2:
                raise ValueError("REVOKED requires reservationVersion 2")

        return self

    @field_serializer("valid_from", "valid_until")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat().replace("+00:00", "Z")