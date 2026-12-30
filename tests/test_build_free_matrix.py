"""Tests for scripts/build_free_matrix.py."""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest

from opencode_go_model_optimizer import cli_parser
from opencode_go_model_optimizer.ingest.models import Privacy
from opencode_go_model_optimizer.ingest.snapshot import load_snapshot
from tests.conftest import load_script, run_cli_json
from tests.factories import make_model, write_snapshot

_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT_PATH = _ROOT / "scripts" / "build_free_matrix.py"
_MOD = load_script("build_free_matrix", _SCRIPT_PATH)
_FIXTURE = _ROOT / "tests" / "fixtures" / "live_snapshot.json"
_WORKFLOW = _ROOT / ".github" / "workflows" / "run-optimizer.yml"
_CONTRACT = _ROOT / "scripts" / "free_matrix_contract.jq"
_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
_KEYS = (
    "label",
    "flags",
    "model_id",
    "zdr_eligible",
    "trains_on_data",
    "retention_days",
    "limited_regions",
)


def test_rows_shape() -> None:
    rows = _MOD.build_rows(_FIXTURE, "go", at=_AT)
    assert len(rows) == len(_MOD.COMBOS)
    rows_by_label = {row.label: row for row in rows}
    by_full_id = {m.full_id: m for m in load_snapshot(_FIXTURE).models}
    for label, _flags, _overrides in _MOD.COMBOS:
        row = rows_by_label[label]
        assert tuple(asdict(row)) == _KEYS
        assert isinstance(row.model_id, str) and row.model_id
        # retention_days is int | None, so the boolean tri-state invariant does not apply to it.
        boolean_values = (row.zdr_eligible, row.trains_on_data, row.limited_regions)
        assert all(type(value) is bool or value is None for value in boolean_values)
        assert row.retention_days is None or type(row.retention_days) is int
        picked = by_full_id[row.model_id]
        assert row.zdr_eligible is (picked.privacy.zdr if picked.privacy else None)


def test_rows_one_per_combo() -> None:
    rows = _MOD.build_rows(_FIXTURE, "go", at=_AT)
    assert [(row.label, row.flags) for row in rows] == [
        (label, flags) for label, flags, _overrides in _MOD.COMBOS
    ]


def test_flags_match_criteria_overrides() -> None:
    for _label, flags, overrides in _MOD.COMBOS:
        args = cli_parser.parse_args(["select", *shlex.split(flags)])
        assert args.allow_free_training is overrides.get("allow_free_training", False)
        assert args.allow_global_region is overrides.get("allow_global_region", False)


def test_builder_matches_cli_free_pick(capsys: pytest.CaptureFixture[str], snap_path: Path) -> None:
    rows = _MOD.build_rows(snap_path, "go", at=_AT)
    for row, (_label, flags, _overrides) in zip(rows, _MOD.COMBOS, strict=True):
        payload = run_cli_json(
            capsys,
            "select",
            "--plan",
            "go",
            "--snapshot",
            str(snap_path),
            "--at",
            _AT.isoformat(),
            *shlex.split(flags),
        )
        assert (payload["tiers"]["free"] or None) == row.model_id


