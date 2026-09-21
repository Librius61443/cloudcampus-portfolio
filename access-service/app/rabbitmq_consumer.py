"""RabbitMQ consumer used inside the Access Worker process.

TODO(deliverable-2): Implement the Section 11 worker connection, channel,
prefetch, manual-ack consumer registration on the existing ``access.events``
queue, event decoding, and dispatch to an Access event processor. Section 12
later defines the final ACK behavior. Reservation Service creates the fixed
topology before this process starts.

This module owns RabbitMQ delivery mechanics. It must not implement Access
repository operations or credential-generation rules.
"""
