"""Small Infrai client used by the streaming workflow."""
from __future__ import annotations

import json
import os
import time
from types import SimpleNamespace
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


def _call(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    key = os.environ["INFRAI_API_KEY"]
    body = json.dumps(payload).encode() if payload is not None else None
    for attempt in range(3):
        request = Request(
            f"{BASE_URL}{path}", data=body, method=method,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=20) as response:
                status = response.status
                raw = response.read()
                retry_after = None
        except HTTPError as response:
            status = response.code
            raw = response.read()
            retry_after = response.headers.get("Retry-After")
        except URLError as exc:
            if attempt == 2:
                raise RuntimeError(f"Infrai transport error: {exc.reason}") from exc
            time.sleep(2**attempt)
            continue
        envelope = json.loads(raw)
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
        if status == 429 and attempt < 2:
            time.sleep(float(retry_after) if retry_after else 2**attempt)
            continue
        return envelope.get("data") or {}
    raise RuntimeError("Infrai request retry limit reached")


# The copyable module idiom is infrai.metrics.report; the service injects the same shape in tests.
infrai = SimpleNamespace(
    errors=SimpleNamespace(
        capture=lambda payload: _call("POST", "/v1/errors/capture", payload),
    ),
    metrics=SimpleNamespace(
        report=lambda payload: _call("POST", "/v1/metrics/report", payload),
    ),
    logs=SimpleNamespace(
        ingest=lambda payload: _call("POST", "/v1/logs/ingest", payload),
    ),
    cron=SimpleNamespace(
        create=lambda payload: _call("POST", "/v1/cron/create", payload),
    ),
)