def test_cli_plan_defaults_to_snapshot_plan(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Without --plan the builder resolves the snapshot's plan, like ``select``."""
    plans: list[str] = []
    real_select = _MOD.select_tiers

    def spy(models, criteria):
        plans.append(criteria.plan)
        return real_select(models, criteria)

    monkeypatch.setattr(_MOD, "select_tiers", spy)
    snap = write_snapshot(
        tmp_path / "snapshot.json",
        [make_model("paid", output=1.0, monthly_allowance=15.0, aa_iq=80.0)],
        plan="go-plus",
    )
    _MOD.main(["--snapshot", str(snap)])
    assert plans
    assert set(plans) == {"go-plus"}


def test_combo_order_permutation_is_stable(monkeypatch: pytest.MonkeyPatch) -> None:
    original = _MOD.build_rows(_FIXTURE, "go", at=_AT)
    monkeypatch.setattr(_MOD, "COMBOS", tuple(reversed(_MOD.COMBOS)))
    reversed_rows = _MOD.build_rows(_FIXTURE, "go", at=_AT)
    by_label = {row.label: row for row in original}
    for row in reversed_rows:
        assert row == by_label[row.label]


def test_cli_writes_bare_array(tmp_path: Path) -> None:
    output = tmp_path / "free-matrix.json"
    subprocess.run(
        [sys.executable, str(_SCRIPT_PATH), "--snapshot", str(_FIXTURE), "--output", str(output)],
        check=True,
    )
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert isinstance(payload, list)
    assert len(payload) == len(_MOD.COMBOS)
    assert all(set(row) == set(_KEYS) for row in payload)


def test_cli_creates_output_parent_dirs(tmp_path: Path) -> None:
    output = tmp_path / "nested" / "dir" / "free-matrix.json"
    subprocess.run(
        [sys.executable, str(_SCRIPT_PATH), "--snapshot", str(_FIXTURE), "--output", str(output)],
        check=True,
    )
    assert len(json.loads(output.read_text(encoding="utf-8"))) == len(_MOD.COMBOS)


def test_tristate_passthrough(tmp_path: Path) -> None:
    paid = make_model("paid", output=1.0, monthly_allowance=15.0, aa_iq=80.0)
    rows_by_zdr = {}
    for zdr in (True, False, None):
        free = make_model(
            "free-a",
            provider_id="other",
            privacy=Privacy(zdr=zdr, trains_on_data=True, retention_days=0, limited_regions=False),
        )
        snap = write_snapshot(tmp_path / f"snap-{zdr}.json", [paid, free])
        rows = {row.label: row for row in _MOD.build_rows(snap, "go", at=_AT)}
        rows_by_zdr[zdr] = rows
        assert rows["Allow free training"].zdr_eligible is zdr
        # The default combo excludes a free model that trains on data: no pick, no verdict.
        default = rows["Default (no training, region locked)"]
        assert default.model_id is None
        assert default.zdr_eligible is None
    # The fields are independent, not composite: training stays True beside proven ZDR.
    assert rows_by_zdr[True]["Allow free training"].trains_on_data is True


def test_failure_row_all_null(tmp_path: Path) -> None:
    snap = write_snapshot(
        tmp_path / "snapshot.json",
        [make_model("paid-unbenchmarked", output=1.0, monthly_allowance=15.0)],
    )
    rows = _MOD.build_rows(snap, "go", at=_AT)
    assert rows
    for row in rows:
        assert row.model_id is None
        assert (
            row.zdr_eligible,
            row.trains_on_data,
            row.retention_days,
            row.limited_regions,
        ) == (None, None, None, None)


def test_capability_gate_failure_row_is_null(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A future combo that activates a capability gate yields a null row, not a crash."""
    monkeypatch.setattr(_MOD, "COMBOS", (("Vision only", "", {"require_vision": True}),))
    snap = write_snapshot(
        tmp_path / "snapshot.json",
        [make_model("paid", output=1.0, monthly_allowance=15.0, aa_iq=80.0)],
    )
    rows = _MOD.build_rows(snap, "go", at=_AT)
    assert rows[0].model_id is None
    assert rows[0].zdr_eligible is None


def test_empty_free_pick_is_null_model_id(tmp_path: Path) -> None:
    snap = write_snapshot(
        tmp_path / "snapshot.json",
        [make_model("paid", output=1.0, monthly_allowance=15.0, aa_iq=80.0)],
    )
    rows = _MOD.build_rows(snap, "go", at=_AT)
    assert rows
    for row in rows:
        assert row.model_id is None


def test_no_privacy_record_yields_null_zdr_fields(tmp_path: Path) -> None:
    snap = write_snapshot(
        tmp_path / "snapshot.json",
        [
            make_model("paid", output=1.0, monthly_allowance=15.0, aa_iq=80.0),
            make_model("free-a", privacy=None),
        ],
    )
    rows = _MOD.build_rows(snap, "go", at=_AT)
    assert rows
    for row in rows:
        assert row.model_id == "opencode-go/free-a"
        assert row.zdr_eligible is None
        assert row.trains_on_data is None
        assert row.retention_days is None
        # Never the model's False default: an absent record is unknown.
        assert row.limited_regions is None


def test_no_sentinel_strings_and_key_set_equality(tmp_path: Path) -> None:
    ok_snap = write_snapshot(
        tmp_path / "ok.json",
        [
            make_model("paid", output=1.0, monthly_allowance=15.0, aa_iq=80.0),
            make_model(
                "free-a",
                privacy=Privacy(
                    zdr=True, trains_on_data=False, retention_days=0, limited_regions=True
                ),
            ),
        ],
    )
    failed_snap = write_snapshot(
        tmp_path / "failed.json",
        [make_model("paid-unbenchmarked", output=1.0, monthly_allowance=15.0)],
    )
    rows = [
        asdict(row)
        for row in (
            *_MOD.build_rows(ok_snap, "go", at=_AT),
            *_MOD.build_rows(failed_snap, "go", at=_AT),
        )
    ]
    text = json.dumps(rows)
    for sentinel in ("Error", "None"):
        assert sentinel not in text
    for row in rows:
        assert set(row) == set(_KEYS)
        for key in ("zdr_eligible", "trains_on_data", "retention_days", "limited_regions"):
            assert not isinstance(row[key], str)
        assert row["model_id"] is None or row["model_id"] == "opencode-go/free-a"


def test_workflow_uses_builder() -> None:
    """CI builds the artifact once with the typed builder, gates it, then publishes."""
    text = _WORKFLOW.read_text(encoding="utf-8")
    assert "scripts/build_free_matrix.py" in text
    assert "--snapshot out/snapshot.json" in text
    assert '--plan "$OPTIMIZER_PLAN"' in text
    assert "--output out/free-matrix.json" in text
    assert "jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json" in text
    # A gate failure must surface the offending artifact, not exit silently.
    assert "::error::free-matrix.json violates the published contract" in text
    assert "jq . out/free-matrix.json >&2" in text
    # Downstream consumers of the artifact stay unchanged.
    assert "--free-matrix-json out/free-matrix.json" in text
    assert "cp out/free-matrix.json out/site/free-matrix.json" in text
    # The sentinel-producing shell loop must never come back.
    assert "free_matrix='[]'" not in text
    assert "Allow both (CI setting)|--allow-global-region --allow-free-training" not in text
    assert 'model_id="Error"' not in text

    # The free-matrix build/gate must be gated on optimizer_status == 0 and fold
    # failures into optimizer_status instead of exiting early under bash -e.
    step = text.split("- name: Run optimizer", 1)[1].split(
        "- name: Validate published artifacts", 1
    )[0]
    guard_idx = step.index('if [[ "$optimizer_status" -eq 0 ]]; then')
    build_idx = step.index("scripts/build_free_matrix.py")
    gate_idx = step.index("scripts/free_matrix_contract.jq")
    output_idx = step.index('echo "optimizer_status=$optimizer_status" >> "$GITHUB_OUTPUT"')
    assert guard_idx < build_idx < gate_idx < output_idx
    assert "::error::build_free_matrix.py failed." in step
    assert "exit 1" not in step[:output_idx]
    assert step.count("optimizer_status=1") >= 2


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")
def test_contract_gate_accepts_and_rejects(tmp_path: Path) -> None:
    """The checked-in gate accepts valid rows and rejects sentinels, drops and wrong counts."""
    valid_rows = [asdict(row) for row in _MOD.build_rows(_FIXTURE, "go", at=_AT)]

    def gate(payload: object, name: str) -> int:
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return subprocess.run(
            ["jq", "-e", "-f", str(_CONTRACT), str(path)],
            capture_output=True,
            check=False,
        ).returncode

    assert gate(valid_rows, "valid") == 0
    # A published `false` is data, not a sentinel.
    zdr_false = [dict(row) for row in valid_rows]
    zdr_false[0]["zdr_eligible"] = False
    assert gate(zdr_false, "zdr-false") == 0

    string_zdr = [dict(row) for row in valid_rows]
    string_zdr[0]["zdr_eligible"] = "Error"
    assert gate(string_zdr, "string-zdr") != 0

    # Legacy sentinels and non-string identity fields are contract violations too.
    for sentinel in ("Error", "None"):
        sentinel_model = [dict(row) for row in valid_rows]
        sentinel_model[0]["model_id"] = sentinel
        assert gate(sentinel_model, f"sentinel-model-{sentinel}") != 0
    for key in ("label", "flags"):
        null_field = [dict(row) for row in valid_rows]
        null_field[0][key] = None
        assert gate(null_field, f"null-{key}") != 0

    string_retention = [dict(row) for row in valid_rows]
    string_retention[0]["retention_days"] = "None"
    assert gate(string_retention, "string-retention") != 0

    for bad_retention, name in ((30.5, "float-retention"), (True, "bool-retention")):
        bad = [dict(row) for row in valid_rows]
        bad[0]["retention_days"] = bad_retention
        assert gate(bad, name) != 0

    for good_retention, name in ((0, "zero-retention"), (30, "int-retention"), (None, "null-ret")):
        good = [dict(row) for row in valid_rows]
        good[0]["retention_days"] = good_retention
        assert gate(good, name) == 0

    dropped_key = [dict(row) for row in valid_rows]
    del dropped_key[0]["limited_regions"]
    assert gate(dropped_key, "dropped-key") != 0

    assert gate(valid_rows[:3], "three-rows") != 0
