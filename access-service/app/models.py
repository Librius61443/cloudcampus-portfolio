"""Access record data and validation models.

TODO(deliverable-2): Implement the exact Access representation from handout
Section 14. Model the three supported statuses, all eight documented
properties, camel-case JSON names, non-empty identifiers, timezone-aware UTC
datetimes, and strict reservation versions. Reject unknown properties.

Some requirements depend on more than one property. Validate that
``validUntil`` is exactly one hour after ``validFrom``, that credential
presence agrees with the Access status, and that status/version combinations
follow the lifecycle rules in Section 17.

These models describe Access application state. They must not contain MongoDB
queries, RabbitMQ delivery metadata, provider HTTP logic, or route behavior.
Lifecycle event wire models remain in ``events.py``.
"""
