---
phase: 03-status-health-end-to-end
plan: 02
subsystem: engine
tags: [health, filters, fail-open, cli, settings, gate-errors]

# Dependency graph
requires:
  - "03-01: ModelHealth, SnapshotMetadata.health/status_*, NormalizedModel.health projection, attach_health"
provides:
  - "SelectionCriteria.exclude_outage/.exclude_degraded plus _HEALTH_GATES, health_reasons, active_health_gates"
  - "Known-bad health gated pre-Pareto in both filter paths (tiers._apply_filters, criteria.exclusion_reasons)"
  - "--exclude-outage/--exclude-degraded CLI flags on the shared filter parent and flat settings echo"
  - "Generalized empty-pool gate error and health-aware --prefer warnings"
affects: [03-status-health-end-to-end, formatters, cli]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 4581
  tasks: 3
  commits: 3
plan_head_before: 91bf852ee303e6c150d48f61e7d3c004957e7b97
plan_head_after: b1cc26a964f76a49ee0bf7267ee8972b768a09aa

tech-stack:
  added: []
  patterns:
    - "Fail-open-but-labelled gate: one declarative (flag, states, label) table and one reason helper consumed by both filter paths"
    - "Empty-pool gate error names every active filter gate before blaming Artificial Analysis"

key-files:
  created: []
  modified:
    - src/opencode_go_model_optimizer/engine/criteria.py
    - src/opencode_go_model_optimizer/engine/tiers.py
    - src/opencode_go_model_optimizer/cli_parser.py
    - src/opencode_go_model_optimizer/cli.py
    - src/opencode_go_model_optimizer/formatters/select.py
    - tests/test_engine.py
    - tests/test_cli.py
    - tests/test_baseline_golden.py

key-decisions:
  - "Health gates share one _HEALTH_GATES table and health_reasons helper with both filter paths; only known-bad exact states match, so unknown health can never empty a tier"
  - "exclude_degraded also excludes outage, and _HEALTH_GATES order (outage then degraded) is the reason order when both flags are set"
  - "The empty-pool CapabilityGateError names capability then health gates, keeping a health-caused empty pool at exit 1 instead of a transient AA exit 4"
  - "--prefer reason precedence extends to privacy -> capability -> health -> not found, so a health-excluded pin warns instead of vanishing"

requirements-completed: [REQ-005]

coverage:
  - id: D1
    description: "--exclude-outage flows CLI -> criteria -> both filter paths with a named reason, settings echo, and unknown health passing"
    requirement: REQ-005
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_health_gate_outage_reason"
        status: pass
      - kind: integration
        ref: "tests/test_cli.py#test_exclude_health_outage_flag_end_to_end"
        status: pass
    human_judgment: false
  - id: D2
    description: "Reason matrix across six health states and four flag combinations, including both-flag ordering"
    requirement: REQ-005
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_health_gate_reason_matrix"
        status: pass
    human_judgment: false
  - id: D3
    description: "Fail-open: empty health map and unavailable status leave selection identical under both flags"
    requirement: REQ-005
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_health_gate_empty_health_map_passes"
        status: pass
      - kind: integration
        ref: "tests/test_cli.py#test_cli_status_unavailable_selection"
        status: pass
    human_judgment: false
  - id: D4
    description: "Free pool shares the gate and --prefer cannot bypass it"
    requirement: REQ-005
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_health_free_pool_gate"
        status: pass
      - kind: integration
        ref: "tests/test_cli.py#test_health_prefer_cannot_bypass"
        status: pass
    human_judgment: false
  - id: D5
    description: "A health-emptied pool exits 1 naming the gate, never exit 4 with an AA-missing message"
    requirement: REQ-005
    verification:
      - kind: integration
        ref: "tests/test_cli.py#test_cli_exclude_health_gate_empty_pool_is_not_transient_aa"
        status: pass
    human_judgment: false

duration: 3min
completed: 2026-12-21
status: complete
---

# Phase 3 Plan 2: Health Filters End-to-End Summary

**Opt-in `--exclude-outage` / `--exclude-degraded` gates sharing one fail-open reason helper across both filter paths, with named reasons, flat settings echo, prefer warnings and honest empty-pool errors**

## Performance

