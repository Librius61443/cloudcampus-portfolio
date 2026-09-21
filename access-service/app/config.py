"""Environment configuration boundary for Access runtime processes.

TODO(deliverable-2): Define and validate the settings required by the Access
Service and Access Worker. Section 11 first requires the worker to load
``RABBITMQ_URL``. Later sections add the owned MongoDB and supplied Access
Provider settings.

This module reads configuration only. It must not open network or database
connections, declare RabbitMQ topology, or start either runtime process.
"""

# TODO(deliverable-3): Add OIDC settings for the Access HTTP process. Keep
# Worker settings separate so the broker consumer does not require Keycloak.
