# Analytics Worker starter

The Analytics Worker is a long-lived RabbitMQ consumer. It receives the fixed
reservation lifecycle events from Deliverable 2 and stores their immutable
history in HDFS. Its Hadoop Streaming mapper and reducer later aggregate that
history.

## Supplied code

The starter completely supplies `app/hdfs_store.py`. Use
`HDFSEventStore.store_event(event_id, event_document)` after validating an
event and converting it to the exact JSON wire representation. Do not modify
its public behavior.

The handout defines the adapter behavior that your event processor relies on.
Treat this supplied module as an external boundary: call its documented public
operation, but do not modify or reimplement it.

## Files you complete

| Path | Responsibility |
| --- | --- |
| `app/config.py` | Load and validate RabbitMQ and HDFS settings. |
| `app/events.py` | Validate the two fixed lifecycle event contracts. |
| `app/rabbitmq.py` | Declare the fixed Analytics exchange, queue, and bindings. |
| `app/event_processor.py` | Convert validated events and call the supplied store. |
| `app/rabbitmq_consumer.py` | Consume, dispatch, and acknowledge RabbitMQ deliveries. |
| `app/worker_main.py` | Construct dependencies and start the Analytics Worker process. |
| `mapreduce/mapper.py` | Produce the required intermediate records. |
| `mapreduce/reducer.py` | Produce the final six-column analytics records. |

The TODO files establish module responsibilities and paths, but do not contain
the CloudCampus implementation.

These three files form one execution path inside one Analytics Worker process:

```text
worker_main.py -> rabbitmq_consumer.py -> event_processor.py
```

The entry point assembles the process, the consumer owns RabbitMQ delivery and
ACK behavior, and the event processor owns conversion and HDFS-storage
decisions. They are not three different workers.

Write the ten required Deliverable 3 tests in the root-level
`tests/d3/test_functionality.py` template rather than adding tests for this
course-supplied adapter.
