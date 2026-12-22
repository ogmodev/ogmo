#!/usr/bin/env python3
"""Maintain the published v1 JSON Schemas for the consumer-facing artifacts.

The schema-only pydantic models mirror the payloads written by the real
emitters (``select --all-profiles --format json``, ``build_models_rows`` and
``build_free_matrix.build_rows``). The committed schemas are a pure function of
these models, so ``--check`` can prove the published contract has not drifted.

Each schema is Draft 2020-12 with a versioned ``$id`` under
``https://ogmo.dev/ogmo/schemas/v1/``, an open root (additive fields never break
a consumer) and ``required[]`` entries that reject a payload missing a contract
key. The models are schema/validation-only: generation uses
``model_json_schema(mode="serialization")`` so serializer unions such as
``"unlimited"`` validate as published.

Verbs: ``--write`` regenerates ``docs/schemas/v1/*.v1.schema.json``,
``--check`` fails when a committed schema differs from the generated one, and
``--validate-dir DIR`` validates the published payload files in ``DIR``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, RootModel, ValidationError

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "docs" / "schemas" / "v1"
SCHEMA_URL_BASE = "https://ogmo.dev/ogmo/schemas/v1"
DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"

# A request estimate is a JSON number or the published "unlimited" string.
Count = int | float | Literal["unlimited"]


class Health(BaseModel):
    """Seven-key orthogonal health metadata; never used for ranking."""

    model_config = ConfigDict(extra="allow")
    state: str
    degraded_windows_7d: int | None
    outage_windows_7d: int | None
    observed_ttft_s: float | None
    observed_tps: float | None
    fetched_at: str | None
    scope: str


class PriceChange(BaseModel):
    """The next scheduled price change relative to the run's reference time."""

    at: str
    multiplier: float


class PrivacyRecord(BaseModel):
    """One model's data-handling and region record as published in select.json."""

    model_config = ConfigDict(extra="allow")
    trains_on_data: bool | None
    retention_days: int | None
    zdr: bool | None
    requires_global_region: bool
    limited_regions: bool
    note: str | None
    agreement_valid_until: str | None


class SnapshotInfo(BaseModel):
    """Where the run's data came from and how fresh the intelligence is."""

    source: str
    benchmark_source: str
    status_source: str
    status_fetched_at: str | None
    status_stale: bool | None
    benchmark_error: str | None = None
    benchmark_stats: dict[str, Any] | None = None


class Settings(BaseModel):
    """The effective selection criteria serialized for provenance (21 keys)."""

    top_n: int
    profile: str
    price_basis: str
    allow_global_region: bool
    allow_paid_training: bool
    allow_free_training: bool
    max_retention_days: int | None
    require_zdr: bool
    require_vision: bool
    require_tools: bool
    require_reasoning: bool
    exclude_outage: bool
    exclude_degraded: bool
    min_context: int
    min_output: int
    max_output_cost: float | None
    max_burn: float | None
    skip: list[str]
    prefer: dict[str, str]
    weights: list[float] | None
    at: str | None


class Explanation(BaseModel):
    """One tier's selection rationale.

    Only the intersection of the populated and empty-tier branches is required;
    every other key is emitted conditionally and stays optional.
    """

    model_config = ConfigDict(extra="allow")
    model_id: str
    name: str
    max_output: int | None
    vision: bool | None
    tool_calling: bool | None
    reasoning: bool | None
    structured_output: bool | None
    health: Health
    monthly_allowance: float | Literal["unlimited"] | None = None
    output_cost_per_1m: float | None = None
    turn_cost_usd: float | None = None
    quota_burn_pct: float | None = None
    aa_iq: float | None = None
    aa_engineering: float | None = None
    speed_tps: float | None = None
    bpe: float | None = None
    is_pareto: bool | None = None
    context: int | None = None
    requests_per_5h: Count | None = None
    requests_per_month: Count | None = None
    privacy: PrivacyRecord | None = None
    price_multiplier: float | int | None = None
    next_price_change: PriceChange | None = None


class ExcludedEntry(BaseModel):
    """One model dropped by the eligibility filters, with every reason attached."""

    model_config = ConfigDict(extra="allow")
    model_id: str
    reasons: list[str]


class PlanPayload(BaseModel):
    """One plan's select payload: picks, provenance, settings and explanations."""

    model_config = ConfigDict(extra="allow")
    plan: str
    tiers: dict[str, str]
    names: dict[str, str]
    snapshot: SnapshotInfo
    settings: Settings
    generated_at: str
    opencode_fetched_at: str | None
    intelligence_fetched_at: str | None
    explanations: dict[str, Explanation] | None = None
    fallbacks: dict[str, list[str]] | None = None
    excluded: list[ExcludedEntry] | None = None
    profiles: dict[str, PlanPayload] | None = None


class SelectPayload(PlanPayload):
    """The published all-plan select.json collection."""

    model_config = ConfigDict(
        extra="allow",
        json_schema_extra={
            "$schema": DRAFT_2020_12,
            "$id": f"{SCHEMA_URL_BASE}/select.v1.schema.json",
        },
    )
    schema_version: Literal[1]
    plans: dict[str, PlanPayload]


