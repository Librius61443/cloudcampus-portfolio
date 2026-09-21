"""Supplied deterministic Access Provider application."""

from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Request, status

from app.models import CredentialRequest, CredentialResponse, RequestObservation
from app.state import IdempotencyConflictError, ProviderState

IdempotencyKey = Annotated[
    str,
    Header(
        alias="Idempotency-Key",
        min_length=1,
        pattern=r".*\S.*",
    ),
]


def create_app(*, provider_state: ProviderState | None = None) -> FastAPI:
    """Construct the supplied deterministic provider application."""

    application = FastAPI(
        title="CloudCampus Access Provider",
        description="Supplied deterministic credential-generation dependency.",
        version="1.0.0",
    )
    application.state.provider = provider_state or ProviderState()

    @application.get("/health", tags=["platform"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "access-provider",
        }

    @application.post(
        "/credentials",
        response_model=CredentialResponse,
        response_model_by_alias=True,
        status_code=status.HTTP_201_CREATED,
    )
    def generate_credential(
        payload: CredentialRequest,
        idempotency_key: IdempotencyKey,
        request: Request,
    ) -> CredentialResponse:
        try:
            return request.app.state.provider.generate(
                idempotency_key,
                payload,
            )
        except IdempotencyConflictError as error:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency-Key was reused for a different request",
            ) from error

    @application.post("/_test/reset", include_in_schema=False)
    def reset(request: Request) -> dict[str, str]:
        request.app.state.provider.reset()
        return {"status": "reset"}

    @application.post("/_test/pause", include_in_schema=False)
    def pause_all(request: Request) -> dict[str, str]:
        request.app.state.provider.pause_all()
        return {"status": "paused"}

    @application.post("/_test/pause/{event_id}", include_in_schema=False)
    def pause(event_id: str, request: Request) -> dict[str, str]:
        request.app.state.provider.pause(event_id)
        return {"status": "paused"}

    @application.post("/_test/release", include_in_schema=False)
    def release_all(request: Request) -> dict[str, str]:
        request.app.state.provider.release_all()
        return {"status": "released"}

    @application.post("/_test/release/{event_id}", include_in_schema=False)
    def release(event_id: str, request: Request) -> dict[str, str]:
        request.app.state.provider.release(event_id)
        return {"status": "released"}

    @application.get(
        "/_test/requests/by-reservation/{reservation_id}",
        response_model=RequestObservation,
        response_model_by_alias=True,
        include_in_schema=False,
    )
    def observe_reservation(
        reservation_id: str,
        request: Request,
    ) -> RequestObservation:
        return request.app.state.provider.observe_reservation(reservation_id)

    @application.get(
        "/_test/requests/{event_id}",
        response_model=RequestObservation,
        response_model_by_alias=True,
        include_in_schema=False,
    )
    def observe(event_id: str, request: Request) -> RequestObservation:
        return request.app.state.provider.observe(event_id)

    return application


app = create_app()
