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
