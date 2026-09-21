"""Reservation Service persistence and query operations.

Implement the repository boundary around the ``reservations`` collection. It
receives an authorized ``reservation_db`` from ``database.py`` and implements
repeatable index creation, insertion, owner-restricted retrieval, filtered
owner listing with deterministic ordering, confirmed-slot lookup, and
conditional cancellation.

Create the required unique ``reservationId`` application index and justified
query-driven indexes for the operations in handout Section 11. Store native
UTC-aware datetimes, omit MongoDB ``_id`` from API data, return validated
models, and translate duplicate or state conflicts into repository-level
failures.

Cancellation must conditionally match ``reservationId``, ``userId``, and
``CONFIRMED`` in one atomic update. Do not read ``.env``, call Resource Service,
implement business sequencing, or choose HTTP responses here.

Deliverable 2 extension: strengthen confirmed-slot uniqueness at the MongoDB
boundary, translate an occupied-slot insertion into a repository-level result,
and store ``CANCELLED`` with reservation version 2 in the existing conditional
cancellation update. See handout Sections 6 and 7.
"""
