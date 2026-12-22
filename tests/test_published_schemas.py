"""Tests for scripts/published_schemas.py."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.conftest import load_script, run_cli_json
from tests.test_baseline_golden import PUBLISH_FLAGS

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


def _publish_select(capsys: pytest.CaptureFixture[str], snap_path: Path, *extra: str) -> dict:
    """Run the workflow's publish select command against the frozen fixture."""
    return run_cli_json(capsys, "select", *PUBLISH_FLAGS, *extra, "--snapshot", str(snap_path))


def test_select_payload_validates(snap_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The real published select payload validates and keeps "unlimited" serialized."""
    payload = _publish_select(capsys, snap_path)
    _MOD.ARTIFACTS["select"][1].model_validate(payload)
    assert '"unlimited"' in json.dumps(payload)
    schema = json.loads(_MOD.schema_path("select").read_text(encoding="utf-8"))
    assert '"const": "unlimited"' in json.dumps(schema["$defs"]["Explanation"])


def test_select_empty_tier_explanation(snap_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """An empty tier emits exactly the eight always-present explanation keys."""
    payload = _publish_select(capsys, snap_path)
    zdr = _publish_select(capsys, snap_path, "--require-zdr")
    eight = {
        "model_id",
        "name",
        "max_output",
        "vision",
        "tool_calling",
        "reasoning",
        "structured_output",
        "health",
    }
    explanations = [*payload["explanations"].values(), *zdr["explanations"].values()]
    assert any(set(entry) == eight for entry in explanations)


def test_select_schema_requires_only_always_emitted_keys() -> None:
    """Conditional explanation keys are declared but never required."""
    schema = json.loads(_MOD.schema_path("select").read_text(encoding="utf-8"))
    required = schema["$defs"]["Explanation"]["required"]
    assert len(required) == 8
    assert not {"monthly_allowance", "requests_per_5h", "privacy"} & set(required)


_RENDER_SCRIPT = _ROOT / "scripts" / "render_optimizer_issue.py"
_HEALTH_KEYS = {
    "state",
    "degraded_windows_7d",
    "outage_windows_7d",
    "observed_ttft_s",
    "observed_tps",
    "fetched_at",
    "scope",
}


def test_models_rows_validate(snap_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Real build_models_rows output validates; unknown health keeps its seven keys."""
    load_script("render_optimizer_issue", _RENDER_SCRIPT)  # puts scripts/ on sys.path
    from optimizer_issue.common import build_models_rows

    select_payload = _publish_select(capsys, snap_path)
    rank = run_cli_json(
        capsys,
        "rank",
        "--plan",
        "go",
        "--snapshot",
        str(snap_path),
        "--format",
        "json",
        "--allow-global-region",
        "--allow-free-training",
    )
    snapshot_payload = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    rows = build_models_rows(select_payload, rank["models"], snapshot_payload)
    _MOD.ARTIFACTS["models"][1].model_validate(rows)
    assert all(len(row) == 13 for row in rows)

    bare = {
        **snapshot_payload,
        "metadata": {**snapshot_payload["metadata"], "health": {}},
    }
    for row in build_models_rows(select_payload, rank["models"], bare):
        assert set(row["health"]) == _HEALTH_KEYS
        assert row["health"]["state"] == "unknown"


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
