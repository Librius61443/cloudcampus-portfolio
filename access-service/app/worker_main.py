"""Executable entry point for the Access Worker process.

TODO(deliverable-2): Load configuration; open the worker-owned MongoDB
connection; construct the Access repository, supplied provider client, Access
event processor, and RabbitMQ worker; then start the blocking consumer loop.
Close resources owned by this process when the worker stops.

Run the completed process with ``python -m app.worker_main`` from the
``access-service`` directory. This process does not host the Access HTTP API.
"""
