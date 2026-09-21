"""Resource Service persistence and query operations.

Implement the repository boundary around the ``resources`` collection. It
receives an already authorized PyMongo ``Database`` from ``database.py`` and
implements index creation, insertion, retrieval by ``resourceId``, combined
filtering with deterministic ordering, and partial updates.

An application index is created for a CloudCampus invariant or query, unlike
MongoDB's automatic ``_id`` index. Create the required unique ``resourceId``
index and at least one justified query-driven index from handout Section 11.
Index creation must be safe to repeat during startup.

Translate duplicate-key errors into an application-level failure, omit MongoDB
``_id`` from returned data, and return validated models. Do not read ``.env``,
create unrelated clients, define HTTP routes, or choose HTTP status codes here.
"""
