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

#AI USAGE DISCLOSURE
#The following code is overall directly from GitHub Copilot (GPT 5.4-mini), 
#but not without verbal instruction and code skeletons, as will be specified below.

from pydantic import BaseModel, ConfigDict, Field
from typing import Annotated
from enum import StrEnum
import httpx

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
        ...

    def close(self) -> None:
        ...
