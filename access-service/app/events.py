"""Access-owned models for reservation lifecycle event messages."""

import json
import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
)

_SLOT_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:00:00Z\Z")


def _serialize_utc(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="auto").replace("+00:00", "Z")


class ReservationEventBase(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    event_id: str = Field(alias="eventId", min_length=1)
    reservation_id: str = Field(alias="reservationId", min_length=1)
    resource_id: str = Field(alias="resourceId", min_length=1)
    user_id: str = Field(alias="userId", min_length=1)
    slot: datetime
    occurred_at: datetime = Field(alias="occurredAt")

    @field_validator("event_id", "reservation_id", "resource_id", "user_id")
    @classmethod
    def reject_blank_identifiers(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("identifier must contain non-whitespace text")
        return value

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

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurredAt must be timezone-aware")
        return value.astimezone(UTC)

    @field_validator("reservation_version", mode="before", check_fields=False)
    @classmethod
    def require_integer_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("reservationVersion must be an integer")
        return value

    @field_serializer("slot")
    def serialize_slot(self, value: datetime) -> str:
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:00:00Z")

    @field_serializer("occurred_at")
    def serialize_occurred_at(self, value: datetime) -> str:
        return _serialize_utc(value)


class ReservationConfirmedEvent(ReservationEventBase):
    event_type: Literal["ReservationConfirmed"] = Field(alias="eventType")
    reservation_version: Literal[1] = Field(alias="reservationVersion")


class ReservationCancelledEvent(ReservationEventBase):
    event_type: Literal["ReservationCancelled"] = Field(alias="eventType")
    reservation_version: Literal[2] = Field(alias="reservationVersion")


ReservationLifecycleEvent = ReservationConfirmedEvent | ReservationCancelledEvent


def decode_reservation_event(body: bytes) -> ReservationLifecycleEvent:
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    event_type = data.get("eventType")
    if event_type == "ReservationConfirmed":
        return ReservationConfirmedEvent.model_validate(data)
    if event_type == "ReservationCancelled":
        return ReservationCancelledEvent.model_validate(data)
    raise ValueError(f"Unsupported event type: {event_type!r}")
