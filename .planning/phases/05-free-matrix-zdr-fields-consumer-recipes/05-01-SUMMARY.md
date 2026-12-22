---
phase: 05-free-matrix-zdr-fields-consumer-recipes
plan: 01
subsystem: scripts
tags: [python, dataclass, free-matrix, zdr, privacy, selection-engine, json-artifact]

# Dependency graph
requires: []
provides:
  - "scripts/build_free_matrix.py: typed FreeMatrixRow builder (COMBOS, _zdr_fields, build_rows, main)"
  - "tests/test_build_free_matrix.py: row-shape, tri-state, failure-row, key-set, combo-parity and permutation tests"
affects: [05-02, 05-03]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
# Same estimateTokens scale (chars/4 over the realized diff), never a harness token count.
actuals:
  tokens: 3169
  tasks: 3
  commits: 3
  plan_head_before: 0475691a06e512f70a68d9b67a73ecc34dc4788d
  plan_head_after: 22104afbad6fa6e7e40b8a8e2b255f7fc7bf1e99

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Typed row projection: ZDR fields read from Privacy attributes, never parsed from CLI text"
    - "Total row contract: success and failure rows share one seven-key set; null carries absence, never a sentinel string"

key-files:
  created:
    - scripts/build_free_matrix.py
    - tests/test_build_free_matrix.py
  modified: []

key-decisions:
  - "zdr_eligible is the picked model's Privacy.zdr verbatim; a missing privacy record yields four nulls, never False defaults"
  - "A combo that raises BenchmarksUnavailableError/CapabilityGateError or has an empty free pick emits a row with every key present and null"
  - "COMBOS pairs each display flag string with its criteria overrides so the label and the selection can never drift"
  - "plan_models + attach_health run inside the combo loop so each row starts from a fresh deep copy"
  - "The CLI parity test pins --at to the builder's reference time so time-dependent price multipliers cannot diverge the picks"
  - "The tracer test was renamed test_rows_shape once it asserted four rows keyed by label; a 'single combo' name would have lied"

patterns-established:
  - "Consumer artifact builders in scripts/ compose the engine in-process instead of shelling out to the CLI"

requirements-completed: [REQ-008]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Typed builder emits the bare-array free-matrix artifact: one seven-key row per flag combo from a snapshot"
    requirement: REQ-008
    verification:
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_rows_shape"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_rows_one_per_combo"
        status: pass
      - kind: integration
        ref: "tests/test_build_free_matrix.py::test_builder_matches_cli_free_pick"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_cli_writes_bare_array"
        status: pass
    human_judgment: false
  - id: D2
    description: "Honest ZDR row contract: tri-state passthrough, no coercion, no sentinel strings, unbroken key set on failure"
    requirement: REQ-008
    verification:
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_tristate_passthrough"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_failure_row_all_null"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_empty_free_pick_is_null_model_id"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_no_privacy_record_yields_null_zdr_fields"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_no_sentinel_strings_and_key_set_equality"
        status: pass
    human_judgment: false
  - id: D3
    description: "Combo parity: flags string agrees with criteria overrides, and permuting combo order cannot change any row"
    requirement: REQ-008
    verification:
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_flags_match_criteria_overrides"
        status: pass
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_combo_order_permutation_is_stable"
        status: pass
    human_judgment: false

# Metrics
duration: 3min
completed: 2026-12-21
status: complete
---

# Phase 5 Plan 1: Free-Matrix ZDR Builder Summary

**Typed in-process free-matrix builder: four flag combos selected through the real engine, seven always-present keys per row, and ZDR fields passed through from `Privacy` as honest tri-state values instead of `"Error"`/`"None"` sentinels.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-21T23:55:40Z
- **Completed:** 2026-12-21T23:58:20Z
- **Tasks:** 3
- **Files modified:** 2 created

## Accomplishments

- `scripts/build_free_matrix.py` replaces the bash/`jq` matrix loop's data source with one composition of `load_snapshot` → `effective_plan` → `plan_models`/`attach_health` → `select_tiers`, importing the engine instead of reimplementing ranking.
- `FreeMatrixRow` is a frozen dataclass with exactly seven fields; `asdict` + `json.dumps` keeps every key, including `null` ones, so failure rows can never shrink the shape.
- `_zdr_fields` projects `Privacy.zdr`/`trains_on_data`/`retention_days`/`limited_regions` verbatim; a missing privacy record yields four nulls (including `limited_regions`, never its `False` default).
- A combo whose selection raises (`BenchmarksUnavailableError`, `CapabilityGateError`) or whose free pick is empty emits a row with `model_id` and all ZDR fields null; the process still exits 0.
- The four emitted rows are provably identical to independent CLI selections and invariant under reversed combo order.
- Full offline suite green (524 passed, 14 skipped); `ruff check` and `ruff format --check .` clean; `pyproject.toml` unchanged (zero new dependencies).

## Task Commits

Each task was committed atomically:

1. **Task 1: One combo end-to-end (tracer)** - `bb8e9f8` (feat)
2. **Task 2: All four flag combos with criteria parity** - `ec9eb22` (feat)
3. **Task 3: Failure, empty-pick and unknown-privacy rows** - `22104af` (feat)

**Plan metadata:** committed separately as the summary commit (docs: complete plan)

## Files Created/Modified

- `scripts/build_free_matrix.py` - `FreeMatrixRow`, `COMBOS`, `_zdr_fields`, `build_rows`, `main` CLI (`--snapshot`, `--plan`, `--output`, `--at`)
- `tests/test_build_free_matrix.py` - 11 tests covering row shape, combo order, flags/criteria parity, CLI parity, permutation stability, tri-state passthrough, failure rows, empty picks, missing privacy and sentinel/key-set equality

## Decisions Made

- `zdr_eligible` is a verbatim attribute read; no `or False`, no `bool(...)`, no composite inference from retention/training.
- Failures are data: exceptions are caught per combo and produce a full-key null row rather than a non-zero exit.
- The CLI parity test passes `--at` with the builder's fixed reference time so time-dependent price multipliers cannot make the comparison flaky.
- `test_single_combo_row_shape` was renamed `test_rows_shape` after it was retargeted to four rows; the old name no longer described it.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- `ruff format` rewrote two long signatures and preferred Python 3.15's unparenthesized `except A, B:` form; both were formatting-only fixes applied before each task commit.

## User Setup Required

None - no external service configuration required. (The workflow replacement that consumes this builder is plan 05-02.)

## Next Phase Readiness

- `build_rows` and `FreeMatrixRow` are ready to be wired into `run-optimizer.yml` and gated by `scripts/free_matrix_contract.jq` in plan 05-02.
- The consumer recipes in plan 05-03 can rely on the seven-key rows, `select(.zdr_eligible == true)` semantics, and null `model_id` on failure.

## Self-Check: PASSED

- `scripts/build_free_matrix.py` exists
- `tests/test_build_free_matrix.py` exists
- commits `bb8e9f8`, `ec9eb22`, `22104af` are ancestors of HEAD
- `uv run pytest tests/test_build_free_matrix.py -x -q` → 11 passed
- `uv run pytest -q` → 524 passed, 14 skipped
- `uv run ruff check` / `uv run ruff format --check .` → clean
- `git diff --stat -- pyproject.toml` → empty

---
*Phase: 05-free-matrix-zdr-fields-consumer-recipes*
*Completed: 2026-12-21*
