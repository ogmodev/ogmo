---
phase: 02-capabilities-end-to-end
plan: 04
subsystem: docs
tags: [documentation, capabilities, fail-closed, max-output-alias, models-json, diff, phase-gate]

# Dependency graph
requires:
  - phase: 02-capabilities-end-to-end
    provides: tri-state capability fields, fail-closed gates, explanation keys, models.json projection, diff capability fields and --explain columns from 02-01 through 02-03
provides:
  - docs/reference/cli.md rows for --require-vision/--require-tools/--require-reasoning with fail-closed semantics
  - docs/reference/outputs.md settings require_* keys, explanation capability keys plus the max_output alias, models.json row keys and diff capability fields
  - Final phase gate evidence (offline suite, ruff lint) and a deferred-items record for the pre-existing format finding
affects: [03-status-health-end-to-end]

# Actuals (#2632) — same estimateTokens scale (chars/4 over the realized diff).
actuals:
  tokens: 1556
  tasks: 1
  commits: 1
plan_head_before: 91b72081bf3c7f1c123798e35147332777fe38e5
plan_head_after: 3ec543d73696abc2d12dd1662685adda17b27941

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Reference docs name every published JSON key, verified by grep token checks"
    - "Pre-existing out-of-scope lint findings are logged to deferred-items.md, never fixed in a docs plan"

key-files:
  created:
    - .planning/phases/02-capabilities-end-to-end/deferred-items.md
  modified:
    - docs/reference/cli.md
    - docs/reference/outputs.md

key-decisions:
  - "Capability gate rows state the tri-state contract explicitly: only a published true proves the capability, so false/null/missing fails closed"
  - "max_output is documented as a formatter alias of limit.output, never as a stored field"
  - "models.json documentation lists the actual row keys (model_id, name, status, tiers, aa_ranking, rank, reason, four capabilities, max_output)"
  - "The pre-existing ruff-format failures in planning Markdown stay deferred, consistent with 02-01 through 02-03, instead of being fixed out of scope"

patterns-established:
  - "Documentation gate checks assert every published key token is present in the reference pages"

requirements-completed: [REQ-002, REQ-003]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "cli.md documents --require-vision, --require-tools and --require-reasoning with fail-closed semantics and the no-flag baseline"
    requirement: REQ-003
    verification:
      - kind: other
        ref: "grep -q -- '--require-vision' docs/reference/cli.md"
        status: pass
    human_judgment: false
  - id: D2
    description: "outputs.md documents the settings require_vision/require_tools/require_reasoning keys"
    requirement: REQ-003
    verification:
      - kind: other
        ref: "grep -q 'require_vision' docs/reference/outputs.md"
        status: pass
    human_judgment: false
  - id: D3
    description: "outputs.md documents the explanation capability keys (vision, tool_calling, reasoning, structured_output) and max_output as the limit.output alias"
    requirement: REQ-002
    verification:
      - kind: other
        ref: "grep -Eq 'max_output([^_]|$)' docs/reference/outputs.md"
        status: pass
      - kind: other
        ref: "grep -q 'structured_output' docs/reference/outputs.md"
        status: pass
    human_judgment: false
  - id: D4
    description: "outputs.md lists the models.json row keys and the four diff capability field names"
    requirement: REQ-002
    verification:
      - kind: other
        ref: "grep -q 'capability_changes' docs/reference/outputs.md"
        status: pass
    human_judgment: false
  - id: D5
    description: "Full offline suite and ruff lint are green"
    verification:
      - kind: integration
        ref: "uv run pytest -q (447 passed, 13 skipped)"
        status: pass
      - kind: other
        ref: "uv run ruff check (All checks passed)"
        status: pass
    human_judgment: false
  - id: D6
    description: "uv run ruff format --check . is green"
    verification:
      - kind: other
        ref: "uv run ruff format --check . (exits 1 on pre-existing .planning Markdown)"
        status: fail
    human_judgment: true
    rationale: "The only failures are pre-existing unformatted code fences in 02-PATTERNS.md and 02-RESEARCH.md, untouched by this plan; fixing them is an out-of-scope change to planning artifacts that a human should decide on."

