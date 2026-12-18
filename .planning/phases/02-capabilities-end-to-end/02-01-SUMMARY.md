---
phase: 02-capabilities-end-to-end
plan: 01
subsystem: ingest + engine
tags: [pydantic, tri-state, capabilities, vision, snapshot-v4, fail-closed]

# Dependency graph
requires:
  - phase: 01-baseline-and-contract
    provides: v4 snapshot contract, Pareto tier allocator, privacy-gate precedent
provides:
  - Flat tri-state capability fields on NormalizedModel (vision wired end-to-end)
  - Catalogue and models.dev capability extraction with strict bool guards
  - Catalogue-authoritative per-field None-fill merge
  - capability_reasons helper gating require_vision in both filter paths
  - v4 pre-capability snapshot compatibility coverage
affects: [02-02, 02-03, 02-04]

# Actuals (#2632) — same estimateTokens scale (chars/4 over the realized diff).
actuals:
  tokens: 4116
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Tri-state upstream booleans as bool | None (None = not published, never False)"
    - "type(value) is bool guard at every untrusted ingest seam"
    - "Per-field `is None` merge with catalogue precedence (never falsy backfill)"
    - "One fail-closed reason helper consumed by _apply_filters and exclusion_reasons"

key-files:
  created: []
  modified:
    - src/opencode_go_model_optimizer/ingest/models.py
    - src/opencode_go_model_optimizer/ingest/catalogue.py
    - src/opencode_go_model_optimizer/ingest/models_dev.py
    - src/opencode_go_model_optimizer/ingest/snapshot.py
    - src/opencode_go_model_optimizer/engine/criteria.py
    - src/opencode_go_model_optimizer/engine/tiers.py
    - tests/test_ingest.py
    - tests/test_engine.py

key-decisions:
  - "Capability extraction tolerates bool and {\"supported\": bool} shapes at both seams; everything else is None"
  - "vision predicate is a stripped, lowercased `image*` token in modalities.input; attachment is never read"
  - "merge fills only fields still None, so a catalogue False survives a models.dev True"
  - "snapshot validator optional set is composed from CAPABILITY_FIELDS to keep one source of truth"
  - "_CAPABILITY_GATES holds the (field, flag, reason) rows so later capabilities add one row, not new logic"

patterns-established:
  - "Tri-state capability flow: extractor alias table -> NormalizedModel -> None-fill merge -> shared gate"
  - "Fail-closed predicate `is not True` for every required capability"

requirements-completed: [REQ-002, REQ-003]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Tri-state capability fields on NormalizedModel (vision, tool_calling, reasoning, structured_output), snapshot schema still v4"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_catalogue_capabilities_extraction"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_snapshot_lifecycle_pre_capability_v4_loads"
        status: pass
    human_judgment: false
  - id: D2
    description: "Catalogue and models.dev extraction: nested supported objects, image* modalities, malformed shapes ignored, attachment never a vision signal"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_models_dev_capabilities_extraction"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_catalogue_capabilities_malformed_values_ignored"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_models_dev_attachment_is_not_vision"
        status: pass
    human_judgment: false
  - id: D3
    description: "Capability values persist through save/reload: True stays True, False stays False, None stays None"
    requirement: REQ-002
    verification:
      - kind: integration
        ref: "tests/test_ingest.py#test_snapshot_lifecycle_capability_values_roundtrip"
        status: pass
    human_judgment: false
  - id: D4
    description: "Fail-closed --require-vision gate shared by the paid and free filter paths, with the named exclusion reason"
    requirement: REQ-003
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_capability_gate_matrix"
        status: pass
    human_judgment: false

# Metrics
duration: 3min
completed: 2026-12-18
status: complete
---

# Phase 02 Plan 01: Vision Capability End-to-End Summary

**Vision threads from catalogue/models.dev payloads through the tri-state model and the v4 snapshot into a fail-closed `--require-vision` gate shared by the paid Pareto pool and the free recency pool.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-18T23:24:13Z
- **Completed:** 2026-12-18T23:27:06Z
- **Tasks:** 2/2
- **Files modified:** 8 (6 source, 2 test)

## Accomplishments

- `NormalizedModel` now carries flat `bool | None` capability fields; `SNAPSHOT_SCHEMA_VERSION` stays 4 and no `max_output` field was added.
- Catalogue extraction tolerates `{"supported": bool}` and MIME `image/*` modality tokens; models.dev extraction maps `tool_call`/`reasoning`/`structured_output` and never reads `attachment`.
- `merge_catalogue_metadata` fills only unknown capability fields, so a catalogue `False` cannot be overwritten by a models.dev `True`.
- Pre-capability v4 payloads still validate because the four field names joined the validator's `optional` set.
- `capability_reasons` enforces `is not True` in both `_apply_filters` (selection, including free pool and `--prefer` seeding) and `exclusion_reasons` (named reasons in `excluded[]`).

## Task Commits

Each task was committed atomically:

1. **Task 1: Vision capability end-to-end (tracer)** - `c53ec15` (feat)
2. **Task 2: Tri-state boundary and v4 compatibility hardening** - `23c13c2` (test)

**Plan metadata:** committed after this summary (docs).

## Files Created/Modified

- `src/opencode_go_model_optimizer/ingest/models.py` - four flat tri-state capability fields after `speed_tps`
- `src/opencode_go_model_optimizer/ingest/catalogue.py` - `_supported`, `_image_input`, `_extract_capabilities`; splatted into `model_from_dict`
- `src/opencode_go_model_optimizer/ingest/models_dev.py` - `_tri_state_bool` and capability keys in `_extract_metadata`
- `src/opencode_go_model_optimizer/ingest/snapshot.py` - `CAPABILITY_FIELDS`, `_merge_capabilities`, extended `optional` set
- `src/opencode_go_model_optimizer/engine/criteria.py` - `require_vision`, `_CAPABILITY_GATES`, `capability_reasons`, capability branch in `exclusion_reasons`
- `src/opencode_go_model_optimizer/engine/tiers.py` - gate clause in `_apply_filters`
- `tests/test_ingest.py` - extraction, malformed-value, attachment, v4 pre-capability and roundtrip tests
- `tests/test_engine.py` - `test_capability_gate_matrix` covering False/None/missing vs True, paid and free pools

## Decisions Made

- Strict `type(value) is bool` at both ingest seams (not truthiness, not `isinstance`), matching the plan's T-02-01 mitigation.
- Shared `image*` predicate for both sources so `image/jpeg` (catalogue) and `image` (models.dev) behave identically.
- `optional` is built as `frozenset({"privacy", "multipliers", *CAPABILITY_FIELDS})` so the validator and the field tuple cannot drift.
- Only the vision row was added to `_CAPABILITY_GATES`; `tool_calling`/`reasoning` rows and projections land in 02-02/02-03 by design.

## Deviations from Plan

None - plan executed exactly as written. Task 2 needed no production-code changes.

## Issues Encountered

None. Full offline suite: 429 passed, 13 skipped. `uv run ruff check` is clean. `uv run ruff format --check .` reports only pre-existing unformatted Markdown code blocks in `.planning/phases/02-capabilities-end-to-end/02-PATTERNS.md` and `02-RESEARCH.md` (not touched by this plan; all code files are formatted).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The seams (alias tables, merge loop, gate helper, v4 validator) are proven on one real capability and ready for the remaining three capabilities plus projections in 02-02/02-03.
- No blockers.

---
*Phase: 02-capabilities-end-to-end*
*Completed: 2026-12-18*

## Self-Check: PASSED
