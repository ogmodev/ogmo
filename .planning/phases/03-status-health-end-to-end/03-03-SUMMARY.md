---
phase: 03-status-health-end-to-end
plan: 03
subsystem: formatters
tags: [health, models-json, explain-table, run-settings, fixtures, projection]

# Dependency graph
requires:
  - "03-01: ModelHealth, SnapshotMetadata.health/status_*, run-scoped NormalizedModel.health"
  - "03-02: exclude_outage/exclude_degraded settings keys and health filter wiring"
provides:
  - "scripts.optimizer_issue.common._bare_id/_health_row; build_models_rows row key health"
  - "formatters.table.format_health plus the Health column in --explain select tables"
  - "Run Settings Filters line echoing both health filter states"
  - "refresh_test_fixtures clearing health and status provenance on rename"
affects: [03-status-health-end-to-end, formatters, scripts, docs-site]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 3736
  tasks: 3
  commits: 3
plan_head_before: 7c57f8684220b8c174e2517373a50e490f669a40
plan_head_after: ed8a0ee197581e1883134776f31d149e42f66d16

tech-stack:
  added: []
  patterns:
    - "Explicit seven-key health skeleton overlaid with stored metadata, never a null-dropping dump"
    - "Unknown health renders '?' so it can never be mistaken for operational 'ok'"

key-files:
  created: []
  modified:
    - scripts/optimizer_issue/common.py
    - scripts/refresh_test_fixtures.py
    - src/opencode_go_model_optimizer/formatters/table.py
    - src/opencode_go_model_optimizer/formatters/select.py
    - src/opencode_go_model_optimizer/formatters/markdown.py
    - tests/test_render_issue.py
    - tests/test_refresh_test_fixtures.py
    - tests/test_formatters.py

key-decisions:
  - "Health is read from snapshot metadata by bare id and emitted on every models.json row outside the rank/snapshot/explanation whole-row choice, whose dumps drop nulls"
  - "_health_row starts from an explicit unknown skeleton (fetched_at from status provenance, scope unknown) and overlays only keys present in the stored entry, so all seven keys always exist"
  - "format_health abbreviates operational/degraded/outage as ok/deg/out and renders missing or unknown as '?', keeping unknown visibly distinct from healthy"
  - "The Health column sits immediately after Reasoning and before the optional Price x column; render_table already pads rows so no renderer change was needed"
  - "The Run Settings echo uses .get(..., False) for both health filters so select.json payloads generated before this phase still render"

requirements-completed: [REQ-004, REQ-005]

coverage:
  - id: D1
    description: "Every models.json row carries an explicit seven-key health object; unmatched rows are unknown with snapshot fetch provenance and scope unknown; fixture rename clears health keys"
    requirement: REQ-004
    verification:
      - kind: unit
        ref: "tests/test_render_issue.py#test_models_rows_carry_health"
        status: pass
      - kind: unit
        ref: "tests/test_refresh_test_fixtures.py#test_rename_snapshot_clears_health"
        status: pass
    human_judgment: false
  - id: D2
    description: "The --explain select table shows a Health column after Reasoning with unknown distinct from operational"
    requirement: REQ-004
    verification:
      - kind: unit
        ref: "tests/test_formatters.py#test_health_table_column"
        status: pass
    human_judgment: false
  - id: D3
    description: "The issue Run Settings Filters line echoes outage/degraded exclusion, defaulting to False for older payloads"
    requirement: REQ-005
    verification:
      - kind: unit
        ref: "tests/test_formatters.py#test_render_run_settings_lines_shows_health_filters"
        status: pass
    human_judgment: false

duration: 3min
completed: 2026-12-21
status: complete
---

# Phase 3 Plan 3: Health on Every Published Surface Summary

**Seven-key health on every models.json row, a Health column after Reasoning in the --explain table with unknown rendered as `?`, the Run Settings health-filter echo, and fixture-refresh cleanup that stops renamed ids from dangling**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-21T01:38:41Z
- **Completed:** 2026-12-21T01:41:18Z
- **Tasks:** 3
- **Files modified:** 8

## Accomplishments

