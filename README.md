# CloudCampus

CloudCampus is the semester project for CSSD3111: Software Development for
Cloud Computing. Students incrementally develop two independently deployable
Python microservices for managing and reserving shared campus resources.

This repository is the **starter project**. It supplies a reproducible
development environment, minimal health endpoints, tests, examples, and
project tooling. It deliberately does not implement CloudCampus business
functionality.

Begin with the separately supplied
`CSSD3111_CloudCampus_Starter_Repository_Guide.pdf`. The requirements for each
stage are defined in its separately supplied Deliverable PDF, beginning with
`CSSD3111_Deliverable_1_Student_Handout.pdf`.

## Supplied starter functionality

- Minimal Resource Service and Reservation Service FastAPI applications
- One health endpoint and test per service
- Documented application-module scaffolds for both services
- MongoDB with separate service databases, users, and credentials
- Persistent Docker volume and private Compose network
- Placeholder Dockerfiles and Compose application entries
- D1 lifecycle and HTTP-client tools, plus clearly labelled support tools for later deliverables
- Unrelated FastAPI, Pydantic, PyMongo, and RabbitMQ examples
- Ruff code-quality configuration
- Starter GitHub Actions workflow
- OpenAPI export instructions
- Pre-supplied future-deliverable scaffolds for RabbitMQ, Access, and the
  deterministic Access Provider; these are not Deliverable 1 requirements
- Deliverable 3 Hadoop infrastructure, deterministic datasets, public checks,
  and an Analytics Worker scaffold containing the supplied HDFS adapter

## Not supplied

- CloudCampus resource or reservation endpoints
- Domain-specific Pydantic models
- Collections, repositories, queries, or application indexes
- Cross-service resource validation
- CloudCampus business rules or error representation
- Completed application containers or Compose service definitions
- Final exported OpenAPI contracts

Students implement the application items above during Deliverable 1 and write the ten straightforward functional tests required by the handout.

## Prerequisites

- Git
- Python 3.12.13
- Docker Engine or Docker Desktop
- Docker Compose v2 (`docker compose`)
- Bash
- curl for exporting OpenAPI files
- PyCharm or another Python editor (optional)

Verify the main tools:

```bash
git --version
python3 --version
docker --version
docker compose version
```

## Repository structure

```text
cloudcampus/
|-- .github/workflows/       GitHub Actions workflow
|-- contracts/               exported OpenAPI contracts
|-- examples/                sample requests and unrelated technology examples
|-- infrastructure/          Docker Compose and MongoDB initialization
|-- access-provider/          supplied deterministic Access Provider
|-- access-service/           Access project scaffold and supplied provider client
|-- analytics-worker/        Analytics Worker scaffold and supplied HDFS adapter
|-- datasets/d3/             deterministic D3 input and expected result
|-- reservation-service/      Reservation Service application and tests
|-- resource-service/         Resource Service application and tests
|-- scripts/                 lifecycle, client, analytics, and security commands
|-- tests/                   one functional-test template per deliverable
|-- .env.example             local configuration template
|-- pyproject.toml           shared development-tool configuration
`-- requirements-dev.txt     shared development dependencies
```

## Initial setup

Run all commands in this section from the repository root.

Create the repository-root configuration required by Docker Compose:

```bash
cp .env.example .env
```

Replace every placeholder password in `.env` with a URL-safe local development
value. Do not use a personal or institutional password.

If you will run or debug either Deliverable 1 Python service directly on the
host, including through PyCharm, create its service-local configuration:

```bash
cp resource-service/.env.example resource-service/.env
cp reservation-service/.env.example reservation-service/.env
```

Use the same Resource Service and Reservation Service passwords that you placed
in the repository-root `.env`. Alternatively, provide the same service variables
through the PyCharm run configuration or shell environment.

The repository-root `.env` supplies Compose interpolation values. Service-local
`.env` files are only for host or PyCharm processes and use `127.0.0.1`.
Containers do not read or mount them; Compose injects container runtime
variables through `compose.yaml`. Every `.env` file is ignored by Git and must
never be committed.

Create and activate a project-level virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install the development tools and Deliverable 1 service dependencies:

```bash
python -m pip install \
  --requirement requirements-dev.txt \
  --requirement resource-service/requirements.txt \
  --requirement reservation-service/requirements.txt
