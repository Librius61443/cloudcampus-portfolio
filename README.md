# CloudCampus — Deliverables 1 and 2

CloudCampus is the Deliverables 1 and 2 project for **CSSD3111: Software Development for Cloud Computing**.

This version contains two independently deployable FastAPI microservices:

- **Resource Service** — manages campus resources
- **Reservation Service** — creates, lists, retrieves, and cancels reservations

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

Replace the placeholders above with your actual team information before submission.

## Deliverable 2 setup

Deliverable 2 adds the Access Service, Access Worker, supplied Access Provider,
RabbitMQ, and a RabbitMQ-backed reservation event flow to the Deliverable 1
system.

### Configure the environment

Run these commands from the repository root. Copy the environment template and
replace every `replace-with-...` value with a local development value. Do not
commit `.env`.

```bash
cp .env.example .env
```

The required D2 values are:

- MongoDB root, Resource Service, Reservation Service, and Access Service credentials
- RabbitMQ username, password, and virtual host
- Access Provider URL and timeout

### Build, start, and stop the complete D2 system

Start the complete D2 system, including the second Reservation Service used by
the concurrency test:

```bash
./scripts/d2/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  up --build --detach --wait
```

Check container health:

```bash
./scripts/d2/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  ps
```

Stop the system and remove its containers and local test volumes:

```bash
./scripts/d2/compose.sh \
  --file infrastructure/compose.d2-concurrency.yaml \
  down --volumes --remove-orphans
```

The `down --volumes` command removes local MongoDB and RabbitMQ test data.

### Access Worker and RabbitMQ Management

The Access Worker is started automatically by the complete D2 Compose command.
To run it manually after the supporting services are healthy:

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  --file infrastructure/compose.d2-support.yaml \
  run --rm access-worker
```

RabbitMQ Management is available at:

<http://127.0.0.1:15672>

Sign in with `RABBITMQ_USERNAME` and `RABBITMQ_PASSWORD` from `.env`. The D2
topology uses the durable `reservation.events` exchange and `access.events`
queue.

### Run the tests

Run the D1 tests against the Deliverable 1 services:

```bash
python -m pytest tests/d1/test_functionality.py
```

Run all ten D2 black-box tests against the complete D2 system:

```bash
python -m pytest tests/d2/test_functionality.py
```

The D2 suite covers concurrent booking, confirmation and cancellation events,
provider pause and release behavior, owner isolation, idempotency, and
not-found responses.

### Service APIs and documentation

| Service | API | OpenAPI documentation |
| --- | --- | --- |
| Resource Service | <http://127.0.0.1:8001> | <http://127.0.0.1:8001/docs> |
| Reservation Service | <http://127.0.0.1:8002> | <http://127.0.0.1:8002/docs> |
| Access Service | <http://127.0.0.1:8003> | <http://127.0.0.1:8003/docs> |
| Access Provider | <http://127.0.0.1:8004> | <http://127.0.0.1:8004/docs> |

The service OpenAPI JSON documents are also available at each service's
`/openapi.json` endpoint.

### Export and validate the Access Service OpenAPI contract

With the complete D2 system running, export the contract:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8003/openapi.json \
  --output access-service/openapi.json
```

Validate that the exported document is valid JSON and contains the required
Access endpoint:

```bash
python -c "import json; from pathlib import Path; p=json.loads(Path('access-service/openapi.json').read_text()); assert p['openapi']; assert '/access/{reservationId}' in p['paths']; print('Access OpenAPI contract: valid')"
```

The exported file is a local validation artifact and should not be committed
unless the deliverable instructions explicitly require a checked-in snapshot.

## Deliverable 2 submission checklist

Before submission, verify all of the following:

1. Deliverable 1 and Deliverable 2 functionality works correctly.
2. The automated test suites pass locally and in CI.
3. The four required CI jobs pass: Code quality, Service tests, System Tests,
   and D2 Messaging integration.
4. The completed work is merged into `main`.
5. The required `deliverable-2` Git tag is created on the final `main` commit
   and pushed to GitHub.

