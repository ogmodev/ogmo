---
phase: 02-capabilities-end-to-end
plan: 02
subsystem: engine + cli + formatters
tags: [capabilities, fail-closed, tri-state, argparse, explanations, merge-precedence]

# Dependency graph
requires:
  - phase: 02-capabilities-end-to-end
    provides: vision capability end-to-end, tri-state model fields, catalogue-authoritative None-fill merge, shared capability_reasons helper
provides:
  - tool_calling and reasoning rows in _CAPABILITY_GATES consumed by _apply_filters and exclusion_reasons
  - --require-vision / --require-tools / --require-reasoning CLI flags echoed in settings
  - explanations.<tier> vision, tool_calling, reasoning and structured_output keys (selected and empty tiers)
  - Regression proof for no-flag behavior, free-pool gating, --prefer bypass and SC4 catalogue precedence
affects: [02-03, 02-04]

# Actuals (#2632) — same estimateTokens scale (chars/4 over the realized diff).
actuals:
  tokens: 4171
  tasks: 3
  commits: 3
plan_head_before: 90f3b618457b92a44dbc9d6f07810ca52fdddca7
plan_head_after: b417e35bc31335ddfab02cf6b7f8a2437e8f63e8

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "One (field, flag, reason) row per capability: gates add data, not filter logic"
    - "JSON-only capability keys projected into both explanation branches (selected and empty tier)"
    - "CLI gate assertions read excluded[].reasons from --explain JSON"

key-files:
  created: []
  modified:
    - src/opencode_go_model_optimizer/engine/criteria.py
    - src/opencode_go_model_optimizer/cli_parser.py
    - src/opencode_go_model_optimizer/cli.py
    - src/opencode_go_model_optimizer/formatters/select.py
    - tests/test_engine.py
    - tests/test_formatters.py
    - tests/test_cli.py
    - tests/test_baseline_golden.py
    - tests/test_ingest.py

key-decisions:
  - "The gate list stays declarative: each capability is one (field, flag, reason) row, so tool_calling/reasoning needed no new filter logic"
  - "structured_output is JSON-only by CONTEXT discretion: published in explanations with no CLI flag and no table column"
  - "CLI tests pass --explain because excluded[] is only emitted in explain mode"

patterns-established:
  - "Capability gate matrix test parametrized over (flag, field, reason) so every gate proves False/None/missing fail and True passes"
  - "Merge-precedence regression uses synthetic inline payloads through the real parse + merge seams"

requirements-completed: [REQ-002, REQ-003]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "All three --require-* gates exclude models whose capability is False, None or missing and pass True, in the paid pool"
    requirement: REQ-003
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_capability_gate_matrix_all_flags"
        status: pass
    human_judgment: false
  - id: D2
    description: "With no require flag set, an all-None-capability model keeps the same tier shape as one without capability data"
    requirement: REQ-003
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_capability_gate_no_flag_excludes_nothing"
        status: pass
    human_judgment: false
  - id: D3
    description: "The free pool applies the same gate with the same named reason, and --prefer cannot bypass a required capability"
    requirement: REQ-003
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_capability_gate_free_pool"
        status: pass
      - kind: unit
        ref: "tests/test_engine.py#test_capability_gate_prefer_cannot_bypass"
        status: pass
    human_judgment: false
  - id: D4
    description: "CLI flags echo in settings and exclude unproven models by name; explanations carry all four capability keys on selected and empty tiers"
    requirement: REQ-003
    verification:
      - kind: integration
        ref: "tests/test_cli.py#test_require_vision_excludes_unproven"
        status: pass
      - kind: integration
        ref: "tests/test_cli.py#test_require_tools_and_reasoning_flags_echo_and_exclude"
        status: pass
      - kind: unit
        ref: "tests/test_formatters.py#test_explain_tiers_capability_keys"
        status: pass
    human_judgment: false
  - id: D5
    description: "structured_output is tri-state from both sources (absent is null, never false; non-bool ignored), merged with catalogue precedence, and JSON-only"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_structured_output_absent_is_null"
        status: pass
      - kind: unit
        ref: "tests/test_formatters.py#test_explain_tiers_structured_output_key"
        status: pass
    human_judgment: false
  - id: D6
    description: "SC4: on a same-field conflict the catalogue value wins for every capability and models.dev only fills unknowns"
    requirement: REQ-002
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_merge_capabilities_catalogue_wins_over_models_dev"
        status: pass
    human_judgment: false