```

The shared virtual environment is a local-development convenience. Each
service retains its own runtime dependency file and container build context.

## Start MongoDB for local development

Before the application containers are complete, start only MongoDB by naming it explicitly:

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  up --detach mongodb
```

This starts only the named `mongodb` service. After completing both Dockerfiles and application entries, use the complete-system command in the container section.

Check its status with:

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  ps
```

MongoDB may briefly report `starting`; it should then become `healthy`.

### Database ownership

| Service | Database | Account scope |
| --- | --- | --- |
| Resource Service | `resource_db` | read/write on `resource_db` only |
| Reservation Service | `reservation_db` | read/write on `reservation_db` only |

Both logical databases use one MongoDB container. Direct access to a database owned by another service is prohibited.

## Run the services locally

The service processes run directly from the virtual environment at the starter
stage. Open two terminals.

Terminal 1:

```bash
cd resource-service
../.venv/bin/python -m uvicorn app.main:app --env-file .env --reload --port 8001
```

Terminal 2:

```bash
cd reservation-service
../.venv/bin/python -m uvicorn app.main:app --env-file .env --reload --port 8002
```

Available starter URLs:

| Service | Health | Swagger UI | OpenAPI JSON |
| --- | --- | --- | --- |
| Resource | <http://localhost:8001/health> | <http://localhost:8001/docs> | <http://localhost:8001/openapi.json> |
| Reservation | <http://localhost:8002/health> | <http://localhost:8002/docs> | <http://localhost:8002/openapi.json> |

Only the health endpoints exist in the starter. CloudCampus domain requests
correctly return `404 Not Found` until students implement them.

## PyCharm configuration

Open the repository root as the PyCharm project and select `.venv` as the
project interpreter.

Create a Python run configuration for each service:

| Setting | Resource Service | Reservation Service |
| --- | --- | --- |
| Module name | `uvicorn` | `uvicorn` |
| Parameters | `app.main:app --env-file .env --reload --port 8001` | `app.main:app --env-file .env --reload --port 8002` |
| Working directory | `resource-service` | `reservation-service` |

The working directories are important because both independent services use a
top-level package named `app`. Each run configuration therefore loads the
`.env` file belonging to that service. These host-only files use
`127.0.0.1`; container configuration instead uses Compose service names.

## Lifecycle commands

The scripts work from any directory inside the repository.

| Command | Effect |
| --- | --- |
| `./scripts/start.sh` | Build and start the complete system after both application entries are implemented |
| `./scripts/stop.sh` | Stop containers while preserving MongoDB data |

## Tests and code quality

The three supplied service health tests remain small development checks. Run
all three with:

```bash
./scripts/test.sh
```

After the complete D1 system is implemented and running through Compose, write and run the ten HTTP functional tests defined in handout Section 13:

```bash
.venv/bin/python -m pytest tests/d1/test_functionality.py
```

In Deliverable 2, implement the ten distributed-system tests in the separate
supplied template and run them against the complete D2 Compose system:

```bash
.venv/bin/python -m pytest tests/d2/test_functionality.py
```

The small `tests/d2/support.py` module contains only helpers used by these ten
tests. The files `auth.py` and `token_verifier.py`, the Keycloak configuration,
the Analytics Worker, and the Hadoop files belong to Deliverable 3. Do not
implement or modify them during Deliverable 2.

Run code-quality checks from the repository root:

```bash
python -m ruff check .
python -m ruff format --check .
```

Apply formatting when required with `python -m ruff format .`.

## HTTP client and sample requests

With the Resource Service running:

```bash
python scripts/client.py GET http://localhost:8001/health
```

The files under `examples/requests/` are optional HTTP request bodies for
manual checks. They are not database seed data and do not replace persistence.
After implementing the endpoints, run these requests in order:

```bash
python scripts/client.py \
  POST \
  http://localhost:8001/resources \
  --data examples/requests/create-resource.json

python scripts/client.py \
  POST \
  http://localhost:8002/reservations \
  --user-id user-41 \
  --data examples/requests/create-reservation.json
