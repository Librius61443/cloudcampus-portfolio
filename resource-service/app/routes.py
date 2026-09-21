"""Resource Service REST API adapter.

Define an ``APIRouter`` with prefix ``/resources`` and implement POST and GET
on ``/resources`` plus GET and PATCH on ``/resources/{resourceId}``. Declare
request and response models, aliases, path/query validation, success statuses,
and documented error schemas so generated OpenAPI matches handout Section 8.

Obtain the Resource repository through a FastAPI dependency, call repository
operations, and translate controlled failures to the required HTTP responses.
Keep routes thin: MongoDB queries, client creation, serialization details, and
environment loading do not belong here. ``main.py`` activates this router with
``include_router()``; definitions in this file are not public until included.
"""

# TODO(deliverable-3): Require RESOURCE_MANAGER for POST and PATCH. Document
# 401, 403, and 503; keep Resource GET operations public.