PlanPayload.model_rebuild()


class FreeMatrixRow(BaseModel):
    """One published free-matrix row; every key is always present (null when unknown)."""

    model_config = ConfigDict(extra="allow")
    label: str
    flags: str
    model_id: str | None
    zdr_eligible: bool | None
    trains_on_data: bool | None
    retention_days: int | None
    limited_regions: bool | None


class FreeMatrixPayload(RootModel[list[FreeMatrixRow]]):
    """The bare-array free-matrix.json contract."""

    model_config = ConfigDict(
        json_schema_extra={
            "$schema": DRAFT_2020_12,
            "$id": f"{SCHEMA_URL_BASE}/free-matrix.v1.schema.json",
        }
    )


class ModelsRow(BaseModel):
    """One published models.json row: status, ranking and metadata of a catalogue model."""

    model_config = ConfigDict(extra="allow")
    model_id: str
    name: str
    status: str
    tiers: list[str]
    aa_ranking: bool | None
    rank: int | None
    reason: str
    vision: bool | None
    tool_calling: bool | None
    reasoning: bool | None
    structured_output: bool | None
    max_output: int | None
    health: Health


class ModelsPayload(RootModel[list[ModelsRow]]):
    """The bare-array models.json contract."""

    model_config = ConfigDict(
        json_schema_extra={
            "$schema": DRAFT_2020_12,
            "$id": f"{SCHEMA_URL_BASE}/models.v1.schema.json",
        }
    )


# Published artifact name -> (payload filename, schema-only model). One registry:
# file paths and ``$id`` values are derived from it and from ``SCHEMA_URL_BASE``.
ARTIFACTS: dict[str, tuple[str, type[BaseModel]]] = {
    "select": ("select.json", SelectPayload),
    "free-matrix": ("free-matrix.json", FreeMatrixPayload),
    "models": ("models.json", ModelsPayload),
}


def schema_path(name: str) -> Path:
    """Committed schema file for one published artifact name."""
    return SCHEMA_DIR / f"{name}.v1.schema.json"


def _schema_text(schema: dict[str, Any]) -> str:
    """Canonical committed text for one generated schema."""
    return json.dumps(schema, indent=2) + "\n"


def build_schemas() -> dict[str, dict[str, Any]]:
    """Generate every published schema from its schema-only model."""
    return {
        name: cls.model_json_schema(mode="serialization") for name, (_, cls) in ARTIFACTS.items()
    }


def write_schemas() -> None:
    """Write every generated schema to its committed path."""
    for name, schema in build_schemas().items():
        path = schema_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_schema_text(schema), encoding="utf-8")


def check_schemas() -> list[str]:
    """Return the artifact names whose committed schema text differs from the generated one."""
    drifted: list[str] = []
    for name, schema in build_schemas().items():
        try:
            committed = schema_path(name).read_text(encoding="utf-8")
        except OSError:
            drifted.append(name)
            continue
        if committed != _schema_text(schema):
            drifted.append(name)
    return drifted


def _format_error(filename: str, exc: Exception) -> str:
    """Name the file and error locations only; never echo the payload body."""
    if isinstance(exc, ValidationError):
        details = "; ".join(
            f"{'.'.join(str(part) for part in error['loc']) or '<root>'}: {error['msg']}"
            for error in exc.errors()
        )
        return f"{filename}: {details}"
    return f"{filename}: {exc}"


def validate_dir(path: Path) -> list[str]:
    """Validate every published payload in ``path``; return one error string per failure."""
    errors: list[str] = []
    for _name, (filename, cls) in ARTIFACTS.items():
        try:
            # bytes: pydantic decodes UTF-8 itself, so a non-UTF-8 payload is a
            # ValidationError attributed to the file instead of a UnicodeDecodeError.
            # strict=True enforces the published JSON Schema types without lax coercion.
            raw = (path / filename).read_bytes()
            cls.model_validate_json(raw, strict=True)
            if cls is SelectPayload:
                # pydantic accepts JSON true for Literal[1] because True == 1 in Python;
                # Draft 2020-12 const: 1 rejects booleans.
                parsed = json.loads(raw)
                if isinstance(parsed, dict) and isinstance(parsed.get("schema_version"), bool):
                    errors.append(f"{filename}: schema_version: Input should be 1, not a boolean")
        except (OSError, ValidationError) as exc:
            errors.append(_format_error(filename, exc))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_mutually_exclusive_group(required=True)
    verbs.add_argument("--write", action="store_true", help="Regenerate the committed schemas")
    verbs.add_argument(
        "--check",
        action="store_true",
        help="Fail when a committed schema differs from the generated one",
    )
    verbs.add_argument(
        "--validate-dir",
        type=Path,
        metavar="DIR",
        help="Validate the published payload files in DIR",
    )
    args = parser.parse_args(argv)

    if args.write:
        write_schemas()
        return 0
    if args.check:
        drifted = check_schemas()
        for name in drifted:
            print(f"{schema_path(name)} is out of date; run --write", file=sys.stderr)
        return 1 if drifted else 0
    errors = validate_dir(args.validate_dir)
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
