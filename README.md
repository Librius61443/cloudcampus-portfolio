# CloudCampus — Deliverable 3

CloudCampus is the semester project for **CSSD3111: Software Development for Cloud Computing**.

The system includes independently deployable services and workers:

- **Resource Service** — manages campus resources
- **Reservation Service** — creates, lists, retrieves, and cancels reservations
- **Access Service and Worker** — manage access for reservation events
- **Analytics Worker** — records reservation events in HDFS for Hadoop analytics

MongoDB runs as a shared container, but each service owns only its own database.

## Team and Repository

Team members:

- `Long Vo`
- `Neharika Boddakayala`
- `Bhagya Vithanage`

GitHub repository: 

```text
<https://github.com/ca-yorku-markham/f26-lse-cssd3111-g01.git>
```

## Deliverable 3 setup

Deliverable 2 adds the Access Service, Access Worker, supplied Access Provider,
RabbitMQ, and a RabbitMQ-backed reservation event flow to the Deliverable 1
system.

### Configure the environment

Run the commands in this README from the repository root. For a fresh clone,
copy the environment template and replace every `replace-with-...` password
with a local development value. Keep the supplied Keycloak admin username and
the RabbitMQ virtual host `cloudcampus`. Do not commit `.env` files.

```bash
cp .env.example .env
```

If you already have a root `.env` from D2, preserve its existing MongoDB and
RabbitMQ values. Copy only the missing Keycloak `NAME=value` lines from
`.env.example`, then replace their password placeholders. The required values are:

- MongoDB root, Resource Service, Reservation Service, and Access Service credentials
- RabbitMQ username, password, and virtual host
- Access Provider URL and timeout
- Keycloak admin username and admin, Alice, Bob, and Carol passwords

Create the host-facing Analytics Worker configuration:

```bash
cp analytics-worker/.env.example analytics-worker/.env
```

Edit `analytics-worker/.env` and replace the RabbitMQ password placeholder
with the root `.env` RabbitMQ password. The worker's RabbitMQ username must
also match the root `.env`. URL-encode special characters in AMQP credentials.
The host HDFS URL is `http://127.0.0.1:9870`, without `/webhdfs/v1`.
Compose supplies container-facing worker settings independently.

Create the virtual environment and install development dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --requirement requirements-dev.txt
```

### Build, start, and stop the complete D3 system

Start the complete D3 system with one Access Worker and the second Reservation
Service used by the concurrency tests:

```bash
./scripts/d3/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  --file infrastructure/compose.d3-concurrency.yaml \
  up --build --detach --wait --wait-timeout 300
```

Check container health:

```bash
./scripts/d3/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  --file infrastructure/compose.d3-concurrency.yaml \
  ps
```

Stop the system with the same Compose files, preserving stored data:

```bash
./scripts/d3/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  --file infrastructure/compose.d3-concurrency.yaml \
  down
```

Do not add `--volumes` during normal shutdown: that removes persistent data.

### Access Worker and RabbitMQ Management

The Access Worker is started automatically by the complete D3 Compose command.

RabbitMQ Management is available at:

<http://127.0.0.1:15672>

Sign in with `RABBITMQ_USERNAME` and `RABBITMQ_PASSWORD` from `.env`. The D2
topology uses the durable `reservation.events` exchange and independent
`access.events` and `analytics.events` queues.

Before creating reservations, use RabbitMQ Management to check the
`cloudcampus` virtual host. Both queues must have an active consumer and
bindings from `reservation.events` for both `reservation.confirmed` and
`reservation.cancelled`. Compose `--wait` alone does not establish queue
readiness.

Other management interfaces:

- Keycloak: <http://127.0.0.1:8080> (admin credentials from root `.env`)
- NameNode: <http://127.0.0.1:9870>
- ResourceManager: <http://127.0.0.1:8088>

### Analytics

Inspect live reservation history after the queues are ready and events have
been processed:

```bash
./scripts/d3/hdfs.sh dfs -ls /cloudcampus/events/reservations/live
./scripts/d3/hdfs.sh dfs -cat '/cloudcampus/events/reservations/live/*.ndjson'
```

Run, inspect, and validate both synthetic datasets:

```bash
./scripts/d3/analytics.sh run small
./scripts/d3/analytics.sh inspect small
./scripts/d3/analytics.sh validate small
./scripts/d3/analytics.sh run large
./scripts/d3/analytics.sh inspect large
./scripts/d3/analytics.sh validate large
```

The first large run generates and verifies the dataset. Synthetic input and
job output use separate HDFS directories from live event history.

### Run the tests

With the complete D3 system and both concurrency overlays running, check queue
readiness as described above, then run:

```bash
.venv/bin/python -m pytest tests/d1/test_functionality.py
```

Run the D2 black-box tests:

```bash
.venv/bin/python -m pytest tests/d2/test_functionality.py
```

The D2 suite covers concurrent booking, confirmation and cancellation events,
provider pause and release behavior, owner isolation, idempotency, and
not-found responses.

Run the ten required D3 tests once implemented:

```bash
.venv/bin/python -m pytest tests/d3/test_functionality.py
```

The D3 test file currently contains the required names but no test functions.

### Service APIs and documentation

| Service | API | OpenAPI documentation |
| --- | --- | --- |
| Resource Service | <http://127.0.0.1:8001> | <http://127.0.0.1:8001/docs> |
| Reservation Service | <http://127.0.0.1:8002> | <http://127.0.0.1:8002/docs> |
| Access Service | <http://127.0.0.1:8003> | <http://127.0.0.1:8003/docs> |
| Access Provider | <http://127.0.0.1:8004> | <http://127.0.0.1:8004/docs> |

The service OpenAPI JSON documents are also available at each service's
`/openapi.json` endpoint.

## Submission checklist

Before submission, verify all of the following:

1. D1, D2, and D3 functionality and the ten D3 tests pass.
2. Both Hadoop datasets validate and all five required CI jobs pass.
3. The three secured OpenAPI exports match the running services.
4. No environment files, credentials, generated large dataset, or local data
  are committed; preserve the existing D1 and D2 tags.
5. The completed work is reviewed and merged into `main`.

After the final CI run passes on `main`, create and push the tag:

```bash
git switch main
git pull --ff-only origin main
git tag deliverable-3
git push origin main
git push origin deliverable-3
```

Confirm the tag points to the final commit:

```bash
git show --no-patch --decorate deliverable-3
```

## Architecture

```text
Client -- Bearer token --> Resource, Reservation, and Access APIs
          |
