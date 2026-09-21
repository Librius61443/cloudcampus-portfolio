"""Long-lived RabbitMQ consumer boundary for the Analytics Worker.

TODO(deliverable-3): Connect with the configured RabbitMQ URL, declare the
fixed topology, use prefetch_count=1 and manual acknowledgement, decode each
delivery, call the Analytics event processor, and ACK only after successful
processing.

HDFS storage details do not belong in this module.
"""
