# CloudCampus — Deliverable 1

CloudCampus is the Deliverable 1 project for **CSSD3111: Software Development for Cloud Computing**.

This version contains two independently deployable FastAPI microservices:

- **Resource Service** — manages campus resources
- **Reservation Service** — creates, lists, retrieves, and cancels reservations

MongoDB runs as a shared container, but each service owns only its own database.

## Team Members & GitHub URL

- Long Vo
- Neharika Boddakayala
- Bhagya Vithanage 

URL: https://github.com/ca-yorku-markham/f26-lse-cssd3111-g01.git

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

## Service URLs

### Resource Service

- API: `http://127.0.0.1:8001`
- Health: `http://127.0.0.1:8001/health`
- Swagger UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

### Reservation Service

- API: `http://127.0.0.1:8002`
- Health: `http://127.0.0.1:8002/health`
- Swagger UI: `http://127.0.0.1:8002/docs`
- OpenAPI JSON: `http://127.0.0.1:8002/openapi.json`

## API Endpoints

### Resource Service

```text
GET    /health
POST   /resources
GET    /resources
GET    /resources/{resourceId}
PATCH  /resources/{resourceId}
```

Supported filters:

```text
type
building
status
minCapacity
```

### Reservation Service

```text
GET    /health
POST   /reservations
GET    /reservations
GET    /reservations/{reservationId}
POST   /reservations/{reservationId}/cancel
```

All Reservation Service operations except `/health` require the `X-User-Id` header.

Supported filters:

```text
status
date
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

## GitHub Actions

Deliverable 1 uses these required CI jobs:

```text
quality
service-tests
system-tests
```

The `system-tests` job should validate Compose, start the complete application, wait for healthy containers, run the ten functional tests, print logs on failure, and always clean up its CI containers/volumes.

## Submission Checklist

Before submission:

- both services build and start
- MongoDB is healthy and persistent
- each service uses only its own database credentials
- all ten functional tests pass
- Ruff passes
- GitHub Actions passes
- both OpenAPI files are exported and current
- README instructions work from a clean checkout
- final commit is pushed

Create the required tag:

```bash
git tag deliverable-1
git push origin deliverable-1
```

The `deliverable-1` tag must point to the final graded commit.
