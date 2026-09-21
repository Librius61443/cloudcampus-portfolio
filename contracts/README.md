# API contracts

FastAPI generates each service's OpenAPI document from its routes, parameters, Pydantic models, status codes, and response metadata. Do not write the exported JSON files by hand.

## Deliverable 1

Deliverable 1 requires exactly these two files:

- `resource-service.openapi.json`
- `reservation-service.openapi.json`

After both completed services are running, export their live documents from the repository root:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8001/openapi.json \
  --output contracts/resource-service.openapi.json

curl --fail --silent --show-error \
  http://127.0.0.1:8002/openapi.json \
  --output contracts/reservation-service.openapi.json
```

Export the files again after changing a route, model, validation rule, status code, or response declaration. The submitted files must match the live `/openapi.json` responses. The complete D1 requirements are in handout Section 15.

## Deliverable 2

Deliverable 2 adds the Access HTTP API and therefore adds:

- `access-service.openapi.json`

Export it from the completed Access Service:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8003/openapi.json \
  --output contracts/access-service.openapi.json
```

The RabbitMQ lifecycle-event contract is supplied separately in `reservation-events.md`; do not replace it with an OpenAPI document.

## Deliverable 3 security update

After completing Deliverable 3 authentication and authorization, export all three OpenAPI files again. Each protected operation must declare the `BearerAuth` security scheme and its required error responses.

The final Reservation and Access contracts must not declare `X-User-Id`. Reservation ownership comes from the verified Bearer token. Resource catalogue reads remain public; Resource creation and update require a Bearer token. Health, `/docs`, and `/openapi.json` remain public for every service.
