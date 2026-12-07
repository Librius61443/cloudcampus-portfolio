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

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, status

from .auth import require_resource_manager
from .errors import ApplicationError, ApplicationErrorResponse
from .models import Resource, ResourceCreate, ResourceStatus, ResourceUpdate
from .repository import ResourceIdConflictError, ResourceRepository

router = APIRouter(
    prefix="/resources",
    tags=["resources"],
)


def get_repository(request: Request):
    return request.app.state.repository


RepositoryDependency = Annotated[ResourceRepository, Depends(get_repository)]


@router.post(
    "",
    dependencies=[Depends(require_resource_manager)],
    response_model=Resource,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {
            "model": ApplicationErrorResponse,
            "description": "Authentication required",
        },
        403: {
            "model": ApplicationErrorResponse,
            "description": "Inadequate permissions",
        },
        503: {
            "model": ApplicationErrorResponse,
            "description": "Identity provider unavailable",
        },
        409: {
            "model": ApplicationErrorResponse,
            "description": "Resource identifier already exists",
        },
    },
)
def create_resource(
    resource: ResourceCreate,
    repository: RepositoryDependency,
) -> Resource:
    try:
        return repository.create(resource)

    # Directly from Copilot: catch the repository's real duplicate marker so the original create path returns the intended 409 instead of crashing.
    # except repository.DuplicateResourceError:
    except ResourceIdConflictError:
        raise ApplicationError(
            status_code=status.HTTP_409_CONFLICT,
            error="RESOURCE_ID_CONFLICT",
            message="A resource with this identifier already exists.",
            details={
                "resourceId": resource.resource_id,
            },
        ) from None


@router.get(
    "",
    response_model=list[Resource],
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
)
def list_resources(
    repository: RepositoryDependency,
    resource_type: Annotated[
        str | None,
        Query(alias="type"),
    ] = None,
    building: str | None = None,
    resource_status: Annotated[
        ResourceStatus | None,
        Query(alias="status"),
    ] = None,
    min_capacity: Annotated[
        int | None,
        Query(alias="minCapacity", gt=0),
    ] = None,
) -> list[Resource]:
    return repository.list(
        resource_type=resource_type,
        building=building,
        status=resource_status,
        min_capacity=min_capacity,
    )


@router.get(
    "/{resourceId}",
    response_model=Resource,
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ApplicationErrorResponse,
            "description": "Resource not found",
        },
    },
)
def get_resource(
    repository: RepositoryDependency,
    resource_id: Annotated[
        str,
        Path(alias="resourceId", min_length=1, pattern=r".*\S.*"),
    ],
) -> Resource:
    resource = repository.get(resource_id)

    if resource is None:
        raise ApplicationError(
            status_code=status.HTTP_404_NOT_FOUND,
            error="RESOURCE_NOT_FOUND",
            message="The requested resource was not found.",
            details={
                "resourceId": resource_id,
            },
        )

    return resource


@router.patch(
    "/{resourceId}",
    dependencies=[Depends(require_resource_manager)],
    response_model=Resource,
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
    responses={
        401: {
            "model": ApplicationErrorResponse,
            "description": "Authentication required",
        },
        403: {
            "model": ApplicationErrorResponse,
            "description": "Inadequate permissions",
        },
        503: {
            "model": ApplicationErrorResponse,
            "description": "Identity provider unavailable",
        },
        409: {
            "model": ApplicationErrorResponse,
            "description": "Resource identifier already exists",
        },
    },
)
def update_resource(
    repository: RepositoryDependency,
    updates: ResourceUpdate,
    resource_id: Annotated[
        str,
        Path(alias="resourceId", min_length=1, pattern=r".*\S.*"),
    ],
) -> Resource:
    updated_resource = repository.update(
        resource_id,
        updates.model_dump(
            exclude_unset=True,
            by_alias=True,
        ),
    )

    if updated_resource is None:
        raise ApplicationError(
            status_code=status.HTTP_404_NOT_FOUND,
            error="RESOURCE_NOT_FOUND",
            message="The requested resource was not found.",
            details={
                "resourceId": resource_id,
            },
        )

    return updated_resource
