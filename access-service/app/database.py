"""Access MongoDB connection lifecycle.

TODO(deliverable-2): Receive validated settings, create the PyMongo client,
select only the configured ``access_db``, and confirm connectivity during
process startup. Return objects that allow each Access runtime process to
provide the authorized database to its repository and close its own client
during shutdown.

Do not define Access collection operations, create application indexes, read
Resource or Reservation databases, or make HTTP and RabbitMQ decisions here.
Those responsibilities belong to the repository and the relevant runtime
composition root.
"""
