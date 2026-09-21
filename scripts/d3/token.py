#!/usr/bin/env python3
"""Acquire one deterministic CloudCampus access token from the supplied provider."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_TOKEN_URL = "http://127.0.0.1:8080/realms/cloudcampus/protocol/openid-connect/token"
CLIENT_ID = "cloudcampus-cli"
REQUEST_TIMEOUT_SECONDS = 5.0
IDENTITIES = {
    "alice": "KEYCLOAK_ALICE_PASSWORD",
    "bob": "KEYCLOAK_BOB_PASSWORD",
    "carol": "KEYCLOAK_CAROL_PASSWORD",
}


class _Response(Protocol):
    def __enter__(self) -> _Response: ...

    def __exit__(self, *arguments: object) -> None: ...

    def read(self) -> bytes: ...


OpenFunction = Callable[..., _Response]


class TokenRequestError(RuntimeError):
    """Raised when a usable access token cannot be acquired."""


def load_root_environment(
    process_environment: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Load simple KEY=VALUE entries from root .env, then apply process overrides."""

    values: dict[str, str] = {}
    env_path = ROOT_DIR / ".env"
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            values[name.strip()] = value.strip().strip('"').strip("'")

    values.update(os.environ if process_environment is None else process_environment)
    return values


def acquire_token(
    identity: str,
    *,
    environment: Mapping[str, str],
    open_url: OpenFunction = urlopen,
) -> str:
    """Request and return only the access token for one fixed course identity."""

    password_variable = IDENTITIES.get(identity)
    if password_variable is None:
        raise TokenRequestError(f"Unknown identity: {identity}")

    password = environment.get(password_variable, "")
    if not password:
        raise TokenRequestError(f"{password_variable} is required")

    token_url = environment.get("KEYCLOAK_TOKEN_URL", DEFAULT_TOKEN_URL).strip()
    if not token_url.startswith(("http://", "https://")):
        raise TokenRequestError("KEYCLOAK_TOKEN_URL must be an absolute HTTP URL")

    body = urlencode(
        {
            "grant_type": "password",
            "client_id": CLIENT_ID,
            "username": identity,
            "password": password,
        }
    ).encode("utf-8")
    request = Request(
        token_url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )

    try:
        with open_url(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload: Any = json.loads(response.read())
    except HTTPError as error:
        raise TokenRequestError(
            f"Identity provider rejected the token request with HTTP {error.code}"
        ) from error
    except (TimeoutError, URLError, OSError) as error:
        raise TokenRequestError("Identity provider is unavailable") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise TokenRequestError("Identity provider returned unusable JSON") from error

    if not isinstance(payload, dict):
        raise TokenRequestError("Identity provider returned unusable JSON")

    access_token = payload.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise TokenRequestError("Identity provider response did not contain an access token")
    return access_token


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("identity", choices=tuple(IDENTITIES))
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    try:
        token = acquire_token(
            arguments.identity,
            environment=load_root_environment(),
        )
    except TokenRequestError as error:
        print(f"Token request failed: {error}", file=sys.stderr)
        return 1

    print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
