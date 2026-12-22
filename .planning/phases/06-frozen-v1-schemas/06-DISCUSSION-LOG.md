# Phase 6: Frozen v1 Schemas - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-22
**Phase:** 06-frozen-v1-schemas
**Areas discussed:** Schema seam & identity, Schema discoverability

---

## Schema seam & identity

### Q1: Which generation/validation seam?

| Option | Description | Selected |
|--------|-------------|----------|
| Pydantic-only | Serialization-mode models generate schemas; payloads validated via model_validate/TypeAdapter; zero new deps | ✓ |
| Hand-authored + dev-only `jsonschema` | Independent validator, but two sources of truth to keep in sync | |

**User's choice:** Accept all (recommended)

### Q2: What `$id` base?

| Option | Description | Selected |
|--------|-------------|----------|
| Canonical published URL | `https://ogmo.dev/ogmo/schemas/v1/<name>.schema.json`, version inside the id, immutable | ✓ |
| Raw GitHub URL | Ties ids to repo hosting | |
| Relative / urn ids | Not resolvable by consumers | |

**User's choice:** Accept all (recommended)

---

## Schema discoverability

### Q3: How should the published v1 schemas be discoverable beyond their URL?

| Option | Description | Selected |
|--------|-------------|----------|
| Publish without links | Smallest diff | |
| Link schemas from the data page | Each schema listed beside its artifact | ✓ |
| Link + validation snippet | Most useful, most docs to maintain | |

**User's choice:** Link schemas from the data page

---

## Decided autonomously

[auto] [Mode] — Q: "Which pydantic mode?" → Selected: "serialization mode" (reversible technical — one call)
[auto] [Roots] — Q: "Closed or open roots?" → Selected: "open roots with required[] teeth" (reversible technical — schema edit)
[auto] [Immutability] — Q: "Can v1 be edited?" → Selected: "no — breaking change ⇒ v2" (reversible technical — versioning convention)
[auto] [Live] — Q: "Can live validation fail the build?" → Selected: "transient-neutral classification" (reversible technical — classification)

## the agent's Discretion

- Schema-only model structure and `$schema`/`$id` injection.
- Validation script location and CI step ordering inside `optimize`.
- How the data page links the schemas.
- Which fixtures feed payload-validation tests.

## Deferred Ideas

None.
