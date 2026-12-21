"""Tests for scripts/build_free_matrix.py."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from opencode_go_model_optimizer.ingest.snapshot import load_snapshot
from tests.conftest import load_script

_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT_PATH = _ROOT / "scripts" / "build_free_matrix.py"
_MOD = load_script("build_free_matrix", _SCRIPT_PATH)
_FIXTURE = _ROOT / "tests" / "fixtures" / "live_snapshot.json"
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


def test_single_combo_row_shape() -> None:
    rows = _MOD.build_rows(_FIXTURE, "go", at=_AT)
    assert len(rows) == 1
    row = rows[0]
    assert tuple(asdict(row)) == _KEYS
    assert isinstance(row.model_id, str) and row.model_id
    zdr_values = (row.zdr_eligible, row.trains_on_data, row.retention_days, row.limited_regions)
    assert all(type(value) is bool or value is None for value in zdr_values)
    snap = load_snapshot(_FIXTURE)
    picked = next(m for m in snap.models if m.full_id == row.model_id)
    assert row.zdr_eligible is (picked.privacy.zdr if picked.privacy else None)


def test_cli_writes_bare_array(tmp_path: Path) -> None:
    output = tmp_path / "free-matrix.json"
    subprocess.run(
        [sys.executable, str(_SCRIPT_PATH), "--snapshot", str(_FIXTURE), "--output", str(output)],
        check=True,
    )
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert isinstance(payload, list)
    assert len(payload) == 1
    assert set(payload[0]) == set(_KEYS)
