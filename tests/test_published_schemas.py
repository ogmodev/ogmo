"""Tests for scripts/published_schemas.py."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.conftest import load_script

_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT_PATH = _ROOT / "scripts" / "published_schemas.py"
_MOD = load_script("published_schemas", _SCRIPT_PATH)
_FREE_MOD = load_script("build_free_matrix", _ROOT / "scripts" / "build_free_matrix.py")
_FIXTURE = _ROOT / "tests" / "fixtures" / "live_snapshot.json"
_WORKFLOW = _ROOT / ".github" / "workflows" / "run-optimizer.yml"
_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
_SCHEMA_STEP = "Validate published artifacts against v1 schemas"


def test_committed_schemas_match_models() -> None:
    """The committed schema files are byte-identical to the generated ones."""
    assert _MOD.check_schemas() == []


@pytest.mark.parametrize("name", sorted(_MOD.ARTIFACTS))
def test_schema_identity_and_open_root(name: str) -> None:
    """Each schema is Draft 2020-12, versioned, open at the root and has required teeth."""
    schema = json.loads(_MOD.schema_path(name).read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$id"] == f"https://ogmo.dev/ogmo/schemas/v1/{name}.v1.schema.json"
    assert schema.get("additionalProperties") is not False
    assert schema.get("required") or any(
        entry.get("required") for entry in schema.get("$defs", {}).values()
    )


def test_free_matrix_payload_validates() -> None:
    """Real free-matrix emitter output validates against the registered model."""
    rows = _FREE_MOD.build_rows(_FIXTURE, "go", at=_AT)
    _MOD.ARTIFACTS["free-matrix"][1].model_validate([asdict(row) for row in rows])


def test_workflow_gates_upload_on_schema_validation() -> None:
    """The optimize job validates before upload and the upload requires its success."""
    text = _WORKFLOW.read_text(encoding="utf-8")
    assert (
        text.index("Run optimizer")
        < text.index(_SCHEMA_STEP)
        < text.index("Upload Docsify site artifact")
    )
    upload_block = text.split("Upload Docsify site artifact", 1)[1].split("- name:", 1)[0]
    assert "steps.schema.outcome == 'success'" in upload_block
    schema_block = text.split(_SCHEMA_STEP, 1)[1].split("- name:", 1)[0]
    assert "UV_NO_SYNC" in schema_block
    assert "continue-on-error" not in schema_block
