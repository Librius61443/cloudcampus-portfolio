"""Resource Service MongoDB connection lifecycle.

Receive validated settings, create the PyMongo client, select only
``resource_db``, and confirm connectivity during application startup. Return
objects that allow ``main.py`` to provide the authorized database to the
repository and close the client during shutdown.

Do not define Resource queries, create application indexes, read Reservation
Service data, or make HTTP decisions here. Those responsibilities belong to
``repository.py`` and ``routes.py``.
"""
