"""Reservation Service MongoDB connection lifecycle.

Receive validated settings, create a timezone-aware PyMongo client, select only
``reservation_db``, and confirm connectivity during application startup. Return
objects that allow ``main.py`` to provide the authorized database to the
repository and close the client during shutdown.

Do not read Resource Service data, define reservation queries, create
application indexes, or make HTTP decisions here. Those responsibilities
belong to ``resource_client.py``, ``repository.py``, and ``routes.py``.
"""
