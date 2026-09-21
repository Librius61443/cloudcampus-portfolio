"""HTTP models for the supplied deterministic Access Provider."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CredentialRequest(BaseModel):
    """Logical credential-generation request."""

    model_config = ConfigDict(extra="forbid")

    reservation_id: NonBlankText = Field(alias="reservationId")
    user_id: NonBlankText = Field(alias="userId")
    resource_id: NonBlankText = Field(alias="resourceId")
    valid_from: datetime = Field(alias="validFrom")
    valid_until: datetime = Field(alias="validUntil")

    @field_validator("valid_from", "valid_until")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("datetime must be timezone-aware")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_one_hour_window(self) -> Self:
        if self.valid_until != self.valid_from + timedelta(hours=1):
            raise ValueError("validUntil must be exactly one hour after validFrom")
        return self


class CredentialResponse(BaseModel):
    """Credential result returned by the supplied provider."""

    model_config = ConfigDict(extra="forbid")

    credential_id: NonBlankText = Field(alias="credentialId")
    generated_at: datetime = Field(alias="generatedAt")

    @field_validator("generated_at")
    @classmethod
    def normalize_generated_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("generatedAt must be timezone-aware")
        return value.astimezone(UTC)


class RequestObservation(BaseModel):
    """Course-test observation of requests received for one event."""

    model_config = ConfigDict(extra="forbid")

    received: bool
    count: int = Field(ge=0)
    request: CredentialRequest | None
