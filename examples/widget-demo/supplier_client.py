"""Outbound HTTP client for the unrelated Widget example."""

from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class WidgetOffer(BaseModel):
    """Small validated subset of an upstream supplier response."""

    model_config = ConfigDict(extra="ignore")

    sku: str = Field(min_length=1)
    available: bool


class WidgetNotOfferedError(Exception):
    """Raised when the supplier does not know the requested SKU."""


class SupplierUnavailableError(Exception):
    """Raised when the supplier cannot provide a usable response."""


class SupplierClient:
    """Retrieve Widget availability through a supplier's public HTTP API."""

    def __init__(
        self,
        base_url: str,
        timeout_seconds: float,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            timeout=timeout_seconds,
            transport=transport,
        )

    def get_offer(self, sku: str) -> WidgetOffer:
        encoded_sku = quote(sku, safe="")

        try:
            response = self._client.get(f"/offers/{encoded_sku}")
        except httpx.HTTPError as exc:
            raise SupplierUnavailableError(sku) from exc

        if response.status_code == 404:
            raise WidgetNotOfferedError(sku)

        if response.status_code != 200:
            raise SupplierUnavailableError(sku)

        try:
            offer = WidgetOffer.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            raise SupplierUnavailableError(sku) from exc

        if offer.sku != sku:
            raise SupplierUnavailableError(sku)

        return offer

    def close(self) -> None:
        self._client.close()
