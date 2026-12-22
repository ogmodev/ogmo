---
phase: 02-capabilities-end-to-end
plan: 03
subsystem: formatters + engine diff + cli + scripts
tags: [capabilities, max-output-alias, tri-state, diff, explain-table, prefer-warning, null-preservation]

# Dependency graph
requires:
  - phase: 02-capabilities-end-to-end
    provides: tri-state capability fields, shared capability_reasons gate, explanation capability keys, v4 snapshot compatibility
provides:
  - explanations.<tier>.max_output aliased from limit.output (selected and empty tiers)
  - models.json rows with vision, tool_calling, reasoning, structured_output and max_output, nulls preserved
  - diff capability_changes for vision, tool_calling, reasoning and structured_output across the milestone boundary
  - format_capability tri-state cell renderer and Vision/Tools/Reasoning --explain columns
  - capability-excluded --prefer warning reason
affects: [02-04]

# Actuals (#2632) — same estimateTokens scale (chars/4 over the realized diff).
actuals:
  tokens: 4228
  tasks: 2
  commits: 2
plan_head_before: abe96f02998cf495d4869f388cf609c9a0202f85
plan_head_after: 6db121f37b61d18004758d05b516f70dacac9663

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "max_output is a formatter alias of limit.output; no stored twin on NormalizedModel"
    - "Per-field capability fallback snapshot -> rank -> explanation, because rank.json uses exclude_none"
    - "Tri-state cell helper: unknown renders '?', never 'no'"
    - "Prefer-warning reason precedence: privacy -> capability -> not found"

key-files:
  created: []
  modified:
    - src/opencode_go_model_optimizer/formatters/select.py
    - scripts/optimizer_issue/common.py
    - src/opencode_go_model_optimizer/engine/diff.py
    - src/opencode_go_model_optimizer/formatters/table.py
    - src/opencode_go_model_optimizer/cli.py
    - tests/test_formatters.py
    - tests/test_render_issue.py
    - tests/test_diff.py
    - tests/test_cli.py

key-decisions:
  - "max_output stays a formatter alias: explain_tiers emits it from limit.output and a test asserts it is not a NormalizedModel field"
  - "_capability_row takes the first non-None value per field across snapshot, rank, explanation so a null dropped by rank.json's exclude_none dump survives"
  - "Capability columns sit after Turn Cost and before Price x; the existing explain-width assertion was updated from 11 to 14 columns"
  - "--prefer reason precedence is privacy first, then capability, then not found"
  - "diff reuses the generic _diff_fields loop: only CAPABILITY_FIELDS and _capabilities changed"

patterns-established:
  - "Explicit projection for every published consumer surface, tested against a source that omits nulls"
  - "Tri-state rendering helper shared by table cells so unknown is visibly distinct from false"

requirements-completed: [REQ-002, REQ-003]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Every explanations.<tier> carries vision, tool_calling, reasoning, structured_output and max_output; max_output equals limit.output and the empty tier is all-None"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_formatters.py#test_explain_tiers_max_output_alias"
        status: pass
      - kind: unit
        ref: "tests/test_formatters.py#test_explain_tiers_all_tiers_have_keys"
        status: pass
    human_judgment: false
  - id: D2
    description: "models.json rows always carry the four capability keys plus max_output, preserving an explicit null even when the rank row omitted it"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_render_issue.py#test_models_rows_carry_capabilities"
        status: pass
    human_judgment: false
  - id: D3
    description: "diff across the milestone boundary reports (null, true/false) capability transitions from a pre-capability v4 snapshot with no version rejection"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_diff.py#test_diff_reports_capability_change_across_milestone_boundary"
        status: pass
    human_judgment: false
  - id: D4
    description: "--explain table shows Vision/Tools/Reasoning columns where unknown is '?' and false is 'no'"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_formatters.py#test_select_table_capability_columns"
        status: pass
    human_judgment: false
  - id: D5
    description: "A capability-excluded --prefer pin warns with the capability cause, never 'not found'"
    requirement: REQ-003
    verification:
      - kind: integration
        ref: "tests/test_cli.py#test_prefer_capability_excluded_warns_named_reason"
        status: pass
    human_judgment: false

