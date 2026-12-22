#!/usr/bin/env python3
"""Build the published free-matrix rows from a snapshot: one row per flag combo.

Each row is a typed seven-key record: the free-tier pick for one privacy/region
flag combination plus that model's published ZDR fields, projected from
``Privacy`` attributes (never parsed from CLI text). A row whose combo cannot be
selected, or whose free pick is empty, keeps every key with ``null`` values
instead of a sentinel string.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from opencode_go_model_optimizer.engine.criteria import SelectionCriteria
from opencode_go_model_optimizer.engine.tiers import (
    BenchmarksUnavailableError,
    CapabilityGateError,
    select_tiers,
)
from opencode_go_model_optimizer.ingest.models import Privacy, effective_plan
from opencode_go_model_optimizer.ingest.snapshot import attach_health, load_snapshot, plan_models

# One entry per published row: (label, flag string shown to consumers, criteria overrides).
# Labels and flag strings are byte-identical to the workflow heredoc this replaces.
COMBOS: tuple[tuple[str, str, dict[str, Any]], ...] = (
    ("Default (no training, region locked)", "", {}),
    ("Allow free training", "--allow-free-training", {"allow_free_training": True}),
    ("Allow global region", "--allow-global-region", {"allow_global_region": True}),
    (
        "Allow both (CI setting)",
        "--allow-global-region --allow-free-training",
        {"allow_global_region": True, "allow_free_training": True},
    ),
)

_ZDR_KEYS = ("zdr_eligible", "trains_on_data", "retention_days", "limited_regions")


@dataclass(frozen=True)
class FreeMatrixRow:
    """One published free-matrix row; every field is always present."""

    label: str
    flags: str
    model_id: str | None
    zdr_eligible: bool | None
    trains_on_data: bool | None
    retention_days: int | None
    limited_regions: bool | None


def _zdr_fields(privacy: Privacy | None) -> dict[str, Any]:
    """Tri-state passthrough of the four ZDR fields; a missing record is unknown, never False."""
    if privacy is None:
        return dict.fromkeys(_ZDR_KEYS)
    return {
        "zdr_eligible": privacy.zdr,
        "trains_on_data": privacy.trains_on_data,
        "retention_days": privacy.retention_days,
        "limited_regions": privacy.limited_regions,
    }


def build_rows(
    snapshot_path: Path, plan: str | None, *, at: datetime | None = None
) -> list[FreeMatrixRow]:
    """Build one row per flag combo from one loaded snapshot."""
    snap = load_snapshot(snapshot_path)
    # Mirror the CLI: no --plan means the snapshot's own plan, not a hardcoded "go".
    resolved = effective_plan(snap.plan, plan, snap.models) if plan is not None else snap.plan
    by_full_id = {m.full_id: m for m in snap.models}
    rows: list[FreeMatrixRow] = []
    for label, flags, overrides in COMBOS:
        # Fresh deep copy per combo: exactly like an independent CLI invocation.
        models = attach_health(plan_models(snap.models, resolved), snap.metadata)
        criteria = SelectionCriteria(plan=resolved, at=at or datetime.now(UTC), **overrides)
        try:
            selection = select_tiers(models, criteria)
        except BenchmarksUnavailableError, CapabilityGateError:
            # A failed combo is data, not a process failure: keep every key, values null.
            # CapabilityGateError is defensive: today's COMBOS only override training/region
            # flags, but a future combo could activate a capability gate.
            rows.append(FreeMatrixRow(label, flags, None, **_zdr_fields(None)))
            continue
        pick = selection.primary.get("free") or None
        picked = by_full_id.get(pick) if pick else None
        privacy = picked.privacy if picked else None
        rows.append(FreeMatrixRow(label, flags, pick, **_zdr_fields(privacy)))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True, help="Snapshot JSON to read")
    parser.add_argument(
        "--plan",
        default=None,
        help="Plan id used for allowance lookups (default: the snapshot's plan)",
    )
    parser.add_argument("--output", type=Path, help="Write the JSON array here (default: stdout)")
    parser.add_argument(
        "--at", type=datetime.fromisoformat, default=None, help="Reference UTC time"
    )
    args = parser.parse_args(argv)
    rows = [asdict(row) for row in build_rows(args.snapshot, args.plan, at=args.at)]
    text = json.dumps(rows, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
