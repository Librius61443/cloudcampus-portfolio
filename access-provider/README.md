# Supplied Access Provider

This directory is a complete course-supplied dependency for Deliverable 2.
Do not modify its application code, Dockerfile, or HTTP contract.

Start it through the D2 Compose support and verify `GET /health` on port 8004.
The `/_test` operations are wrapped by the supplied
`tests/d2/support.py` student-test helper.
CloudCampus application code must not call them; it calls the provider only
through the supplied `AccessProviderClient`.
