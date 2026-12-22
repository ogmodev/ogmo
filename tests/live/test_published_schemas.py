"""Validate the published artifacts against their frozen v1 schemas.

Transient-neutral by design: a transport error, a 404 or a 5xx skips, because
upstream weather (AA outage, status-feed outage, a Pages hiccup) must never turn
into a red schema-validation failure. Only a 200 response that violates its
schema is a real failure. Nothing here fetches Artificial Analysis or the status
feed, so their availability cannot influence the result.
"""

import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from opencode_go_model_optimizer.ingest.http import client_scope
from opencode_go_model_optimizer.ingest.snapshot import save_snapshot
from tests.conftest import load_script

pytestmark = pytest.mark.live

_ROOT = Path(__file__).resolve().parents[2]
_MOD = load_script("published_schemas", _ROOT / "scripts" / "published_schemas.py")
_FREE_MOD = load_script("build_free_matrix", _ROOT / "scripts" / "build_free_matrix.py")
# The canonical site by default; the override keeps fork runs honest.
_SITE_URL = os.environ.get("OCGO_SITE_URL", "https://ogmo.dev/ogmo").rstrip("/")


@pytest.mark.parametrize("name", sorted(_MOD.ARTIFACTS))
def test_published_artifact_validates(name: str) -> None:
    """Each deployed artifact validates against its v1 schema model."""
    filename, cls = _MOD.ARTIFACTS[name]
    url = f"{_SITE_URL}/{filename}"
    with client_scope(None) as http:
        try:
            response = http.get(url, timeout=15)
        except httpx.HTTPError as exc:
            pytest.skip(f"{filename} unreachable: {exc}")
    if response.status_code == 404:
        pytest.skip(f"{filename} not deployed yet")
    if response.status_code >= 500:
        pytest.skip(f"{filename}: site temporarily failing ({response.status_code})")
    assert response.status_code == 200, f"{filename}: host/path moved ({response.status_code})"
    # A schema violation on a 200 response is a real failure: never caught here.
    cls.model_validate_json(response.text)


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
