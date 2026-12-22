"""Validate the published artifacts against their frozen v1 schemas.

Transient-neutral by design: a transport error, a 403/404/429 or a 5xx skips,
because upstream weather (AA outage, status-feed outage, a Pages hiccup) must
never turn into a red schema-validation failure. Deployment lag is neutral too:
each artifact is checked against the schema published beside it, and a deployed
schema that differs from this checkout's means the site is simply older (or
newer), so the test skips instead of reporting a false contract violation. Only
a 200 artifact whose deployed contract matches this checkout but violates the
model is a real failure. Nothing here fetches Artificial Analysis or the status
feed, so their availability cannot influence the result.

The probe helpers are unit-tested at the bottom of this module without network;
those regression tests carry no ``live`` marker so the default run exercises them.
"""

import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from opencode_go_model_optimizer.ingest.http import client_scope
from opencode_go_model_optimizer.ingest.snapshot import save_snapshot
from tests.conftest import load_script

_ROOT = Path(__file__).resolve().parents[2]
_MOD = load_script("published_schemas", _ROOT / "scripts" / "published_schemas.py")
_FREE_MOD = load_script("build_free_matrix", _ROOT / "scripts" / "build_free_matrix.py")
# The canonical site by default; the override keeps fork runs honest.
_SITE_URL = os.environ.get("OCGO_SITE_URL", "https://ogmo.dev/ogmo").rstrip("/")
# Statuses that say "not this deployment's contract": absent, gated, throttled.
_TRANSIENT_STATUS = frozenset({403, 404, 429})


def _get(http: httpx.Client, url: str) -> httpx.Response:
    """GET ``url``, skipping the live test on a transport error."""
    try:
        return http.get(url, timeout=15)
    except httpx.HTTPError as exc:
        pytest.skip(f"{url} unreachable: {exc}")


def _require_ok(filename: str, response: httpx.Response) -> None:
    """Skip on a transient status; only a 200 response is ever validated."""
    if response.status_code in _TRANSIENT_STATUS or response.status_code >= 500:
        pytest.skip(f"{filename}: temporarily unavailable ({response.status_code})")
    assert response.status_code == 200, f"{filename}: host/path moved ({response.status_code})"


def _require_current_contract(http: httpx.Client, name: str) -> None:
    """Skip unless the schema deployed beside the artifact equals this checkout's.

    The artifact and its schema ship in the same site artifact, so an equal
    deployed schema makes the local pydantic model an exact stand-in. A
    different one means the deployment predates (or postdates) this checkout:
    deployment lag is never a contract failure.
    """
    url = f"{_SITE_URL}/schemas/v1/{name}.v1.schema.json"
    response = _get(http, url)
    if response.status_code != 200:
        pytest.skip(f"{name} schema not deployed yet ({response.status_code})")
    local = json.loads(_MOD.schema_path(name).read_text(encoding="utf-8"))
    if response.json() != local:
        pytest.skip(f"{name}: deployed contract differs from this checkout (deploy lag)")


@pytest.mark.live
@pytest.mark.parametrize("name", sorted(_MOD.ARTIFACTS))
def test_published_artifact_validates(name: str) -> None:
    """Each deployed artifact validates against its v1 schema model."""
    filename, cls = _MOD.ARTIFACTS[name]
    with client_scope(None) as http:
        response = _get(http, f"{_SITE_URL}/{filename}")
        _require_ok(filename, response)
        _require_current_contract(http, name)
    # A schema violation on a 200 response under the matching contract is real.
    cls.model_validate_json(response.text, strict=True)


@pytest.mark.live
def test_live_free_matrix_payload_validates(request: pytest.FixtureRequest, tmp_path: Path) -> None:
    """A free-matrix payload built in-process from the live snapshot validates."""
    try:
        snap = request.getfixturevalue("live_snapshot")
    except Exception:
        pytest.skip("live snapshot unavailable")
    path = tmp_path / "snapshot.json"
    save_snapshot(snap, path)
    rows = _FREE_MOD.build_rows(path, "go", at=datetime(2026, 12, 21, 12, 0, tzinfo=UTC))
    _filename, cls = _MOD.ARTIFACTS["free-matrix"]
    # Failed combos are null rows by construction, so no AA benchmark data is needed.
    cls.model_validate([asdict(row) for row in rows])


def _stub_http(handler) -> httpx.Client:
    """An httpx client backed by an in-process mock transport."""
    return httpx.Client(transport=httpx.MockTransport(handler))


def _local_schema(name: str) -> dict:
    """The committed schema for one artifact, parsed."""
    return json.loads(_MOD.schema_path(name).read_text(encoding="utf-8"))


def test_contract_skew_is_transient() -> None:
    """A deployed schema older than this checkout skips, never fails."""
    stale = {**_local_schema("select"), "title": "an older deployment"}
    http = _stub_http(lambda request: httpx.Response(200, json=stale))
    with pytest.raises(pytest.skip.Exception, match="deploy lag"):
        _require_current_contract(http, "select")


def test_matching_contract_proceeds() -> None:
    """An identical deployed schema lets validation run."""
    http = _stub_http(lambda request: httpx.Response(200, json=_local_schema("select")))
    assert _require_current_contract(http, "select") is None


def test_missing_schema_skips() -> None:
    """A schema that is not deployed yet skips rather than failing."""
    http = _stub_http(lambda request: httpx.Response(404))
    with pytest.raises(pytest.skip.Exception, match="not deployed"):
        _require_current_contract(http, "select")


def test_transient_responses_skip_and_transport_errors_too() -> None:
    """Gated, throttled, failing and unreachable responses all skip; 400 still fails."""
    for status in (403, 404, 429, 500, 503):
        with pytest.raises(pytest.skip.Exception):
            _require_ok("select.json", httpx.Response(status))
    with pytest.raises(AssertionError, match="host/path moved"):
        _require_ok("select.json", httpx.Response(400))
    assert _require_ok("select.json", httpx.Response(200)) is None

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with pytest.raises(pytest.skip.Exception, match="unreachable"):
        _get(_stub_http(refuse), "https://example.invalid/select.json")
