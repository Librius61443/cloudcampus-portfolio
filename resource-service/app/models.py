"""Resource Service API data and validation models.

Implement Pydantic models for the Resource status values, creation request,
complete response, and partial update described in handout Sections 7 and 8.
Use the documented JSON aliases such as ``resourceId`` and ``type``. Reject
unknown fields and validate identifiers, text, capacity, features, and status.
`capacity` must use strict JSON integer validation so booleans, floats, strings,
and numeric strings are rejected.

Creation requires the complete representation. PATCH fields are optional, but
the body cannot be empty and cannot contain ``resourceId`` or null values.
This module contains no routes, HTTP status decisions, MongoDB calls, or
environment loading. The internal model inheritance structure is your choice.
"""
