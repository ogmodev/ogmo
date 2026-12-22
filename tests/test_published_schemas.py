"""Tests for scripts/published_schemas.py."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest

from opencode_go_model_optimizer.constants import bare_model_id
from opencode_go_model_optimizer.ingest.models import ModelHealth, Privacy
from opencode_go_model_optimizer.ingest.snapshot import load_snapshot, save_snapshot
from tests.conftest import load_script, run_cli_json
from tests.factories import write_snapshot
from tests.test_baseline_golden import PUBLISH_FLAGS

_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT_PATH = _ROOT / "scripts" / "published_schemas.py"
_MOD = load_script("published_schemas", _SCRIPT_PATH)
_FREE_MOD = load_script("build_free_matrix", _ROOT / "scripts" / "build_free_matrix.py")
_FIXTURE = _ROOT / "tests" / "fixtures" / "live_snapshot.json"
_WORKFLOW = _ROOT / ".github" / "workflows" / "run-optimizer.yml"
_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
_SCHEMA_STEP = "Validate published artifacts against v1 schemas"
_ALWAYS_EXPLANATION_KEYS = {
    "model_id",
    "name",
    "max_output",
    "vision",
    "tool_calling",
    "reasoning",
    "structured_output",
    "health",
}
_CAPABILITY_FIELDS = ("vision", "tool_calling", "reasoning", "structured_output")
# Rotated across the mutation targets so every capability field sees all three values.
_TRI_STATE = (True, False, None)


def test_committed_schemas_match_models() -> None:
    """The committed schema files are byte-identical to the generated ones."""
    assert _MOD.check_schemas() == []


# v1 is frozen at its published $id (docs/reference/outputs.md): a breaking change
# publishes v2 at a new $id, never an in-place edit. These digests are the lock that
# makes an in-place edit fail loudly instead of being normalized by ``--write``.
# Update one only as a visible, reviewed part of publishing v2.
SCHEMA_SHA256 = {
    "free-matrix": "7fc419e30b1d12c179e7f39f37a686c50d476fe6faf43a327faf92c4b2217bac",
    "models": "75f56b8f0af79c00c9d3150fae1fbd27609060a36dd8f1ecd6e9fc49899c9f1b",
    "select": "f7136acdfcd225213c2cb184b0b0ced8fa8e7b0784de99fc578ca758840cc86e",
}


def test_schema_lock_covers_every_artifact() -> None:
    """A new artifact cannot escape the v1 byte lock."""
    assert set(SCHEMA_SHA256) == set(_MOD.ARTIFACTS)


@pytest.mark.parametrize("name", sorted(SCHEMA_SHA256))
def test_v1_schema_bytes_are_frozen(name: str) -> None:
    """The committed v1 bytes are pinned: changing v1 must be a deliberate lock update."""
    digest = hashlib.sha256(_MOD.schema_path(name).read_bytes()).hexdigest()
    assert digest == SCHEMA_SHA256[name], (
        f"{name}.v1.schema.json changed in place; v1 is frozen at its $id - "
        "publish v2 at a new $id instead (update this lock only for that change)"
    )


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
    explanations = [*payload["explanations"].values(), *zdr["explanations"].values()]
    assert any(set(entry) == _ALWAYS_EXPLANATION_KEYS for entry in explanations)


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


def _all_explanations(payload: dict) -> list[dict]:
    """Every explanation in a select payload: root, each plan and each profile."""
    entries = list((payload.get("explanations") or {}).values())
    for plan in (payload.get("plans") or {}).values():
        entries.extend((plan.get("explanations") or {}).values())
        for profile in (plan.get("profiles") or {}).values():
            entries.extend((profile.get("explanations") or {}).values())
    return entries


def _models_rows(
    select_payload: dict, rank_models: list[dict], snapshot_payload: dict
) -> list[dict]:
    """Build models.json rows through the real renderer emitter."""
    load_script("render_optimizer_issue", _RENDER_SCRIPT)  # puts scripts/ on sys.path
    from optimizer_issue.common import build_models_rows

    return build_models_rows(select_payload, rank_models, snapshot_payload)


def _mutated_rich_snapshot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[Path, set[str], str]:
    """Save the frozen fixture with every additive v0.2 field populated on the picked models."""
    baseline_select = _publish_select(capsys, _FIXTURE)
    baseline_rows = _FREE_MOD.build_rows(_FIXTURE, "go", at=_AT)
    free_pick = next(row.model_id for row in baseline_rows if row.model_id is not None)
    targets = {entry["model_id"] for entry in _all_explanations(baseline_select)}

    snap = load_snapshot(_FIXTURE)
    by_full_id = {model.full_id: model for model in snap.models}
    missing = targets - by_full_id.keys()
    assert not missing, (
        f"fixture refresh: explanation ids absent from the snapshot: {sorted(missing)}"
    )
    assert free_pick in by_full_id, f"fixture refresh: free pick {free_pick!r} is not a model"
    for index, model_id in enumerate(sorted(targets)):
        for offset, field in enumerate(_CAPABILITY_FIELDS):
            setattr(by_full_id[model_id], field, _TRI_STATE[(index + offset) % len(_TRI_STATE)])
    by_full_id[free_pick].privacy = Privacy(
        zdr=True,
        trains_on_data=False,
        retention_days=0,
        limited_regions=True,
        requires_global_region=False,
    )
    # Never the free pick: clearing its privacy here would make the ZDR assertion
    # below fail with a message that does not name the real cause.
    unpicked = [model for model in snap.models if model.full_id not in targets | {free_pick}]
    assert unpicked, "fixture refresh: every snapshot model is picked; no unpicked model"
    unpicked[0].privacy = None
    for model_id in targets:
        snap.metadata.health[bare_model_id(model_id)] = ModelHealth(
            state="operational",
            degraded_windows_7d=0,
            outage_windows_7d=0,
            observed_ttft_s=0.4,
            observed_tps=85.0,
            fetched_at="2026-12-21T00:00:00Z",
            scope="go",
        )
    rich = tmp_path / "rich_snapshot.json"
    save_snapshot(snap, rich)
    return rich, targets, free_pick


def test_rich_payloads_validate(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """v0.2-rich select, models and free-matrix payloads validate against the v1 schemas."""
    rich, targets, free_pick = _mutated_rich_snapshot(tmp_path, capsys)

    rich_payload = json.loads(rich.read_text(encoding="utf-8"))
    targeted = [model for model in rich_payload["models"] if model["full_id"] in targets]
    for field in _CAPABILITY_FIELDS:
        assert {model.get(field) for model in targeted} == {True, False, None}
    assert rich_payload["metadata"]["health"]
    free_model = next(model for model in rich_payload["models"] if model["full_id"] == free_pick)
    assert free_model["privacy"]["zdr"] is True

    select_payload = run_cli_json(
        capsys,
        "select",
        "--snapshot",
        str(rich),
        "--all-profiles",
        "--explain",
        "--top-n",
        "3",
        "--allow-global-region",
        "--allow-free-training",
    )
    _MOD.ARTIFACTS["select"][1].model_validate(select_payload)
    for entry in _all_explanations(select_payload):
        if entry["model_id"] in targets:
            assert entry["health"]["state"] == "operational", entry["model_id"]

    rank_payload = run_cli_json(
        capsys,
        "rank",
        "--plan",
        "go",
        "--snapshot",
        str(rich),
        "--format",
        "json",
        "--allow-global-region",
        "--allow-free-training",
    )
    rows = _models_rows(select_payload, rank_payload["models"], rich_payload)
    _MOD.ARTIFACTS["models"][1].model_validate(rows)
    assert all(set(row["health"]) == _HEALTH_KEYS for row in rows)

    matrix = [asdict(row) for row in _FREE_MOD.build_rows(rich, "go", at=_AT)]
    _MOD.ARTIFACTS["free-matrix"][1].model_validate(matrix)
    assert any(row["zdr_eligible"] is True for row in matrix)


def test_price_multiplier_explanation_validates(capsys: pytest.CaptureFixture[str]) -> None:
    """A forced peak-hour pick exercises the price_multiplier/next_price_change branch.

    The frozen fixture's publish payload has no active multiplier (its two
    multipliers only apply on weekday peak windows), so without this forced
    invocation ``Explanation.price_multiplier`` and ``PriceChange`` would be
    validated by code reading alone.
    """
    payload = _publish_select(
        capsys,
        _FIXTURE,
        "--at",
        "2026-12-22T02:00:00Z",
        "--price-basis",
        "now",
        "--prefer",
        "heavy=opencode-go/alpha-flash",
    )
    _MOD.ARTIFACTS["select"][1].model_validate(payload)
    priced = [
        entry
        for entry in _all_explanations(payload)
        if entry["model_id"] == "opencode-go/alpha-flash" and "price_multiplier" in entry
    ]
    assert priced, "no explanation carried a price multiplier"
    assert priced[0]["price_multiplier"] == 2.0
    assert priced[0]["next_price_change"] == {"at": "2026-12-22T04:00:00Z", "multiplier": 1.0}


def test_empty_shapes_validate(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Zero-model and empty-tier payloads keep every key and still validate."""
    empty = write_snapshot(tmp_path / "empty.json", [])
    matrix = [asdict(row) for row in _FREE_MOD.build_rows(empty, "go", at=_AT)]
    assert len(matrix) == 4
    for row in matrix:
        assert row["model_id"] is None
        assert all(
            row[key] is None
            for key in ("zdr_eligible", "trains_on_data", "retention_days", "limited_regions")
        )
    _MOD.ARTIFACTS["free-matrix"][1].model_validate(matrix)

    payload = _publish_select(capsys, _FIXTURE, "--require-zdr")
    _MOD.ARTIFACTS["select"][1].model_validate(payload)
    assert any(set(entry) == _ALWAYS_EXPLANATION_KEYS for entry in payload["explanations"].values())


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def _validate_site(site: Path) -> subprocess.CompletedProcess[str]:
    """Run the validator CLI against one site directory as a subprocess."""
    return subprocess.run(
        [sys.executable, str(_SCRIPT_PATH), "--validate-dir", str(site)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("artifact", ["select", "models", "free-matrix"])
def test_broken_payload_exits_1(
    artifact: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A broken published payload exits 1 (never the AA-transient 4) and names its file."""
    site = tmp_path / "site"
    site.mkdir()
    select_payload = _publish_select(capsys, _FIXTURE)
    rank_payload = run_cli_json(
        capsys,
        "rank",
        "--plan",
        "go",
        "--snapshot",
        str(_FIXTURE),
        "--format",
        "json",
        "--allow-global-region",
        "--allow-free-training",
    )
    _write_json(site / "select.json", select_payload)
    _write_json(
        site / "models.json",
        _models_rows(
            select_payload,
            rank_payload["models"],
            json.loads(_FIXTURE.read_text(encoding="utf-8")),
        ),
    )
    _write_json(
        site / "free-matrix.json",
        [asdict(row) for row in _FREE_MOD.build_rows(_FIXTURE, "go", at=_AT)],
    )

    control = _validate_site(site)
    assert control.returncode == 0, control.stderr

    broken = tmp_path / f"broken-{artifact}"
    shutil.copytree(site, broken)
    filename, _ = _MOD.ARTIFACTS[artifact]
    payload = json.loads((broken / filename).read_text(encoding="utf-8"))
    if artifact == "select":
        assert payload["explanations"], "fixture refresh: no explanations to break"
        model_id = next(iter(payload["explanations"].values()))["model_id"]
        payload.pop("plans")
    elif artifact == "models":
        assert payload, "fixture refresh: models payload is empty"
        model_id = payload[0]["model_id"]
        payload[0].pop("health")
    else:
        assert payload, "fixture refresh: free-matrix payload is empty"
        model_id = payload[0]["model_id"]
        payload[0].pop("zdr_eligible")
    _write_json(broken / filename, payload)

    proc = _validate_site(broken)
    assert proc.returncode == 1
    assert proc.returncode != 4
    assert filename in proc.stderr
    if model_id is not None:
        assert model_id not in proc.stderr


def test_undecodable_payload_is_reported(tmp_path: Path) -> None:
    """A non-UTF-8 payload names its file and exits 1, never a traceback or 4."""
    site = tmp_path / "site"
    site.mkdir()
    (site / "select.json").write_bytes(b"\xff\xfe not utf-8")
    errors = _MOD.validate_dir(site)
    assert any(error.startswith("select.json:") for error in errors), errors
    proc = _validate_site(site)
    assert proc.returncode == 1
    assert proc.returncode != 4
    assert "select.json:" in proc.stderr
    assert "Traceback" not in proc.stderr


@pytest.mark.parametrize(
    ("artifact", "field", "bad_value"),
    [
        ("free-matrix", "zdr_eligible", "yes"),
        ("free-matrix", "retention_days", "30"),
        ("free-matrix", "trains_on_data", 0),
        ("select", "schema_version", True),
    ],
)
def test_type_coercible_payload_rejected_strict(
    artifact: str,
    field: str,
    bad_value: object,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Type-coercible JSON values accepted by lax pydantic must fail --validate-dir."""
    site = tmp_path / "site"
    site.mkdir()
    select_payload = _publish_select(capsys, _FIXTURE)
    rank_payload = run_cli_json(
        capsys,
        "rank",
        "--plan",
        "go",
        "--snapshot",
        str(_FIXTURE),
        "--format",
        "json",
        "--allow-global-region",
        "--allow-free-training",
    )
    _write_json(site / "select.json", select_payload)
    _write_json(
        site / "models.json",
        _models_rows(
            select_payload,
            rank_payload["models"],
            json.loads(_FIXTURE.read_text(encoding="utf-8")),
        ),
    )
    _write_json(
        site / "free-matrix.json",
        [asdict(row) for row in _FREE_MOD.build_rows(_FIXTURE, "go", at=_AT)],
    )
    assert _validate_site(site).returncode == 0

    filename, _ = _MOD.ARTIFACTS[artifact]
    payload = json.loads((site / filename).read_text(encoding="utf-8"))
    if artifact == "free-matrix":
        payload[0][field] = bad_value
    else:
        payload[field] = bad_value
    _write_json(site / filename, payload)

    errors = _MOD.validate_dir(site)
    assert any(error.startswith(f"{filename}:") and field in error for error in errors), errors
    proc = _validate_site(site)
    assert proc.returncode == 1
    assert filename in proc.stderr


# Pre-v0.2 published key sets, captured from commit a01a720 (the last v0.1
# commit) by running its CLI against tests/fixtures/live_snapshot.json.
# 06-RESEARCH.md § Pitfall 8 records the recursive diff: 0 removed or renamed keys.
PRE_V0_2_ROOT = {
    "excluded",
    "explanations",
    "fallbacks",
    "generated_at",
    "intelligence_fetched_at",
    "names",
    "opencode_fetched_at",
    "plan",
    "plans",
    "profiles",
    "schema_version",
    "settings",
    "snapshot",
    "tiers",
}
PRE_V0_2_PLAN = {
    "excluded",
    "explanations",
    "fallbacks",
    "generated_at",
    "intelligence_fetched_at",
    "names",
    "opencode_fetched_at",
    "plan",
    "profiles",
    "settings",
    "snapshot",
    "tiers",
}
PRE_V0_2_PROFILE = {
    "excluded",
    "explanations",
    "fallbacks",
    "generated_at",
    "intelligence_fetched_at",
    "names",
    "opencode_fetched_at",
    "plan",
    "settings",
    "snapshot",
    "tiers",
}
PRE_V0_2_EXPLANATION = {
    "aa_engineering",
    "aa_iq",
    "bpe",
    "context",
    "is_pareto",
    "model_id",
    "monthly_allowance",
    "name",
    "output_cost_per_1m",
    "privacy",
    "quota_burn_pct",
    "requests_per_5h",
    "requests_per_month",
    "speed_tps",
    "turn_cost_usd",
}
PRE_V0_2_PRIVACY = {
    "agreement_valid_until",
    "limited_regions",
    "note",
    "requires_global_region",
    "retention_days",
    "trains_on_data",
    "zdr",
}
PRE_V0_2_SNAPSHOT = {"benchmark_source", "benchmark_stats", "source"}
PRE_V0_2_SETTINGS = {
    "allow_free_training",
    "allow_global_region",
    "allow_paid_training",
    "at",
    "max_burn",
    "max_output_cost",
    "max_retention_days",
    "min_context",
    "min_output",
    "prefer",
    "price_basis",
    "profile",
    "require_zdr",
    "skip",
    "top_n",
    "weights",
}
PRE_V0_2_MODELS_ROW = {"aa_ranking", "model_id", "name", "rank", "reason", "status", "tiers"}
PRE_V0_2_FREE_MATRIX_ROW = {"label", "flags", "model_id"}


def test_pre_v0_2_keys_are_subsets(capsys: pytest.CaptureFixture[str]) -> None:
    """Every v0.1 published key survives in today's output and schema_version stays 1."""
    select_payload = _publish_select(capsys, _FIXTURE)
    rank_payload = run_cli_json(
        capsys,
        "rank",
        "--plan",
        "go",
        "--snapshot",
        str(_FIXTURE),
        "--format",
        "json",
        "--allow-global-region",
        "--allow-free-training",
    )
    models_rows = _models_rows(
        select_payload,
        rank_payload["models"],
        json.loads(_FIXTURE.read_text(encoding="utf-8")),
    )
    matrix_rows = [asdict(row) for row in _FREE_MOD.build_rows(_FIXTURE, "go", at=_AT)]

    assert select_payload["schema_version"] == 1
    assert set(select_payload) >= PRE_V0_2_ROOT
    assert set(select_payload["snapshot"]) >= PRE_V0_2_SNAPSHOT
    assert set(select_payload["settings"]) >= PRE_V0_2_SETTINGS
    for plan in select_payload["plans"].values():
        assert set(plan) >= PRE_V0_2_PLAN
        assert set(plan["snapshot"]) >= PRE_V0_2_SNAPSHOT
        assert set(plan["settings"]) >= PRE_V0_2_SETTINGS
        for profile in plan["profiles"].values():
            assert set(profile) >= PRE_V0_2_PROFILE
            assert set(profile["snapshot"]) >= PRE_V0_2_SNAPSHOT
            assert set(profile["settings"]) >= PRE_V0_2_SETTINGS

    explanations = _all_explanations(select_payload)
    assert set().union(*(set(entry) for entry in explanations)) >= PRE_V0_2_EXPLANATION
    privacy = [entry["privacy"] for entry in explanations if "privacy" in entry]
    assert set().union(*(set(record) for record in privacy)) >= PRE_V0_2_PRIVACY

    for row in models_rows:
        assert set(row) >= PRE_V0_2_MODELS_ROW
    for row in matrix_rows:
        assert set(row) >= PRE_V0_2_FREE_MATRIX_ROW
