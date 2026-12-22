---
phase: 03-status-health-end-to-end
plan: 04
subsystem: testing
tags: [health, non-scoring, invariant, live-contract, diff, docs]

# Dependency graph
requires:
  - "03-01: ModelHealth, SnapshotMetadata.health/status_* and attach_health"
  - "03-02: exclude_outage/exclude_degraded gates and settings keys"
  - "03-03: health on models.json rows, --explain Health column and Run Settings echo"
provides:
  - "tests/test_engine.py::test_health_non_scoring_invariants (health permutation vs sentinel)"
  - "tests/test_diff.py::test_diff_ignores_health_only_changes (health-only diff is empty)"
  - "tests/live/test_contract.py::test_status_feed_is_json plus churn-proof status provenance"
  - "docs/reference/cli.md and docs/reference/outputs.md health sections"
affects: [03-status-health-end-to-end, docs-site]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 4155
  tasks: 3
  commits: 3
plan_head_before: 17ca763dbdcf424c42ee7c85c0743c5061339516
plan_head_after: c74ab2e8f8cf11b70d17307b1f546aea60397105

tech-stack:
  added: []
  patterns:
    - "Non-scoring invariant: compare every ranking output under health permutation against a sentinel observed speed"
    - "Live upstream contract: structure-only assertions, skip on 5xx, warn on id skew, never hardcode upstream values"

key-files:
  created: []
  modified:
    - tests/test_engine.py
    - tests/test_diff.py
    - tests/live/test_contract.py
    - docs/reference/cli.md
    - docs/reference/outputs.md

key-decisions:
  - "The non-scoring invariant is proven on the renamed live fixture by comparing tier primary/candidates and per-id rank/BPE/quality/speed_tps across no health, full-outage health and sparse health, with observed_tps=9999.0 as a contamination sentinel"
  - "The live status contract asserts reachability, JSON content type and the components list type only; a 5xx skips, go/catalogue id skew warns, and no upstream id, state or count is hardcoded"
  - "Status provenance is asserted for URL/key shape only and only when a response was recorded, because _SourceRecorder records responses and a transport failure must not fail the live job"

requirements-completed: [REQ-004, REQ-005]

coverage:
  - id: D1
    description: "Health permutation/removal reproduces tier picks, candidates, rank, BPE, effective quality and speed_tps, and a health-only snapshot change produces no diff and no capability entries"
    requirement: REQ-004
    verification:
      - kind: unit
        ref: "tests/test_engine.py#test_health_non_scoring_invariants"
        status: pass
      - kind: integration
        ref: "tests/test_diff.py#test_diff_ignores_health_only_changes"
        status: pass
    human_judgment: false
  - id: D2
    description: "The live status contract is collected and skipped offline, never failing without OCGO_LIVE"
    requirement: REQ-004
    verification:
      - kind: integration
        ref: "uv run pytest tests/live -m live -k status -q (1 skipped offline)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The live status contract against the real upstream feed (opt-in with OCGO_LIVE=1)"
    requirement: REQ-004
    verification:
      - kind: integration
        ref: "tests/live/test_contract.py#test_status_feed_is_json"
        status: unknown
    human_judgment: true
    rationale: "Requires OCGO_LIVE=1 and network access to the unversioned upstream feed; only the offline skip behavior could run here."
  - id: D4
    description: "Reference docs describe both health flags, the fail-open rule, the seven-key health object, settings keys, snapshot status provenance and the models.json health key"
    requirement: REQ-005
    verification:
      - kind: other
        ref: "uv run pytest -q && uv run ruff check && uv run ruff format --check ."
        status: pass
    human_judgment: true
    rationale: "Doc-to-payload correspondence is a reading judgment; the gate proves only that the suite, lint and format stay green."

duration: 4min
completed: 2026-12-21
status: complete
---

# Phase 3 Plan 4: Non-Scoring Invariants, Live Contract and Health Docs Summary

**Health proven orthogonal by permutation and diff invisibility, an opt-in structural status contract that can never go red on upstream churn, matching reference docs, and a green full phase gate (506 passed, 14 skipped)**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-21T01:43:47Z
- **Completed:** 2026-12-21T01:47:58Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- `test_health_non_scoring_invariants` loads the renamed live fixture and proves that full-outage health and sparse health leave `select_tiers` primary/candidates, `rank_catalog` rank/BPE/effective_quality/speed_tps and `explain_tiers` speed_tps byte-identical; a `9999.0` sentinel observed speed can never leak into `speed_tps`.
- `test_diff_ignores_health_only_changes` builds two snapshots with identical models but different health metadata, `status_source`, `status_fetched_at` and `status_stale`: the diff is empty, has no capability entries and renders no `health` key, while both metadata states survive the v4 save/load round-trip.
- `test_status_feed_is_json` (live-marked, so skipped offline) GETs `STATUS_URL` through `client_scope`, skips on 5xx, asserts 200 plus `application/json`, asserts `components` is a list, and warns rather than fails when the go breakdown and catalogue share no ids.
- `test_source_provenance_is_recorded` now asserts the `status` source for URL shape and integer status only, and only when a response was recorded, so upstream status weather cannot fail the live job.
- `docs/reference/cli.md` documents both flags, the fail-open-but-labelled rule and the Health column; `docs/reference/outputs.md` documents the settings keys, the seven-key health object, the snapshot status provenance, the models.json health key, and that `schema_version` stays 1 with the snapshot at v4.

## Task Commits

Each task was committed atomically:

1. **Task 1: Non-scoring invariant and diff invisibility (tracer)** - `dad6aad` (test)
2. **Task 2: Opt-in live structural contract for the status feed** - `44446c4` (test)
3. **Task 3: Reference docs for health and filters, then the full phase gate** - `c74ab2e` (docs)

**Plan metadata:** see the final docs commit on this branch.

## Files Created/Modified

- `tests/test_engine.py` - `test_health_non_scoring_invariants` plus the `explain_tiers` import.
- `tests/test_diff.py` - `test_diff_ignores_health_only_changes` plus `ModelHealth`/`SnapshotMetadata` imports.
- `tests/live/test_contract.py` - `test_status_feed_is_json`; provenance test scoped away from status weather.
- `docs/reference/cli.md` - Health filter rows, fail-open rule, Health column mention.
- `docs/reference/outputs.md` - Settings keys, health object, snapshot provenance, models.json health, schema stability note.

## Decisions Made

- The invariant test compares tuples per model id rather than whole model dumps, because `rank_catalog` annotates rank/tier and a dump comparison would measure those annotations instead of the non-scoring property.
- The live contract deliberately has no value assertions: it warns on go/catalogue skew so upstream rotation is visible in the log without turning the scheduled job red.
- The `status` provenance entry is shape-checked only when present, matching `_SourceRecorder`'s response-only recording (a timeout or DNS failure leaves no entry).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 3 is complete: the full offline suite is 506 passed, 14 skipped, and `ruff check` / `ruff format --check .` are clean.
- The live status contract is available to the scheduled workflow via `OCGO_LIVE=1 uv run pytest tests/live -m live -k status`.
- Phase 4 (token profiles and headroom) can build on the unchanged Pareto-only ranking and the additive `schema_version: 1` contract.

---
*Phase: 03-status-health-end-to-end*
*Completed: 2026-12-21*

## Self-Check: PASSED

- FOUND: tests/test_engine.py
- FOUND: tests/test_diff.py
- FOUND: tests/live/test_contract.py
- FOUND: docs/reference/cli.md
- FOUND: docs/reference/outputs.md
- FOUND: dad6aad
- FOUND: 44446c4
- FOUND: c74ab2e