- **Duration:** 3 min (measured across the three task commits)
- **Completed:** 2026-12-21T01:34:12Z
- **Tasks:** 3
- **Files modified:** 8

## Accomplishments

- `_HEALTH_GATES` + `health_reasons` + `active_health_gates` mirror the Phase 2 capability gate: one declarative table, one helper, consumed by `_apply_filters` and `exclusion_reasons` before the free-tier early return and before Pareto.
- `--exclude-outage` excludes only `outage`; `--exclude-degraded` excludes `degraded` and `outage`; `operational`, any unrecognized state, `unknown`, no health entry and an empty health map all pass every flag combination.
- Both flags are echoed flat in `settings_payload` and wired from the shared `filt` parent into `SelectionCriteria`; a health-excluded model records `health state {state} (--exclude-{flag})` in `excluded[].reasons`.
- The empty-pool `CapabilityGateError` now names every active gate (capability then health), so a health-emptied pool exits `1` and never masquerades as a transient Artificial Analysis failure (exit `4`).
- `_preferred_issues` resolves health-excluded pins with `excluded by health filters` after privacy and capability, and the baseline golden settings key set gains both keys in the same change.

## Task Commits

Each task was committed atomically:

1. **Task 1: --exclude-outage end-to-end (tracer)** - `a422ad7` (feat)
2. **Task 2: --exclude-degraded + reason matrix** - `c0aed48` (feat)
3. **Task 3: Free-pool/prefer/gate-error/unavailable equivalence** - `b1cc26a` (feat)

## Files Created/Modified

- `src/opencode_go_model_optimizer/engine/criteria.py` - Two health fields, `_HEALTH_GATES`, `health_reasons`, `active_health_gates`, health clause in `exclusion_reasons`.
- `src/opencode_go_model_optimizer/engine/tiers.py` - Health clause in `_apply_filters`; generalized gate error in `_rank_paid_tiers`.
- `src/opencode_go_model_optimizer/cli_parser.py` - `--exclude-outage` / `--exclude-degraded` on the shared filter parent.
- `src/opencode_go_model_optimizer/cli.py` - Criteria wiring and the `health_excluded` prefer branch.
- `src/opencode_go_model_optimizer/formatters/select.py` - Flat `exclude_outage` / `exclude_degraded` settings keys.
- `tests/test_engine.py` - Tracer reason test, parametrized reason matrix, empty-map fail-open, free-pool parity.
- `tests/test_cli.py` - Outage flag end-to-end, prefer cannot bypass, non-transient gate error, unavailable-status equivalence.
- `tests/test_baseline_golden.py` - `SETTINGS_KEYS` gains both health keys.

## Decisions Made

- Only exact known-bad states match a gate; the state is never coerced, so unknown, missing or unparseable health always passes.
- `exclude_degraded` covers `outage` too, and the `_HEALTH_GATES` tuple order is the published reason order when both flags match.
- The gate-error class stays `CapabilityGateError` (a `ValueError`, exit 1) but the message names all active gates, since the classification is "filter outcome, not AA".

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- The golden settings key lock intentionally fails between Task 1 and Task 3 (the plan schedules the `SETTINGS_KEYS` update in Task 3); the final tree is green.
- `state.update-progress` declined (no-op): ROADMAP.md has no milestone headings while STATE.md names milestone `v0.2`, so the phase scope is UNSCOPED. Pre-existing structural mismatch, unrelated to this plan; the Progress field was left unchanged and plan counters advanced normally.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Full offline suite: 500 passed, 13 skipped; `ruff check` and `ruff format --check` clean.
- 03-03 can project health into `models.json` and the `--explain` table on top of the same helper.

---
*Phase: 03-status-health-end-to-end*
*Completed: 2026-12-21*

## Self-Check: PASSED

- FOUND: src/opencode_go_model_optimizer/engine/criteria.py
- FOUND: src/opencode_go_model_optimizer/engine/tiers.py
- FOUND: src/opencode_go_model_optimizer/cli_parser.py
- FOUND: src/opencode_go_model_optimizer/cli.py
- FOUND: src/opencode_go_model_optimizer/formatters/select.py
- FOUND: tests/test_engine.py
- FOUND: tests/test_cli.py
- FOUND: tests/test_baseline_golden.py
- FOUND: a422ad7
- FOUND: c0aed48
- FOUND: b1cc26a