- `scripts/optimizer_issue/common.py` gained `_bare_id` and `_health_row`; `build_models_rows` now emits `row["health"]` for every row from snapshot metadata by bare id, never from the null-dropping `rank_row or snap_row or ex` choice. Unmatched rows read `state: unknown`, `fetched_at` from `metadata.status_fetched_at`, `scope: unknown`, with all seven keys present.
- `scripts/refresh_test_fixtures.rename_snapshot` clears `metadata["health"]` and resets `status_source`/`status_fetched_at`/`status_stale` in the same block that clears `sources`, so renamed model ids can never leave dangling health keys.
- `formatters/table.py` gained `format_health` (`?` for missing/unknown, `ok`/`deg`/`out` for the known states, verbatim otherwise) and `formatters/select.py` renders a `Health` column immediately after `Reasoning` (before the optional `Price x`) in both single-plan and all-plan explain layouts.
- `formatters/markdown.render_run_settings_lines` echoes `outage excluded <bool>` and `degraded excluded <bool>` on the Filters line, defaulting to `False` when an older payload lacks the keys.

## Task Commits

Each task was committed atomically:

1. **Task 1: models.json health on every row plus fixture-refresh cleanup (tracer)** - `6a0aa73` (feat)
2. **Task 2: Health column in the --explain select table** - `ca693cf` (feat)
3. **Task 3: Run Settings echo of the health filters** - `ed8a0ee` (feat)

**Plan metadata:** see the final docs commit on this branch.

## Files Created/Modified

- `scripts/optimizer_issue/common.py` - `_HEALTH_KEYS`, `_bare_id`, `_health_row`, and the per-row health projection in `build_models_rows`.
- `scripts/refresh_test_fixtures.py` - Health and status provenance reset when renaming snapshot ids.
- `src/opencode_go_model_optimizer/formatters/table.py` - `format_health`.
- `src/opencode_go_model_optimizer/formatters/select.py` - Health header/cell wiring after Reasoning.
- `src/opencode_go_model_optimizer/formatters/markdown.py` - Health filter echo on the Run Settings Filters line.
- `tests/test_render_issue.py` - `test_models_rows_carry_health`.
- `tests/test_refresh_test_fixtures.py` - `test_rename_snapshot_clears_health`.
- `tests/test_formatters.py` - `test_health_table_column`, `test_render_run_settings_lines_shows_health_filters`, and the shifted column-count expectation for the new table column.

## Decisions Made

- Health keys are bare model ids derived by one helper (`_bare_id`), matching how the status feed stores them, and the row projection normalizes to all seven keys even if stored metadata is partial.
- Stored health entries win over the unknown skeleton key-by-key; only absent keys fall back to provenance/unknown defaults.
- Unknown health renders `?` rather than a yes/no, mirroring the tri-state capability convention.

## Deviations from Plan

None - plan executed exactly as written. The only edit to an existing expectation was the column-count/comment update in `test_format_select_table_explain_multiplier_and_missing_padding`, which the plan's Task 2 step 4 explicitly directs.

## Issues Encountered

- `ruff format --check` flagged `formatters/table.py` after the first Task 2 commit; the file was reformatted, the formatter tests re-run (36 passed), and the Task 2 commit amended to `ca693cf` before any later work depended on it.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Full offline suite: 504 passed, 13 skipped; `ruff check` and `ruff format --check .` clean.
- All health surfaces in Phase 3 are now projected end-to-end; later phases can build on the same explicit-object pattern.

---
*Phase: 03-status-health-end-to-end*
*Completed: 2026-12-21*

## Self-Check: PASSED

- FOUND: scripts/optimizer_issue/common.py
- FOUND: scripts/refresh_test_fixtures.py
- FOUND: src/opencode_go_model_optimizer/formatters/table.py
- FOUND: src/opencode_go_model_optimizer/formatters/select.py
- FOUND: src/opencode_go_model_optimizer/formatters/markdown.py
- FOUND: tests/test_render_issue.py
- FOUND: tests/test_refresh_test_fixtures.py
- FOUND: tests/test_formatters.py
- FOUND: 6a0aa73
- FOUND: ca693cf
- FOUND: ed8a0ee
