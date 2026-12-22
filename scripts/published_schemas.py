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
from typing import Any

from pydantic import BaseModel, ConfigDict, RootModel, ValidationError

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "docs" / "schemas" / "v1"
SCHEMA_URL_BASE = "https://ogmo.dev/ogmo/schemas/v1"
DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"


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


# Published artifact name -> (payload filename, schema-only model). One registry:
# file paths and ``$id`` values are derived from it and from ``SCHEMA_URL_BASE``.
ARTIFACTS: dict[str, tuple[str, type[BaseModel]]] = {
    "free-matrix": ("free-matrix.json", FreeMatrixPayload),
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
        name: cls.model_json_schema(mode="serialization")
        for name, (_, cls) in ARTIFACTS.items()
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
            cls.model_validate_json((path / filename).read_text(encoding="utf-8"))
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