Reservation Service -- reservation.events exchange
          |                 |
        access.events     analytics.events
          |                 |
        Access Worker     Analytics Worker
          |                 |
        Access Provider        HDFS --> Hadoop Streaming
```

Keycloak issues the tokens. The Reservation Service validates resources by
calling the Resource Service over HTTP, not by accessing `resource_db`
directly. The Resource, Reservation, and Access Services each own their MongoDB
data. The two RabbitMQ queues receive independent copies of lifecycle events.

## Technology Stack

- Python 3.12.13
- FastAPI / Pydantic
- PyMongo / MongoDB
- HTTPX
- pytest
- Ruff
- Docker / Docker Compose
- RabbitMQ
- HDFS and Hadoop Streaming
- OpenID Connect / Keycloak
- GitHub Actions
- OpenAPI

## Prerequisites

Install Git, Python 3.12.13, Docker, Docker Compose v2, Bash, and curl.

Verify:

```bash
git --version
python3 --version
docker --version
docker compose version
```

## Initial Setup

Follow the environment and virtual environment steps in Deliverable 3 setup
above. Do not overwrite an existing root `.env`.

## Run the Complete Application

Use the complete D3 startup command above. It starts the application services,
one Access Worker, the Analytics Worker, Keycloak, RabbitMQ, MongoDB, and
Hadoop. MongoDB and HDFS data are stored in persistent Docker volumes.

## Accessing and Using the APIs

Start the complete D3 system and verify queue readiness first. Acquire
short-lived tokens without printing them:

```bash
ALICE_TOKEN="$(./scripts/d3/token.sh alice)"
BOB_TOKEN="$(./scripts/d3/token.sh bob)"
CAROL_TOKEN="$(./scripts/d3/token.sh carol)"
```

Run the relevant command again when a token expires. Do not print or commit
tokens. Carol can manage resources; Alice and Bob are users. Reservation and
Access ownership comes from the token subject, not a client-supplied header.

### Resource Service

Base URL: `http://127.0.0.1:8001`

Health check:

```bash
curl http://127.0.0.1:8001/health
```

Create a uniquely named resource as Carol:

```bash
RESOURCE_ID="room-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
curl --fail-with-body -X POST http://127.0.0.1:8001/resources \
  -H "Authorization: Bearer $CAROL_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"resourceId\": \"$RESOURCE_ID\",
    \"name\": \"Computer Laboratory 204\",
    \"type\": \"computer-lab\",
    \"building\": \"Technology Building\",
    \"capacity\": 35,
    \"features\": [\"projector\", \"accessible\"],
    \"status\": \"ACTIVE\"
  }"
```

List resources:

```bash
curl http://127.0.0.1:8001/resources
```

Example filtered request:

```bash
curl "http://127.0.0.1:8001/resources?status=ACTIVE&minCapacity=20"
```

Retrieve one resource:

```bash
curl "http://127.0.0.1:8001/resources/$RESOURCE_ID"
```

Update a resource:

```bash
curl -X PATCH "http://127.0.0.1:8001/resources/$RESOURCE_ID" \
  -H "Authorization: Bearer $CAROL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"capacity": 40}'
```

### Reservation Service

Base URL: `http://127.0.0.1:8002`

All Reservation operations require a Bearer token with the `USER` role.

Health check:

```bash
curl http://127.0.0.1:8002/health
```

Create a reservation as Alice and capture its ID:

```bash
RESERVATION_ID="$(curl --fail --silent --show-error \
  -X POST http://127.0.0.1:8002/reservations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -d "{\"resourceId\":\"$RESOURCE_ID\",\"slot\":\"2035-01-14T13:00:00Z\"}" \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["reservationId"])')"
```

List the requesting user's reservations:

```bash
curl http://127.0.0.1:8002/reservations \
  -H "Authorization: Bearer $ALICE_TOKEN"
```

Retrieve one reservation:

```bash
curl "http://127.0.0.1:8002/reservations/$RESERVATION_ID" \
  -H "Authorization: Bearer $ALICE_TOKEN"
```

Cancel a reservation:

```bash
curl -X POST "http://127.0.0.1:8002/reservations/$RESERVATION_ID/cancel" \
  -H "Authorization: Bearer $ALICE_TOKEN"
```

### Access Service

After creating a reservation, the Access Worker processes its confirmation
asynchronously. Retrieve Alice's Access record:

```bash
curl "http://127.0.0.1:8003/access/$RESERVATION_ID" \
  -H "Authorization: Bearer $ALICE_TOKEN"
```

The record may not exist immediately; retry until processing completes. Bob's
token receives a concealed 404 for Alice's reservation and Access record.

## Error Handling

Application-generated `401`, `403`, `404`, `409`, and `503` responses use:

```json
{
  "error": "RESOURCE_NOT_FOUND",
  "message": "The requested resource was not found.",
  "details": {
    "resourceId": "room-204"
  }
}
```

FastAPI/Pydantic validation errors remain standard `422 Unprocessable Entity` responses.

## Database Design

### Resource Service

Database/collection:

```text
resource_db.resources
```

Stored fields:

```text
resourceId
name
type
building
capacity
features
status
```

Indexes:

- unique `resourceId`
- compound query index on `type + status`

### Reservation Service

Database/collection:

```text
reservation_db.reservations
```

Stored fields:

```text
reservationId
resourceId
userId
slot
status
createdAt
```

`slot` and `createdAt` are stored as BSON datetimes.

Indexes include:

- unique `reservationId`
- query-driven slot lookup index
- query-driven user listing/order index

Cancellation uses one atomic update matching:

```text
reservationId
AND userId
AND status == CONFIRMED
```

## Functional Tests

Deliverable 1 requires exactly ten HTTP functional tests in:

```text
tests/d1/test_functionality.py
```

They use the published service URLs at ports 8001 and 8002.

The tests cover:

1. create a valid resource
2. reject invalid resource capacity
3. retrieve a created resource
4. filter resources
5. update a resource
6. create a reservation for an active resource
7. reject a reservation for a disabled resource
8. reject an occupied slot
9. list only the requesting user's reservations
10. cancel a reservation

Run them after Compose is healthy:

```bash
.venv/bin/python -m pytest tests/d1/test_functionality.py
```

## Service Tests

```bash
./scripts/test.sh
```

## Code Quality

```bash
python -m ruff check .
python -m ruff format --check .
```

To apply formatting:

```bash
python -m ruff format .
```

## Generated API Documentation

FastAPI generates interactive Swagger documentation and OpenAPI JSON for all three HTTP services.

With the complete system running, open:

### Resource Service

- Swagger UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

### Reservation Service

- Swagger UI: `http://127.0.0.1:8002/docs`
- OpenAPI JSON: `http://127.0.0.1:8002/openapi.json`

### Access Service

- Swagger UI: `http://127.0.0.1:8003/docs`
- OpenAPI JSON: `http://127.0.0.1:8003/openapi.json`

Use Swagger's Authorize control to provide a Bearer token for protected
operations. Resource reads, health, documentation, and OpenAPI endpoints are public.

## Export OpenAPI Contracts

With all three services running:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8001/openapi.json \
  --output contracts/resource-service.openapi.json
```

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8002/openapi.json \
  --output contracts/reservation-service.openapi.json
```

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8003/openapi.json \
  --output contracts/access-service.openapi.json
```

The exported files must match the live `/openapi.json` documents at submission time.
Protected operations must declare `BearerAuth` and document their 401, 403,
and 503 responses.

## Stop the Application

Stop containers while preserving persistent data, using the same overlays as
the startup command:

```bash
./scripts/d3/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  --file infrastructure/compose.d3-concurrency.yaml \
  down
```

Do not use `--volumes` during normal shutdown if you want to preserve stored data.