# Metrics
duration: 2min
completed: 2026-12-18
status: complete
---

# Phase 02 Plan 02: Capability Gates and Projections Summary

**All three `--require-*` gates now share one reason helper across the paid and free pools, `structured_output` is locked as JSON-only tri-state, and catalogue-precedence (SC4) is proven on conflicting synthetic sources.**

## Performance

- **Duration:** 2 min
- **Started:** 2026-12-18T23:31:28Z
- **Completed:** 2026-12-18T23:33:54Z
- **Tasks:** 3/3
- **Files modified:** 9 (4 source, 5 test)

## Accomplishments

- `_CAPABILITY_GATES` now carries the `tool_calling`/`--require-tools` and `reasoning`/`--require-reasoning` rows in fixed order, so both `_apply_filters` and `exclusion_reasons` enforce every gate with no duplicated logic.
- `--require-vision`, `--require-tools` and `--require-reasoning` are parsed on the shared filter parent and echoed as `settings.require_*`.
- `explanations.<tier>` publishes `vision`, `tool_calling`, `reasoning` and `structured_output` for selected tiers and None-valued keys for an empty tier; `structured_output` has no flag and no table column.
- Tests prove the full gate matrix, the no-flag baseline, free-pool parity, `--prefer` bypass prevention, CLI echo/exclusion, tri-state `structured_output`, and SC4 catalogue precedence over conflicting models.dev data.
- Full offline suite: 441 passed, 13 skipped. `uv run ruff check` clean.

## Task Commits

Each task was committed atomically:

1. **Task 1: Capability gates, CLI flags and published explanation keys end-to-end** - `e806230` (feat)
2. **Task 2: structured_output ingestion and JSON-only projection** - `2f86c8f` (test)
3. **Task 3: SC4 merge-precedence regression with conflicting sources** - `b417e35` (test)

**Plan metadata:** committed after this summary (docs).

## Files Created/Modified

- `src/opencode_go_model_optimizer/engine/criteria.py` - `require_tools`/`require_reasoning` flags plus two `_CAPABILITY_GATES` rows
- `src/opencode_go_model_optimizer/cli_parser.py` - three `--require-*` flags on the shared filter parent
- `src/opencode_go_model_optimizer/cli.py` - `_criteria_from_args` passes the three flags into `SelectionCriteria`
- `src/opencode_go_model_optimizer/formatters/select.py` - `settings_payload` echoes the flags; `explain_tiers` projects four capability keys into both branches
- `tests/test_engine.py` - gate matrix (parametrized), no-flag baseline, free pool, `--prefer` bypass
- `tests/test_formatters.py` - capability key and structured_output key projections
- `tests/test_cli.py` - `--require-vision` exclusion/baseline and tools+reasoning echo/exclusion
- `tests/test_baseline_golden.py` - `SETTINGS_KEYS` extended with the three require keys
- `tests/test_ingest.py` - structured_output tri-state/merge and SC4 precedence regressions

## Decisions Made

- The gate list stays declarative: each capability is one `(field, flag, reason)` row, so adding `tool_calling`/`reasoning` required no new filter logic.
- `structured_output` is JSON-only by CONTEXT discretion: it is published in explanations, with no CLI flag and no table column.
- CLI gate assertions pass `--explain` because `excluded[]` is only emitted in explain mode.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. `uv run ruff format --check .` still reports only the pre-existing unformatted Markdown code blocks in `.planning/phases/02-capabilities-end-to-end/02-PATTERNS.md` and `02-RESEARCH.md` (not touched by this plan; all code files are formatted).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The full gate matrix and published capability surface are in place; 02-03 can add the `max_output` alias, diff fields and `--explain` table columns on top.
- No blockers.

---
*Phase: 02-capabilities-end-to-end*
*Completed: 2026-12-18*

## Self-Check: PASSED