After the final CI run passes on `main`, create and push the tag:

```bash
git switch main
git pull --ff-only origin main
git tag -a deliverable-2 -m "CSSD3111 Deliverable 2"
git push origin deliverable-2
```

Confirm the tag points to the final commit:

```bash
git show --no-patch --decorate deliverable-2
```

## Architecture

```text
Client / Tests
   |        |
   v        v
Resource Service <--- Reservation Service
   |                   |
   v                   v
resource_db        reservation_db
        \           /
          MongoDB
```

The Reservation Service validates resources by calling the Resource Service over HTTP. It does not access `resource_db` directly.

## Technology Stack

- Python 3.12.13
- FastAPI / Pydantic
- PyMongo / MongoDB
- HTTPX
- pytest
- Ruff
- Docker / Docker Compose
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

Run from the repository root.

Create the root environment file:

```bash
cp .env.example .env
```

Replace placeholder passwords with local development values. Do not commit `.env`.

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install \
  --requirement requirements-dev.txt \
  --requirement resource-service/requirements.txt \
  --requirement reservation-service/requirements.txt
```

## Run the Complete Application

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  up --build --detach --wait
```

This starts:

- `mongodb`
- `resource-service`
- `reservation-service`

MongoDB data is stored in the persistent `mongodb_data` volume.

## Accessing and Using the APIs

Start the complete system first:

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  up --build --detach --wait
```

### Resource Service

Base URL: `http://127.0.0.1:8001`

Health check:

```bash
curl http://127.0.0.1:8001/health
```

Create a resource:

```bash
curl -X POST http://127.0.0.1:8001/resources \
  -H "Content-Type: application/json" \
  -d '{
    "resourceId": "room-204",
    "name": "Computer Laboratory 204",
    "type": "computer-lab",
    "building": "Technology Building",
    "capacity": 35,
    "features": ["projector", "accessible"],
    "status": "ACTIVE"
  }'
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
curl http://127.0.0.1:8001/resources/room-204
```

Update a resource:

```bash
curl -X PATCH http://127.0.0.1:8001/resources/room-204 \
  -H "Content-Type: application/json" \
  -d '{"capacity": 40}'
```

### Reservation Service

Base URL: `http://127.0.0.1:8002`

All Reservation Service operations except `/health` require the `X-User-Id` header.

Health check:

```bash
curl http://127.0.0.1:8002/health
```

Create a reservation:

```bash
curl -X POST http://127.0.0.1:8002/reservations \
  -H "Content-Type: application/json" \
  -H "X-User-Id: user-41" \
  -d '{
    "resourceId": "room-204",
    "slot": "2026-10-14T13:00:00Z"
  }'
```

List the requesting user's reservations:

```bash
curl http://127.0.0.1:8002/reservations \
  -H "X-User-Id: user-41"
```

Retrieve one reservation:

```bash
curl http://127.0.0.1:8002/reservations/<reservationId> \
  -H "X-User-Id: user-41"
```

Cancel a reservation:

```bash
curl -X POST http://127.0.0.1:8002/reservations/<reservationId>/cancel \
  -H "X-User-Id: user-41"
```

## Error Handling

Application-generated `404`, `409`, and `503` responses use:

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

FastAPI generates interactive Swagger documentation and OpenAPI JSON for both services.

With the complete system running, open:

### Resource Service

- Swagger UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

### Reservation Service

- Swagger UI: `http://127.0.0.1:8002/docs`
- OpenAPI JSON: `http://127.0.0.1:8002/openapi.json`

The Swagger UI can be used to inspect endpoint schemas and send test requests directly from the browser. Reservation Service requests must include `X-User-Id` where required.

## Export OpenAPI Contracts

With both services running:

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

The exported files must match the live `/openapi.json` documents at submission time.

## Stop the Application

Stop containers while preserving MongoDB data:

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  down
```

Do not use `--volumes` during normal shutdown if you want to preserve database data.
