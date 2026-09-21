"""Thread-safe deterministic state for the supplied Access Provider."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Condition

from app.models import CredentialRequest, CredentialResponse, RequestObservation


class IdempotencyConflictError(Exception):
    """Raised when one idempotency key is reused for a different request."""


@dataclass(frozen=True)
class StoredCredential:
    request: CredentialRequest
    response: CredentialResponse


class ProviderState:
    """Coordinate provider idempotency and deterministic test controls."""

    def __init__(
        self,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._clock = clock
        self._condition = Condition()
        self._credentials: dict[str, StoredCredential] = {}
        self._received_requests: dict[str, CredentialRequest] = {}
        self._received_counts: dict[str, int] = {}
        self._paused_keys: set[str] = set()
        self._all_requests_paused = False

    def generate(
        self,
        idempotency_key: str,
        request: CredentialRequest,
    ) -> CredentialResponse:
        """Return one stable credential result for one key and request."""

        with self._condition:
            self._received_requests[idempotency_key] = request
            self._received_counts[idempotency_key] = (
                self._received_counts.get(idempotency_key, 0) + 1
            )
            self._condition.notify_all()

            while self._all_requests_paused or idempotency_key in self._paused_keys:
                self._condition.wait()

            stored = self._credentials.get(idempotency_key)
            if stored is not None:
                if stored.request != request:
                    raise IdempotencyConflictError(idempotency_key)
                return stored.response

            response = CredentialResponse(
                credentialId=self._credential_id(idempotency_key, request),
                generatedAt=self._clock(),
            )
            self._credentials[idempotency_key] = StoredCredential(
                request=request,
                response=response,
            )
            return response

    def reset(self) -> None:
        """Clear provider and test-control state."""

        with self._condition:
            self._credentials.clear()
            self._received_requests.clear()
            self._received_counts.clear()
            self._paused_keys.clear()
            self._all_requests_paused = False
            self._condition.notify_all()

    def pause_all(self) -> None:
        """Pause every credential request until the global control is released."""

        with self._condition:
            self._all_requests_paused = True

    def release_all(self) -> None:
        """Release every request held by the global pause control."""

        with self._condition:
            self._all_requests_paused = False
            self._condition.notify_all()

    def pause(self, idempotency_key: str) -> None:
        with self._condition:
            self._paused_keys.add(idempotency_key)

    def release(self, idempotency_key: str) -> None:
        with self._condition:
            self._paused_keys.discard(idempotency_key)
            self._condition.notify_all()

    def observe(self, idempotency_key: str) -> RequestObservation:
        with self._condition:
            request = self._received_requests.get(idempotency_key)
            return RequestObservation(
                received=request is not None,
                count=self._received_counts.get(idempotency_key, 0),
                request=request,
            )

    def observe_reservation(self, reservation_id: str) -> RequestObservation:
        """Observe provider attempts associated with one reservation."""

        with self._condition:
            matching_keys = [
                key
                for key, request in self._received_requests.items()
                if request.reservation_id == reservation_id
            ]
            if not matching_keys:
                return RequestObservation(received=False, count=0, request=None)

            latest_key = matching_keys[-1]
            return RequestObservation(
                received=True,
                count=sum(self._received_counts[key] for key in matching_keys),
                request=self._received_requests[latest_key],
            )

    def wait_until_received(
        self,
        idempotency_key: str,
        *,
        timeout_seconds: float,
    ) -> bool:
        """Wait a bounded time for a course test to observe a request."""

        with self._condition:
            return self._condition.wait_for(
                lambda: idempotency_key in self._received_requests,
                timeout=timeout_seconds,
            )

    @staticmethod
    def _credential_id(
        idempotency_key: str,
        request: CredentialRequest,
    ) -> str:
        canonical_request = json.dumps(
            request.model_dump(by_alias=True, mode="json"),
            sort_keys=True,
            separators=(",", ":"),
        )
        digest = hashlib.sha256(f"{idempotency_key}\n{canonical_request}".encode()).hexdigest()
        return f"cred-{digest[:20]}"
