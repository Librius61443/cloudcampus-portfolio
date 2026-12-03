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

import re
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    field_serializer,
    field_validator,
    model_validator,
)

_SLOT_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:00:00Z\Z")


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
    reservation_version: StrictInt = Field(alias="reservationVersion")

    @field_validator("slot", mode="before")
    @classmethod
    def parse_slot(cls, value: object) -> datetime:
        if isinstance(value, str):
            if not _SLOT_PATTERN.fullmatch(value):
                raise ValueError("slot must use YYYY-MM-DDTHH:00:00Z")
            try:
                return datetime.strptime(value, "%Y-%m-%dT%H:00:00Z").replace(tzinfo=UTC)
            except ValueError as error:
                raise ValueError("slot contains an invalid date or time") from error
        if not isinstance(value, datetime):
            raise ValueError("slot must be a UTC one-hour slot")
        return value

    @field_validator("slot")
    @classmethod
    def validate_slot(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("slot must be timezone-aware")
        value = value.astimezone(UTC)
        if value.minute or value.second or value.microsecond:
            raise ValueError("slot must begin on a UTC hour")
        return value

    @field_validator("valid_from", "valid_until")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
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

    # Directly from Copilot: serialize slot with the published UTC-hour format so HTTP responses match the D2 wire contract instead of exposing Python's +00:00 representation.
    @field_serializer("slot")
    def serialize_slot(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%dT%H:00:00Z")
