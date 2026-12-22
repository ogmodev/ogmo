# Phase 2: Capabilities End-to-End - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-18
**Phase:** 02-capabilities-end-to-end
**Areas discussed:** Snapshot & Published Contract, Capability UX

---

## Snapshot & Published Contract

### Q1: Snapshot schema version for capability fields

| Option | Description | Selected |
|--------|-------------|----------|
| Stay on v4 | Additive null-defaulted fields; old snapshots load unchanged; diff across the boundary works; no migration | ✓ |
| Bump to v5 | Cleaner version signal, but forces a v4→v5 default-fill migration and health-shape co-design now | |

**User's choice:** Accept all (recommended answers)
**Notes:** Entry gate recorded explicitly: the snapshot stays `SNAPSHOT_SCHEMA_VERSION=4`.

### Q2: Shape of capability fields in snapshot / models.json / explanations.<tier>

| Option | Description | Selected |
|--------|-------------|----------|
| Flat keys | `vision`, `tool_calling`, `reasoning`, `structured_output` at each location; matches SC1 literal reading | ✓ |
| Nested `capabilities` object | Tidier grouping, but public-contract reshape later is harder | |

**User's choice:** Accept all (recommended answers)
**Notes:** `max_output` stays a formatter alias over `limit.output` with no second stored copy.

---

## Capability UX

### Q3: Exclusion reason wording when a capability gate excludes a model

| Option | Description | Selected |
|--------|-------------|----------|
| vision capability not proven (--require-vision) | Fact + cause; most actionable | ✓ |
| requires vision (--require-vision) | Shortest; hides whether false, null or missing | |
| excluded by capability criteria | Matches generic privacy phrasing; hides which capability failed | |

**User's choice:** vision capability not proven (--require-vision)
**Notes:** The first Q3 answer came back as a Q4 option; Q3 was re-asked and recorded.

### Q4: Where capability data appears for humans

| Option | Description | Selected |
|--------|-------------|----------|
| JSON only | Smallest diff; published JSON is the consumer surface | |
| Add capability columns to --explain table | Tri-state visible at a glance; wider table | ✓ |
| Compact marker column | Dense `caps:v/t/r` marker; needs a legend | |

**User's choice:** Add capability columns to --explain table
**Notes:** JSON locations required by SC1 remain the contract; the table is additive UX.

---

## Decided autonomously

[auto] [Sourcing] — Q: "How do catalogue and models.dev values merge?" → Selected: "Per field: catalogue wins; models.dev fills only unknown (null) fields" (reversible technical — one merge function, no persisted state)
[auto] [max_output] — Q: "Store max_output separately?" → Selected: "No — formatter alias over existing limit.output" (reversible technical — formatting only)
[auto] [Vision] — Q: "What proves vision?" → Selected: "image in input modalities; bare attachment does not" (reversible technical — single predicate)
[auto] [structured_output] — Q: "Source when absent upstream?" → Selected: "models.dev value if present, else null (never false)" (reversible technical — mapping only)
[auto] [Gates] — Q: "Separate logic for the free pool?" → Selected: "No — same reason function in both filter paths" (reversible technical — shared helper)
[auto] [Settings] — Q: "How are active flags echoed?" → Selected: "Flat require_vision / require_tools / require_reasoning, mirroring require_zdr" (reversible technical — additive key)
[auto] [Compatibility] — Q: "How does diff load pre-capability snapshots?" → Selected: "Defaulted null fields under v4 → additive load, no version rejection" (reversible technical — defaults only)

## the agent's Discretion

- Exact models.dev field mapping per capability (plan-time discovery against recorded fixture shapes).
- Table column layout for capability columns in `--explain`.
- Whether `structured_output` gets a table column or stays JSON-only.

## Deferred Ideas

None.
