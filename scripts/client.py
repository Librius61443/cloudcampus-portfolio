import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Directly from Copilot: use the declared httpx client so the sample CLI has the same dependency as the services.
import httpx


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send an HTTP request to a CloudCampus service.",
    )

    parser.add_argument(
        "method",
        choices=["GET", "POST", "PUT", "PATCH", "DELETE"],
        help="HTTP method",
    )
    parser.add_argument(
        "url",
        help="Complete request URL",
    )
    parser.add_argument(
        "--data",
        type=Path,
        help="Path to a JSON request-body file",
    )
    parser.add_argument(
        "--user-id",
        help="Value for the X-User-Id request header",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Request timeout in seconds",
    )

    return parser.parse_args()


def read_json_file(path: Path | None) -> Any:
    if path is None:
        return None

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"Unable to read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} does not contain valid JSON: {exc}") from exc


def main() -> int:
    arguments = parse_arguments()

    try:
        request_data = read_json_file(arguments.data)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2

    headers = {
        "Accept": "application/json",
    }

    if arguments.user_id is not None:
        headers["X-User-Id"] = arguments.user_id

    try:
        response = httpx.request(
            method=arguments.method,
            url=arguments.url,
            json=request_data,
            headers=headers,
            timeout=arguments.timeout,
        )
    except httpx.RequestError as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        return 2

    print(f"HTTP {response.status_code}")

    if response.content:
        try:
            print(json.dumps(response.json(), indent=2))
        except ValueError:
            print(response.text)

    return 0 if response.status_code < 400 else 1


if __name__ == "__main__":
    raise SystemExit(main())