# Metrics
duration: 2min
completed: 2026-12-18
status: complete
---

# Phase 02 Plan 04: Capability Contract Documentation and Phase Gate Summary

**The capability contract is now documented end to end: fail-closed `--require-*` flags in the CLI reference, and every published settings, explanation, models.json and diff key in the JSON reference, with the offline suite and ruff lint green.**

## Performance

- **Duration:** 2 min
- **Started:** 2026-12-18T23:42:49Z
- **Completed:** 2026-12-18T23:43:59Z
- **Tasks:** 1/1
- **Files modified:** 2 docs (plus a deferred-items record)

## Accomplishments

- `docs/reference/cli.md` gained `--require-vision`, `--require-tools` and `--require-reasoning` rows and a paragraph stating that capability gates fail closed on `false`, `null` or missing values while no flag excludes nothing for capability.
- `docs/reference/outputs.md` now documents `settings.require_*`, the explanation keys `vision`/`tool_calling`/`reasoning`/`structured_output` (tri-state, `null` = not published upstream), `max_output` as the `limit.output` formatter alias, the full `models.json` row key set, and the four capability names inside `diff.capability_changes`.
- The `--explain` select table description now matches the shipped `Vision`/`Tools`/`Reasoning` columns.
- Phase gate: `uv run pytest -q` → 447 passed, 13 skipped; `uv run ruff check` → clean; `tests/test_baseline_golden.py` → 3 passed.

## Task Commits

Each task was committed atomically:

1. **Task 1: Document the capability contract and run the phase gate** - `3ec543d` (docs)

**Plan metadata:** committed after this summary (docs).

## Files Created/Modified

- `docs/reference/cli.md` - three capability gate rows plus the fail-closed capability paragraph
- `docs/reference/outputs.md` - settings keys, explanation keys and `max_output` alias, models.json row keys, diff capability fields, explain table columns, settings example
- `.planning/phases/02-capabilities-end-to-end/deferred-items.md` - records the pre-existing ruff-format finding

## Decisions Made

- The gate rows spell out the tri-state rule (only a published `true` proves a capability) instead of just naming the flag, because `null` and missing must behave like `false`.
- `max_output` is described as a formatter alias over `limit.output` with no stored twin, matching the shipped projection.
- The `models.json` artifact row lists the actual keys rather than a vague "status and AA-ranking flag", so consumers can rely on the documented shape.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Corrected the `--explain` table column list**
- **Found during:** Task 1 (documentation pass)
- **Issue:** The `table` section of `outputs.md` still listed only `IQ`, `BPE`, `Burn %`, `Turn Cost` and `Price x`, omitting the `Vision`, `Tools` and `Reasoning` columns shipped in 02-03.
- **Fix:** Added the three capability columns to the documented `--explain` column list.
- **Files modified:** `docs/reference/outputs.md`
- **Verification:** Matches `_select_table_headers` in `formatters/select.py`.
- **Committed in:** `3ec543d`

---

**Total deviations:** 1 auto-fixed (1 missing critical documentation)
**Impact on plan:** Keeps the reference accurate about the table output; no scope creep beyond the capability contract this plan documents.

## Issues Encountered

- `uv run ruff format --check .` exits 1 on two pre-existing planning Markdown files (`02-PATTERNS.md`, `02-RESEARCH.md`) whose Python code fences are unformatted. They predate this plan and are untouched by it, so they were recorded in `deferred-items.md` rather than fixed, consistent with 02-01 through 02-03. Every code file is formatted.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 2 is complete: capabilities flow from ingest through gates, projections, human surfaces and reference docs.
- One open decision for a human: format the two planning Markdown files or exclude `.planning` from `ruff format`, so the format gate can go fully green.
- No blockers for Phase 3.

---
*Phase: 02-capabilities-end-to-end*
*Completed: 2026-12-18*

## Self-Check: PASSED
