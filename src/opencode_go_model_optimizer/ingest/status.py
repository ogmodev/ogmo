"""Best-effort ingestion of the public OpenCode status feed.

The feed is an unauthenticated, untrusted HTTP source: parse it with plain
dict/list/type guards at the wire boundary and hand only normalized values to
pydantic. A status failure must never block a snapshot, and no credential is
ever sent to (or echoed from) the status host.
"""

import math
from datetime import UTC, datetime
from typing import Any

import httpx
from pydantic import BaseModel, Field

from opencode_go_model_optimizer.ingest.http import client_scope
from opencode_go_model_optimizer.ingest.models import ModelHealth
from opencode_go_model_optimizer.numbers import is_number
from opencode_go_model_optimizer.timestamps import format_timestamp, now_iso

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
    components = payload.get("components")
    if not isinstance(components, list):
        return []
    for component in components:
        if isinstance(component, dict) and component.get("service") == "go":
            breakdown = component.get("breakdown")
            return (
                [e for e in breakdown if isinstance(e, dict)] if isinstance(breakdown, list) else []
            )
    return []


def _state(value: Any) -> str:
    """Upstream status verbatim; anything that is not a non-empty string is unknown."""
    return value.strip() if isinstance(value, str) and value.strip() else "unknown"


def _positive(value: Any) -> float | None:
    """Coerce a positive number to a finite float (bools, non-numbers, non-finite rejected)."""
    if not is_number(value) or value <= 0:
        return None
    try:
        result = float(value)
    except OverflowError, ValueError:
        return None
    return result if math.isfinite(result) else None


def _epoch_ms_iso(value: Any) -> str | None:
    """Convert a plausible epoch-millisecond int to an ISO UTC stamp (provenance only)."""
    if type(value) is not int or not (946684800000 <= value <= 4102444800000):
        return None
    return format_timestamp(datetime.fromtimestamp(value / 1000, tz=UTC))


def window_counts(payload: dict[str, Any], model_id: str) -> dict[str, int | None]:
    """7-day degraded/outage window counts for one model, or None when never observed.

    Only history buckets that actually list the model are counted; absent buckets
    are never treated as operational.
    """
    history = payload.get("history")
    if not isinstance(history, list):
        return {"degraded_windows_7d": None, "outage_windows_7d": None}
    seen = degraded = outage = 0
    for bucket in history:
        models = bucket.get("models") if isinstance(bucket, dict) else None
        go_models = models.get("go") if isinstance(models, dict) else None
        if not isinstance(go_models, dict) or model_id not in go_models:
            continue
        seen += 1
        state = go_models[model_id]
        degraded += state == "degraded"
        outage += state == "outage"
    if not seen:
        return {"degraded_windows_7d": None, "outage_windows_7d": None}
    return {"degraded_windows_7d": degraded, "outage_windows_7d": outage}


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
        speed = entry.get("speed") if isinstance(entry.get("speed"), dict) else {}
        ttft = _positive(speed.get("ttft"))
        health[model_id] = ModelHealth(
            state=_state(entry.get("status")),
            observed_ttft_s=round(ttft / 1000, 3) if ttft is not None else None,
            observed_tps=_positive(speed.get("tps")),
            fetched_at=fetched_at,
            scope="model",
            **window_counts(payload, model_id),
        )
    stale = payload.get("stale")
    return StatusSnapshot(
        health=health,
        fetched_at=fetched_at,
        stale=stale if type(stale) is bool else None,
        updated_at=_epoch_ms_iso(payload.get("updatedAt")),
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
    except Exception as exc:  # best-effort boundary: status never blocks a snapshot
        if errors is not None:
            errors.append(
                f"HTTP {exc.response.status_code}"
                if isinstance(exc, httpx.HTTPStatusError)
                else type(exc).__name__
            )
        return None
