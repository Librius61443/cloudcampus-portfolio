"""Synchronous HTTP client for the supplied Access Provider."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated, Self

import httpx
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CredentialGenerationRequest(BaseModel):
    """Logical request sent to the supplied provider."""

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


class CredentialGenerationResult(BaseModel):
    """Validated credential result returned by the supplied provider."""

    model_config = ConfigDict(extra="forbid")

    credential_id: NonBlankText = Field(alias="credentialId")
    generated_at: datetime = Field(alias="generatedAt")

    @field_validator("generated_at")
    @classmethod
    def normalize_generated_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("generatedAt must be timezone-aware")
        return value.astimezone(UTC)


class AccessProviderError(Exception):
    """Raised when the provider cannot return a usable credential result."""


HttpClientFactory = Callable[..., httpx.Client]


class AccessProviderClient:
    """Generate credentials through the supplied provider HTTP API."""

    def __init__(
        self,
        *,
        base_url: str,
        timeout_seconds: float,
        client_factory: HttpClientFactory = httpx.Client,
    ) -> None:
        self._client = client_factory(
            base_url=base_url,
            timeout=timeout_seconds,
        )

    def generate_credential(
        self,
        *,
        idempotency_key: str,
        request: CredentialGenerationRequest,
    ) -> CredentialGenerationResult:
        """Return one validated result for a logical credential request."""

        if not idempotency_key.strip():
            raise ValueError("idempotency_key must contain non-whitespace text")

        try:
            response = self._client.post(
                "/credentials",
                headers={"Idempotency-Key": idempotency_key},
                json=request.model_dump(by_alias=True, mode="json"),
            )
        except httpx.RequestError as error:
            raise AccessProviderError from error

        if response.status_code != httpx.codes.CREATED:
            raise AccessProviderError

        try:
            return CredentialGenerationResult.model_validate(response.json())
        except (ValueError, ValidationError) as error:
            raise AccessProviderError from error

    def close(self) -> None:
        """Release connections held by the HTTP client."""

        self._client.close()
