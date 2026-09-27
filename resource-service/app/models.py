"""Resource Service API data and validation models.

Implement Pydantic models for the Resource status values, creation request,
complete response, and partial update described in handout Sections 7 and 8.
Use the documented JSON aliases such as ``resourceId`` and ``type``. Reject
unknown fields and validate identifiers, text, capacity, features, and status.
`capacity` must use strict JSON integer validation so booleans, floats, strings,
and numeric strings are rejected.

Creation requires the complete representation. PATCH fields are optional, but
the body cannot be empty and cannot contain ``resourceId`` or null values.
This module contains no routes, HTTP status decisions, MongoDB calls, or
environment loading. The internal model inheritance structure is your choice.
"""

from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints, model_validator


class StatusValues(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class ResourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_by_name=True)

    resource_id: Annotated[
        str, StringConstraints(min_length=1, strip_whitespace=True), Field(alias="resourceId")
    ]
    name: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]
    resource_type: Annotated[
        str, StringConstraints(min_length=1, strip_whitespace=True), Field(alias="type")
    ]
    building: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]

    capacity: StrictInt = Field(gt=0)
    features: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]] = []
    status: StatusValues


# ^ data model for resources with the required constraints for each field


class ResourcesResponse(ResourceCreate):
    model_config = ConfigDict(extra="forbid", validate_by_name=True)


# ^ data model for responses (GET requests for resources), no feild constraints as they're not redefined


class ResourceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_by_name=True)

    name: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)] | None = None
    resource_type: (
        Annotated[str, StringConstraints(min_length=1, strip_whitespace=True), Field(alias="type")]
        | None
    ) = None
    building: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)] | None = None

    capacity: Annotated[StrictInt, Field(gt=0)] | None = None
    features: (
        list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]] | None
    ) = None
    status: StatusValues | None = None

    @model_validator(mode="before")
    @classmethod
    def validate_patch_constr(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if not data:
                raise ValueError("Body format should not be empty")
            if "resourceId" in data:
                raise ValueError("resourceId cannot be updated")

            null_keys = [k for k, v in data.items() if v is None]
            if null_keys:
                raise ValueError("Fields should not be null")
        return data


# data model for patches, checks for unknown fields, null values, invalid fields and resourceId
# may modify error logic later
