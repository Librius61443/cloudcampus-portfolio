import json
from datetime import UTC, datetime
from typing import Annotated, Literal, TypeAlias

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_validator,
)

NonBlank = Annotated[
    str,
    StringConstraints(
        strict=True,
        min_length=1,
        pattern=r"\S",
    ),
]


class EventBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eventId: NonBlank
    reservationId: NonBlank
    resourceId: NonBlank
    userId: NonBlank
    slot: Annotated[str, StringConstraints(strict=True)]
    occurredAt: datetime

    @field_validator("occurredAt", mode="before")
    @classmethod
    def require_timestamp_string(cls, value: object) -> object:
        if not isinstance(value, str):
            raise ValueError("occurredAt must be a string")
        return value

    @field_validator("occurredAt")
    @classmethod
    def validate_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timezone required")
        return value.astimezone(UTC)

    @field_validator("slot")
    @classmethod
    def validate_slot(cls, value: str) -> str:
        if len(value) != 20 or not value.endswith("Z"):
            raise ValueError("Invalid slot format")

        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")

        if parsed.minute != 0 or parsed.second != 0:
            raise ValueError("Slot must start on the hour")

        return value


class ConfirmationEvent(EventBase):
    eventType: Literal["ReservationConfirmed"]
    reservationVersion: Literal[1]

    @field_validator("reservationVersion", mode="before")
    @classmethod
    def validate_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Version must be an integer")
        return value


class CancellationEvent(EventBase):
    eventType: Literal["ReservationCancelled"]
    reservationVersion: Literal[2]

    @field_validator("reservationVersion", mode="before")
    @classmethod
    def validate_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Version must be an integer")
        return value


ReservationLifecycleEvent: TypeAlias = ConfirmationEvent | CancellationEvent


def decode_event(body: bytes) -> ReservationLifecycleEvent:
    data = json.loads(body.decode("utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")

    event_type = data.get("eventType")

    if event_type == "ReservationConfirmed":
        return ConfirmationEvent.model_validate(data)

    if event_type == "ReservationCancelled":
        return CancellationEvent.model_validate(data)

    raise ValueError("Unsupported event type")