# Metrics
duration: 5min
completed: 2026-12-18
status: complete
---

# Phase 02 Plan 03: Capability Projections and Human Surfaces Summary

**Capabilities now reach every consumer surface: explanations carry max_output aliased from limit.output, models.json rows preserve nulls that rank.json drops, diff reports cross-boundary capability transitions, and the --explain table and --prefer warning speak the same tri-state contract.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-18T23:35:40Z
- **Completed:** 2026-12-18T23:40:17Z
- **Tasks:** 2/2
- **Files modified:** 9 (5 source, 4 test)

## Accomplishments

- `explain_tiers` publishes `max_output: m.limit.output` on selected tiers and `None` on an empty tier; a test asserts `max_output` is not a `NormalizedModel` field, so `limit.output` stays the single anchor.
- `scripts/optimizer_issue/common.py` gained `_CAPABILITY_KEYS` and `_capability_row`, which projects each capability per field across snapshot → rank → explanation and always emits the key; `build_models_rows` rows now survive `rank.json`'s `exclude_none` dump.
- `CAPABILITY_FIELDS`/`_capabilities` include the four capability booleans, so diff reports `(None, True)`/`(None, False)` across the milestone boundary; a test loads a genuine pre-capability v4 payload and proves no version rejection.
- `format_capability` renders `yes`/`no`/`?`, and the `--explain` select table gained Vision/Tools/Reasoning columns after Turn Cost.
- `--prefer` warnings now name `excluded by capability filters` (privacy first), with a CLI test asserting the pin is ignored and the capable model is selected.
- Full offline suite: 447 passed, 13 skipped. `uv run ruff check` clean; `uv run ruff format --check` clean except the two pre-existing unformatted planning Markdown files.

## Task Commits

Each task was committed atomically:

1. **Task 1: Complete explanations and null-preserving models.json projection** - `8f54ba0` (feat)
2. **Task 2: Diff capability fields, tri-state table columns and accurate --prefer warning** - `6db121f` (feat)

**Plan metadata:** committed after this summary (docs).

## Files Created/Modified

- `src/opencode_go_model_optimizer/formatters/select.py` - max_output alias in both explanation branches; Vision/Tools/Reasoning headers and cells
- `scripts/optimizer_issue/common.py` - `_CAPABILITY_KEYS`, `_capability_row`, and the per-field row projection in `build_models_rows`
- `src/opencode_go_model_optimizer/engine/diff.py` - four capability entries in `CAPABILITY_FIELDS` and `_capabilities`
- `src/opencode_go_model_optimizer/formatters/table.py` - `format_capability`
- `src/opencode_go_model_optimizer/cli.py` - capability-excluded set and reason precedence in `_preferred_issues`
- `tests/test_formatters.py` - alias, full key set, tri-state column tests; explain width 11 → 14 columns
- `tests/test_render_issue.py` - models.json row capability/null/max_output test
- `tests/test_diff.py` - cross-boundary capability diff test over a pre-capability v4 payload
- `tests/test_cli.py` - capability-excluded --prefer warning test

## Decisions Made

- `max_output` stays a pure formatter alias: `explain_tiers` emits it from `limit.output` and the test asserts there is no stored twin.
- `_capability_row` is per-field with snapshot → rank → explanation order, because `rank.json` is produced with `exclude_none=True`; the existing whole-row `aa` choice is untouched.
- Capability columns go after Turn Cost and before Price x; the pre-existing table-width assertion was updated to the planned 14-column shape.
- `--prefer` reason precedence is privacy first, then capability, then not found.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- `test_format_select_table_explain_multiplier_and_missing_padding` asserted the old 11-column explain width; updated to 14 columns as the direct consequence of the planned column addition.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All capability projections and human surfaces are in place; 02-04 can document them and run the phase gate.
- No blockers.

---
*Phase: 02-capabilities-end-to-end*
*Completed: 2026-12-18*

## Self-Check: PASSED
