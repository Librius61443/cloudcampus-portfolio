"""Outbound HTTP adapter for Resource Service validation.

Use the pinned HTTPX runtime dependency with ``RESOURCE_SERVICE_URL`` and the
configured finite timeout to retrieve
``GET /resources/{resourceId}`` through the public API. Encode resource
identifiers safely, validate only the upstream fields Reservation Service
needs, and close any owned HTTP client during application shutdown.

A usable ``200`` response must contain a non-empty ``resourceId`` equal to the
requested identifier and a supported Resource status. Extra fields may be
ignored.

Translate upstream 404 into a resource-not-found dependency failure. Translate
connection errors, timeouts, unexpected statuses, upstream 5xx responses, and
malformed or unusable bodies into a dependency-unavailable failure. Do not add
automatic retries in Deliverable 1.

This module does not import Resource Service code, access ``resource_db``,
create reservations, or construct FastAPI responses.
"""

#AI USAGE ACKNOWLEDGEMENTS
#The following code is overall directly from GitHub Copilot (GPT 5.4-mini), 
#but not without verbal instruction and code skeletons.

from enum import StrEnum
from typing import Annotated
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] #Directly from Copilot

class ResourceStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"

class ResourceView(BaseModel):
    model_config = ConfigDict(extra="ignore")
    resource_id: NonBlankText = Field(alias="resourceId")
    status: ResourceStatus

class ResourceNotFoundError(Exception):
    pass

class ResourceUnavailableError(Exception):
    pass

class ResourceClient:
    def __init__(self, *, base_url: str, timeout_seconds: float, client_factory=httpx.Client):
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self._client = client_factory(base_url=base_url, timeout=timeout_seconds)

    def find_resource(self, resource_id: str) -> ResourceView:
        if not resource_id.strip():
            raise ValueError("Invalid resource_id")
        
        encoded_id = quote(resource_id, safe="")
        
        try:
            response = self._client.get(f"/resources/{encoded_id}")
        except httpx.RequestError as exc:
            raise ResourceUnavailableError("Resource unavailable") from exc
        
        if response.status_code == 404:
            raise ResourceNotFoundError("Resource not found")
        
        if response.status_code != 200:
            raise ResourceUnavailableError("Resource unavailable")
        
        try:
            resource = ResourceView.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            raise ResourceUnavailableError("Resource unavailable") from exc
        
        if resource.resource_id != resource_id:
            raise ResourceUnavailableError("Resource unavailable")

        return resource
        
        
    def close(self) -> None:
        self._client.close()
