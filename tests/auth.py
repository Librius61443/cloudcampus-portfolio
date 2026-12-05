"""Token helpers for black-box tests"""

import base64
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SUBJECTS = {
    "alice": "user-alice",
    "bob": "user-bob",
    "carol": "manager-carol",
}

_cache: dict[str, tuple[str, float]] = {}


def _expiry(token: str) -> float:
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return float(json.loads(base64.urlsafe_b64decode(payload))["exp"])


def _bash() -> str:
    if os.name == "nt":
        for candidate in (
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files (x86)\Git\bin\bash.exe",
        ):
            if os.path.exists(candidate):
                return candidate
    return shutil.which("bash") or "bash"


def get_token(username: str) -> str:
    cached = _cache.get(username)
    if cached and cached[1] - time.time() > 30:
        return cached[0]
    result = subprocess.run(
        [_bash(), "scripts/d3/token.sh", username],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        # check=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"token.sh failed for {username} (exit {result.returncode}): {result.stderr.strip()}"
        )
    token = result.stdout.strip()
    _cache[username] = (token, _expiry(token))
    return token


def auth_headers(username: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {get_token(username)}"}
