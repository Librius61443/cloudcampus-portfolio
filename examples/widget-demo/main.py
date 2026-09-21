"""Application wiring and lifespan for the unrelated Widget example."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from routes import router


@asynccontextmanager
async def application_lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Initialize state before requests and release it during shutdown."""

    application.state.widget_id = "widget-example"

    try:
        yield
    finally:
        del application.state.widget_id


def create_app() -> FastAPI:
    application = FastAPI(
        title="Widget Technology Example",
        version="1.0.0",
        lifespan=application_lifespan,
    )
    application.include_router(router)
    return application


app = create_app()
