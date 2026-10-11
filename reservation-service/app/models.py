"""Reservation Service API data and validation models.

Implement Pydantic models for reservation status, the creation request, and the
complete response from handout Sections 7 and 9. Creation accepts exactly
``resourceId`` and ``slot``. The response also contains ``reservationId``,
``userId``, ``status``, and ``createdAt``. Reject unknown fields and blank
identifiers.

Validate the exact ``YYYY-MM-DDTHH:00:00Z`` UTC slot representation and valid
calendar values. Response datetimes must be timezone-aware and normalized to
UTC. ``userId`` comes from the request header; service-owned fields are assigned
in ``service.py``. This module contains no routes, ID generation, MongoDB, HTTP
calls, or HTTP status decisions.

Deliverable 2 extension: keep the D1 ``Reservation`` model as the public HTTP
contract and add a separate stored-reservation model containing the internal
``reservationVersion`` field described in handout Section 7. The internal field
must not appear in D1 responses or OpenAPI.
"""

# AI USAGE ACKNOWLEDGEMENTS
# The "Directly from Copilot" (GitHub Copilot, GPT 4.5-mini) lines (i.e. lines 69 and 110)
# to denote changes made by Copilot in a cross-service sweeping fix near the end of implementation.

import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
)


def validate_non_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("value must contain non-whitespace text")
    return value


NonBlankString = Annotated[str, AfterValidator(validate_non_blank)]


class ReservationStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class ReservationCreate(BaseModel):
    """Request body for POST /reservations."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
    )

    resource_id: NonBlankString = Field(alias="resourceId")
    slot: datetime

    @field_validator("slot", mode="before")
    @classmethod
    def validate_slot(cls, value: Any) -> datetime:
        if isinstance(value, datetime):
            # Directly from Copilot: accept stored datetimes from Mongo as well as the public string form, because the original model only handled request payload strings.
            if value.tzinfo is None or value.utcoffset() is None:
                return value.replace(tzinfo=UTC)

            return value.astimezone(UTC)

        if not isinstance(value, str):
            raise ValueError("slot must be an ISO 8601 UTC string")

        if not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:00:00Z",
            value,
        ):
            raise ValueError("slot must use YYYY-MM-DDTHH:00:00Z")

        try:
            parsed = datetime.strptime(
                value,
                "%Y-%m-%dT%H:00:00Z",
            )
        except ValueError as exc:
            raise ValueError("slot contains an invalid date or time") from exc

        return parsed.replace(tzinfo=UTC)

    @field_serializer("slot")
    def serialize_slot(self, value: datetime) -> str:
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:00:00Z")


class Reservation(ReservationCreate):
    """Complete public reservation representation."""

    reservation_id: NonBlankString = Field(alias="reservationId")
    user_id: NonBlankString = Field(alias="userId")
    status: ReservationStatus
    created_at: datetime = Field(alias="createdAt")

    @field_validator("created_at")
    @classmethod
    def validate_created_at(cls, value: datetime) -> datetime:
        # Directly from Copilot: normalize Mongo-returned datetimes that may be naive UTC so the original read path still validates stored reservations.
        if value.tzinfo is None or value.utcoffset() is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
