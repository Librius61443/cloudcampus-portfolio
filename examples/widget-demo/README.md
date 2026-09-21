# Widget demo

This unrelated example demonstrates FastAPI, Pydantic, and PyMongo without
providing any CloudCampus domain implementation.

The example separates application concerns:

- `models.py` defines Pydantic request and response data;
- `routes.py` defines an `APIRouter` and retrieves an `app.state` dependency;
- `main.py` initializes that state through an asynchronous lifespan and calls
  `include_router()`;
- `repository.py` independently demonstrates selected PyMongo patterns;
- `supplier_client.py` demonstrates an outbound HTTP adapter with a finite
  timeout, response validation, and controlled failure translation.

Run the API with:

```bash
python -m uvicorn main:app --reload --port 8090
```

`repository.py` demonstrates:

- accepting a service-owned `Database` object
- accessing a MongoDB collection
- creating a query-driven unique index
- inserting a Pydantic model as a document
- querying without exposing MongoDB's internal `_id`
- translating a driver exception into an application exception

The repository deliberately does not create a `MongoClient` or contain a
connection string. A real application supplies an authorized database through
configuration. This example must not connect to either CloudCampus database.

The lifespan is `async` because FastAPI executes it through the ASGI lifecycle.
The example route remains an ordinary synchronous `def`. Code before the
lifespan `yield` runs during startup; the `finally` block runs during shutdown.

## Public and stored models

`Widget` is the public API representation. `StoredWidget` extends it with
`warehouse_bin` and `reserved_quantity`, which are useful to the warehouse but
are not part of the HTTP contract.

The stored model validates a relationship between two properties:
`reserved_quantity` cannot exceed `quantity`. This demonstrates validation that
must inspect the complete model rather than one property in isolation.

The create route deliberately returns a `StoredWidget` while declaring
`response_model=Widget`. FastAPI serializes only the fields declared by the
public response model, so the warehouse fields do not appear in the response
or the public OpenAPI schema. Run the example and inspect its HTTP response and
generated OpenAPI document to observe this behavior.

The repository accepts and reconstructs `StoredWidget`, demonstrating that a
persistence representation may contain additional internal data while routes
continue to expose the smaller public representation.

The tests show:

- valid and invalid whole-model warehouse state;
- persistence of internal warehouse fields;
- omission of internal fields from JSON responses; and
- omission of internal fields from the public OpenAPI schema.
