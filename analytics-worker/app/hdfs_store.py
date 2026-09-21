"""Course-supplied idempotent storage for Analytics lifecycle events."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from enum import StrEnum
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from uuid import uuid4

DEFAULT_LIVE_ROOT = "/cloudcampus/events/reservations/live"


class HDFSStorageResult(StrEnum):
    """Successful outcomes from storing one logical lifecycle event."""

    STORED = "STORED"
    ALREADY_STORED = "ALREADY_STORED"


class HDFSStorageError(Exception):
    """Raised when durable, consistent HDFS storage cannot be confirmed."""


class _MissingHDFSPathError(Exception):
    """Internal signal that a WebHDFS path does not exist."""


class _HDFSClient(Protocol):
    def mkdirs(self, path: str) -> None: ...

    def read_optional(self, path: str) -> bytes | None: ...

    def create(self, path: str, content: bytes) -> None: ...

    def rename(self, source: str, destination: str) -> bool: ...

    def delete(self, path: str, *, recursive: bool = False) -> bool: ...


class _WebHDFSClient:
    """Small WebHDFS client containing only operations required by the store."""

    def __init__(self, *, base_url: str, timeout_seconds: float) -> None:
        parsed_url = urlsplit(base_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ValueError("base_url must be an absolute HTTP or HTTPS URL")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero")

        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._redirect_host = (
            parsed_url.hostname if parsed_url.hostname in {"127.0.0.1", "localhost"} else None
        )

    def _operation_url(self, path: str, operation: str, **parameters: str) -> str:
        encoded_path = quote(path, safe="/")
        query = urlencode({"op": operation, "user.name": "hadoop", **parameters})
        return f"{self._base_url}/webhdfs/v1{encoded_path}?{query}"

    def _request(self, request: Request, *, missing_ok: bool = False) -> bytes:
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                return response.read()
        except HTTPError as error:
            if missing_ok and error.code == 404:
                raise _MissingHDFSPathError from error
            raise HDFSStorageError(
                f"WebHDFS returned HTTP {error.code} for {request.method}"
            ) from error
        except (TimeoutError, URLError, OSError) as error:
            raise HDFSStorageError("WebHDFS request failed") from error

    def _json_operation(
        self,
        method: str,
        path: str,
        operation: str,
        *,
        missing_ok: bool = False,
        **parameters: str,
    ) -> dict[str, Any]:
        request = Request(
            self._operation_url(path, operation, **parameters),
            method=method,
        )
        body = self._request(request, missing_ok=missing_ok)
        try:
            result = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise HDFSStorageError("WebHDFS returned an unusable JSON response") from error
        if not isinstance(result, dict):
            raise HDFSStorageError("WebHDFS returned an unusable JSON response")
        return result

    def _data_url(self, location: str) -> str:
        """Make DataNode redirects reachable from a host-facing loopback URL."""

        if self._redirect_host is None:
            return location

        parsed_location = urlsplit(location)
        port = f":{parsed_location.port}" if parsed_location.port is not None else ""
        return urlunsplit(
            (
                parsed_location.scheme,
                f"{self._redirect_host}{port}",
                parsed_location.path,
                parsed_location.query,
                parsed_location.fragment,
            )
        )

    def mkdirs(self, path: str) -> None:
        result = self._json_operation("PUT", path, "MKDIRS")
        if result.get("boolean") is not True:
            raise HDFSStorageError(f"WebHDFS could not create directory {path}")

    def read_optional(self, path: str) -> bytes | None:
        try:
            result = self._json_operation(
                "GET",
                path,
                "OPEN",
                missing_ok=True,
                noredirect="true",
            )
        except _MissingHDFSPathError:
            return None

        location = result.get("Location")
        if not isinstance(location, str) or not location:
            raise HDFSStorageError("WebHDFS did not provide a data location for OPEN")
        return self._request(Request(self._data_url(location), method="GET"))

    def create(self, path: str, content: bytes) -> None:
        result = self._json_operation(
            "PUT",
            path,
            "CREATE",
            overwrite="false",
            noredirect="true",
        )
        location = result.get("Location")
        if not isinstance(location, str) or not location:
            raise HDFSStorageError("WebHDFS did not provide a data location for CREATE")
        request = Request(
            self._data_url(location),
            data=content,
            method="PUT",
            headers={"Content-Type": "application/octet-stream"},
        )
        self._request(request)

    def rename(self, source: str, destination: str) -> bool:
        result = self._json_operation(
            "PUT",
            source,
            "RENAME",
            destination=destination,
        )
        value = result.get("boolean")
        if not isinstance(value, bool):
            raise HDFSStorageError("WebHDFS returned an unusable RENAME response")
        return value

    def delete(self, path: str, *, recursive: bool = False) -> bool:
        result = self._json_operation(
            "DELETE",
            path,
            "DELETE",
            recursive=str(recursive).lower(),
        )
        value = result.get("boolean")
        if not isinstance(value, bool):
            raise HDFSStorageError("WebHDFS returned an unusable DELETE response")
        return value


class HDFSEventStore:
    """Store one canonical NDJSON file for each unique lifecycle event ID."""

    def __init__(
        self,
        *,
        webhdfs_url: str,
        timeout_seconds: float,
        root_path: str = DEFAULT_LIVE_ROOT,
        _client: _HDFSClient | None = None,
    ) -> None:
        normalized_root = root_path.rstrip("/")
        if not normalized_root.startswith("/") or normalized_root == "":
            raise ValueError("root_path must be an absolute HDFS path")

        self._root_path = normalized_root
        self._client = _client or _WebHDFSClient(
            base_url=webhdfs_url,
            timeout_seconds=timeout_seconds,
        )

    @staticmethod
    def _canonical_document(event_id: str, event_document: Mapping[str, Any]) -> bytes:
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id must contain non-whitespace text")
        if not isinstance(event_document, Mapping):
            raise ValueError("event_document must be a mapping")
        if event_document.get("eventId") != event_id:
            raise ValueError("event_document.eventId must match event_id")
        try:
            encoded = json.dumps(
                dict(event_document),
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
        except (TypeError, ValueError) as error:
            raise ValueError("event_document must be JSON serializable") from error
        return encoded + b"\n"

    def _final_path(self, event_id: str) -> str:
        event_key = hashlib.sha256(event_id.encode("utf-8")).hexdigest()
        return f"{self._root_path}/{event_key}.ndjson"

    @staticmethod
    def _compare_existing(existing: bytes, expected: bytes) -> HDFSStorageResult:
        if existing != expected:
            raise HDFSStorageError("An existing HDFS event ID is associated with different content")
        return HDFSStorageResult.ALREADY_STORED

    def store_event(
        self,
        event_id: str,
        event_document: Mapping[str, Any],
    ) -> HDFSStorageResult:
        """Durably store an event once, or confirm an identical stored event."""

        content = self._canonical_document(event_id, event_document)
        final_path = self._final_path(event_id)

        self._client.mkdirs(self._root_path)
        existing = self._client.read_optional(final_path)
        if existing is not None:
            return self._compare_existing(existing, content)

        temporary_path = f"{self._root_path}/.{uuid4().hex}.tmp"
        try:
            self._client.create(temporary_path, content)
            if self._client.rename(temporary_path, final_path):
                stored = self._client.read_optional(final_path)
                if stored is None or stored != content:
                    raise HDFSStorageError("Stored HDFS event could not be verified")
                return HDFSStorageResult.STORED

            existing = self._client.read_optional(final_path)
            if existing is None:
                raise HDFSStorageError("HDFS event rename did not produce a final record")
            return self._compare_existing(existing, content)
        finally:
            self._client.delete(temporary_path)
