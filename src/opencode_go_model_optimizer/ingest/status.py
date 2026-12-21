"""Best-effort ingestion of the public OpenCode status feed.

The feed is an unauthenticated, untrusted HTTP source: parse it with plain
dict/list/type guards at the wire boundary and hand only normalized values to
pydantic. A status failure must never block a snapshot, and no credential is
ever sent to (or echoed from) the status host.
"""

from typing import Any

import httpx
from pydantic import BaseModel, Field

from opencode_go_model_optimizer.ingest.http import client_scope
from opencode_go_model_optimizer.ingest.models import ModelHealth
from opencode_go_model_optimizer.timestamps import now_iso

STATUS_URL = "https://status.opencode.ai/api/status"


class StatusSnapshot(BaseModel):
    """Normalized health metadata parsed from one status feed response."""

    health: dict[str, ModelHealth] = Field(default_factory=dict)
    fetched_at: str | None = None
    stale: bool | None = None
    updated_at: str | None = None


def _get_status_json(client: httpx.Client | None, url: str) -> Any:
    """GET the status feed, requiring a JSON content type, and return its decoded body."""
    with client_scope(client) as http:
        response = http.get(url)  # never headers=: the status host gets no credential
        response.raise_for_status()
        ctype = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if ctype != "application/json":
            raise ValueError(f"unexpected content type {ctype or 'none'!r}")
        return response.json()


def _go_breakdown(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Breakdown entries of the go component only (the Go catalogue is what we publish)."""
    for component in payload.get("components") or []:
        if isinstance(component, dict) and component.get("service") == "go":
            breakdown = component.get("breakdown")
            return (
                [e for e in breakdown if isinstance(e, dict)] if isinstance(breakdown, list) else []
            )
    return []


def _state(value: Any) -> str:
    """Upstream status verbatim; anything that is not a non-empty string is unknown."""
    return value.strip() if isinstance(value, str) and value.strip() else "unknown"


def parse_status(payload: Any) -> StatusSnapshot:
    """Normalize a status payload into per-model health keyed by bare model id."""
    if not isinstance(payload, dict):
        return StatusSnapshot()
    fetched_at = now_iso()
    health: dict[str, ModelHealth] = {}
    for entry in _go_breakdown(payload):
        model_id = entry.get("id")
        if not isinstance(model_id, str) or not model_id or model_id in health:
            continue
        health[model_id] = ModelHealth(
            state=_state(entry.get("status")),
            fetched_at=fetched_at,
            scope="model",
        )
    stale = payload.get("stale")
    return StatusSnapshot(
        health=health,
        fetched_at=fetched_at,
        stale=stale if type(stale) is bool else None,
    )


def fetch_status(
    client: httpx.Client | None = None,
    errors: list[str] | None = None,
    url: str = STATUS_URL,
) -> StatusSnapshot | None:
    """Fetch and parse the status feed, returning None (with a short reason) on any error.

    ``errors`` receives only the exception type or HTTP status code: request and
    response headers/bodies never reach it, because fetch logs are published.
    """
    try:
        return parse_status(_get_status_json(client, url))
    except (httpx.HTTPError, ValueError) as exc:
        if errors is not None:
            errors.append(
                f"HTTP {exc.response.status_code}"
                if isinstance(exc, httpx.HTTPStatusError)
                else type(exc).__name__
            )
        return None
