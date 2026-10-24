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

import re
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
        if value.tzinfo is None or value.utcoffset() is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


class StoredReservation(Reservation):
    """Reservation persistence shape, including its internal lifecycle version."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    reservation_version: Literal[1, 2] = Field(alias="reservationVersion")

    @field_validator("reservation_version", mode="before")
    @classmethod
    def require_integer_version(cls, value: Any) -> int:
        if type(value) is not int:
            raise ValueError("reservationVersion must be an integer")
        return value

    @model_validator(mode="after")
    def validate_status_version(self) -> "StoredReservation":
        expected_version = 1 if self.status == ReservationStatus.CONFIRMED else 2
        if self.reservation_version != expected_version:
            raise ValueError("reservationVersion does not match reservation status")
        return self
