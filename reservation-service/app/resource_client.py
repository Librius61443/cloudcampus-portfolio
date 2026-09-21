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