```

Both POST requests correctly return `404` in the unchanged starter. They become
usable only after the corresponding Deliverable 1 endpoints are implemented.

Client exit codes are `0` for HTTP success, `1` for an HTTP error response, and
`2` for a client input, connection, or timeout failure.

## Technology example

The Widget example demonstrates FastAPI, Pydantic, and PyMongo in a domain
unrelated to CloudCampus:

```bash
cd examples/widget-demo
../../.venv/bin/python -m uvicorn main:app --reload --port 8090
```

Open <http://localhost:8090/docs>. Neither CloudCampus service may import the
Widget example.

## Container placeholders

Build the supplied placeholder images:

```bash
docker build --tag cloudcampus-resource-starter resource-service
docker build --tag cloudcampus-reservation-starter reservation-service
```

The placeholder images intentionally inherit the base Python command and are
not complete application containers. The starter supplies standard Python
container environment settings. During Deliverable 1, students add a non-root
runtime user, the assigned port, and the Uvicorn command; complete the Compose
entries and Compose health checks; and make this command start the full system:

```bash
docker compose \
  --env-file .env \
  --file infrastructure/compose.yaml \
  up --build
```

## API contracts

See `contracts/README.md` for the Deliverable 1 OpenAPI filenames and export commands. Export the Resource and Reservation contracts only after all required operations and response metadata are implemented.

## Continuous integration

GitHub Actions runs on pull requests, pushes to `main`, and manual dispatch. The
starter workflow performs:

- Ruff linting
- Ruff formatting verification
- Resource Service tests
- Reservation Service tests

The workflow covers the whole semester. Jobs displayed as `[Shared from D1]` begin in Deliverable 1 and remain in later deliverables. Jobs displayed as `[D2 support]` or `[D3 support]` are supplied early but are not D1 implementation tasks; do not remove or complete them during D1. Implement the required `system-tests` job, which starts the complete D1 system and runs `tests/d1/test_functionality.py`. The D2 and D3 support jobs remain in the semester workflow but are not D1 tasks.

## Troubleshooting

### Docker socket permission denied

Ensure the current user can access the Docker daemon. On Linux, this commonly
requires membership in the privileged `docker` group followed by a full logout
and login. Do not make `/var/run/docker.sock` world-writable.

### MongoDB refuses to start on Linux kernels 6.19 through 7.0.13

Run `uname -r` to check the host kernel. MongoDB 8.0 is incompatible with Linux
kernel versions 6.19 through 7.0.13 and refuses to start, including when it runs
in Docker. Use the supported course Ubuntu environment, Docker Desktop with a
supported Linux VM, or a supported kernel outside that range. See the
[MongoDB 8.0 release notes](https://www.mongodb.com/docs/v8.0/release-notes/8.0/)
for the current compatibility notice.

### Port already in use

Stop the process using ports `27017`, `8001`, `8002`, or `8090`, or select a
different local development port.

### Client reports connection refused

Start the target service and confirm its health URL before sending the request.

## Starter status

The repository is ready when MongoDB becomes healthy, both health endpoints
work locally, the quality gate passes, and the GitHub Actions starter workflow
is green. CloudCampus business functionality begins in Deliverable 1.

## Deliverable 3 supplied security environment

The D3 support includes a pinned, preconfigured Keycloak service, deterministic
course identities, fixed OIDC environment values, a token helper, and the
complete provider-independent token verifier. Read `contracts/security.md` and
the Deliverable 3 handout before implementing the D3 service changes.

After adding the `KEYCLOAK_*` values from `.env.example` to your uncommitted
root `.env`, start the supplied identity provider with:

```bash
./scripts/d3/compose.sh up --detach --wait keycloak
```

Keycloak is available at <http://127.0.0.1:8080>. Acquire short-lived tokens
without printing them:

```bash
ALICE_TOKEN="$(./scripts/d3/token.sh alice)"
BOB_TOKEN="$(./scripts/d3/token.sh bob)"
CAROL_TOKEN="$(./scripts/d3/token.sh carol)"
```

The service-local `.env.example` files contain host/PyCharm OIDC values. The
D3 security Compose overlay contains container values. Do not modify the
supplied realm or verifier, commit credentials or tokens, or retain
`X-User-Id` as an identity fallback.

The starter includes one template for the ten Deliverable 3 tests:

```bash
.venv/bin/python -m pytest tests/d3/test_functionality.py
```

Use the supplied operational scripts to run Hadoop jobs and acquire tokens.

The four public D3 commands are:

- `scripts/d3/compose.sh` for the complete D3 Compose environment;
- `scripts/d3/hdfs.sh` for inspecting HDFS;
- `scripts/d3/analytics.sh` for running, inspecting, and validating datasets;
- `scripts/d3/token.sh` for acquiring a course identity token.

Other files under `scripts/d3/` implement these commands. They are supplied
complete and are not student implementation files.
