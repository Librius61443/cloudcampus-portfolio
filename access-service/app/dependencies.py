"""FastAPI dependencies for the Access HTTP process."""

from fastapi import Request

from .repository import AccessRepository


def get_repository(request: Request) -> AccessRepository:
    # Directly from Copilot: resolve the repository from application state so routes use the lifespan-owned database instead of constructing a new client per request.
    return request.app.state.access_repository
