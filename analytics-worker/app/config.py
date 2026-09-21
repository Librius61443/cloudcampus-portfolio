"""Environment-configuration boundary for the Analytics Worker.

TODO(deliverable-3): Define and validate the worker settings described in the
handout: RABBITMQ_URL, HDFS_WEB_URL, and HDFS_TIMEOUT_SECONDS.

This module reads configuration only. It must not connect to RabbitMQ or HDFS
and must not start the worker process. ``worker_main.py`` loads these settings
when it assembles the Analytics Worker.
"""
