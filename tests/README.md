# Test layout

Deliverable 1 requires ten straightforward functional tests written by your team. Read handout Section 13 before implementing them.

## Deliverable 1 student-authored tests

The starter provides one template file:

```text
tests/d1/test_functionality.py
```

Implement the ten required named functions in that file. Start the completed Compose system first, then send HTTP requests to `http://127.0.0.1:8001` and `http://127.0.0.1:8002`. Do not import application modules from either service.

Run the tests from the repository root:

```bash
.venv/bin/python -m pytest tests/d1/test_functionality.py
```

## Determinism

Each D1 test creates its own prerequisite data through HTTP and uses unique identifiers and future reservation slots. Tests must pass alone and together, use finite HTTP timeouts, avoid fixed sleeps and test-order dependencies, and run without `skip` or `xfail`.

## Deliverable 2 student-authored tests

The starter provides one template file:

```text
tests/d2/test_functionality.py
```

Implement the ten required named functions in that file. Start the complete D2
Compose system, including the secondary Reservation Service and one Access
Worker, then run:

```bash
.venv/bin/python -m pytest tests/d2/test_functionality.py
```

Use public HTTP and RabbitMQ behavior only. Do not import service application
modules. `tests/d2/support.py` provides five small helpers for synchronized
reservation requests, event publication, bounded Access polling, and provider
pause/release.

Each test creates its own prerequisite data, uses unique identifiers and future
slots, and passes alone and with the complete file. Use bounded polling rather
than fixed sleeps and release the provider during cleanup if a test pauses it.

Deliverable 3 materials are described in its own handout. No other Deliverable
2 test files or test tools are required.

## Unrelated RabbitMQ example

`examples/rabbitmq-demo/` demonstrates Pika topology, publication, consumer
configuration, and manual acknowledgement in the unrelated Widget domain. It
is optional learning material and is not a CloudCampus test template.

## Deliverable 3 student-authored tests

The starter provides one D3 template file:

```text
tests/d3/test_functionality.py
```

Implement the ten functions named in that file and in Handout Section 27.
These are the only new tests required for Deliverable 3.

As in Deliverables 1 and 2, start the completed Compose system first and test
observable behavior rather than internal implementation details. Use HTTP,
the four public D3 commands, and the mapper/reducer command-line interfaces.
Do not import application modules or depend on class names from a reference
solution.

Run your D3 tests from the repository root:

```bash
.venv/bin/python -m pytest tests/d3/test_functionality.py
```
