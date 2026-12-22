---
phase: 03-status-health-end-to-end
plan: 01
subsystem: ingest
tags: [status-feed, health, httpx, pydantic, provenance, degradation]

# Dependency graph
requires: []
provides:
  - "ingest/status.py: STATUS_URL, StatusSnapshot, parse_status, fetch_status, window_counts"
  - "ModelHealth plus SnapshotMetadata health/status provenance on snapshot v4"
  - "attach_health run-scoped projection and explanations.<tier>.health in select JSON"
affects: [03-status-health-end-to-end, formatters, cli]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 10710
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Best-effort ingest source returning None plus a short error, never raising"
    - "Snapshot-level metadata projected per run through a private attr + property"
    - "Explicit seven-key health projection instead of a null-dropping dump"

key-files:
  created:
    - src/opencode_go_model_optimizer/ingest/status.py
    - tests/fixtures/status.json
  modified:
    - src/opencode_go_model_optimizer/ingest/models.py
    - src/opencode_go_model_optimizer/ingest/snapshot.py
    - src/opencode_go_model_optimizer/cli.py
    - src/opencode_go_model_optimizer/formatters/select.py
    - tests/conftest.py
    - tests/test_ingest.py
    - tests/test_matching_provenance.py

key-decisions:
  - "Health lives at snapshot level in SnapshotMetadata and reaches models only as a run-scoped private attr, so SNAPSHOT_SCHEMA_VERSION stays 4 and diff is untouched"
  - "Only exact ids from the go component breakdown resolve; near matches, base targets and other components stay unknown"
  - "The status request passes no headers and error strings carry only the exception type or HTTP status code, because fetch logs are published"
  - "Window counts are None when a model never appears in history; absent buckets are never counted as operational"

patterns-established:
  - "Best-effort status fetch: strict content type, tolerant wire guards, None on any error"
  - "Seven-key health object emitted for selected and empty tiers with snapshot-level fetched_at fallback"

requirements-completed: [REQ-004]

coverage:
  - id: D1
    description: "Status feed fetched best-effort and stored as snapshot-level health metadata with provenance"
    requirement: REQ-004
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_status_parse_exact_go_id"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_status_snapshot_roundtrip"
        status: pass
    human_judgment: false
  - id: D2
    description: "Health projected into select.json explanations.<tier>.health with all seven keys for every tier"
    requirement: REQ-004
    verification:
      - kind: integration
        ref: "tests/test_ingest.py#test_status_health_reaches_select_explanation"
        status: pass
    human_judgment: false
  - id: D3
    description: "Any status failure degrades to status_source unavailable without blocking the snapshot or changing exit codes, and no credential reaches the status host"
    requirement: REQ-004
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_status_unavailable_degrades"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_status_no_credentials"
        status: pass
      - kind: integration
        ref: "tests/test_ingest.py#test_status_outage_preserves_exit_codes"
        status: pass
    human_judgment: false
  - id: D4
    description: "Tolerant parser completeness: go-only exact-id resolution, verbatim states, guarded speed and window counts"
    requirement: REQ-004
    verification:
      - kind: unit
        ref: "tests/test_ingest.py#test_status_speed_guards"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_status_window_counts"
        status: pass
      - kind: unit
        ref: "tests/test_ingest.py#test_status_epoch_ms_guard"
        status: pass
    human_judgment: false

duration: 8min
completed: 2026-12-21
status: complete
---

# Phase 3 Plan 1: Status / Health End-to-End Summary

**Best-effort OpenCode status ingestion with exact-go-id health metadata on snapshot v4, a run-scoped per-model projection, and an explicit seven-key health object in every select explanation tier**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-21T01:20:17Z
- **Completed:** 2026-12-21T01:28:21Z
- **Tasks:** 3
- **Files modified:** 9

## Accomplishments

- `ingest/status.py` fetches `https://status.opencode.ai/api/status` unauthenticated with a strict `application/json` content type and degrades to `None` plus a short error on 404/HTML, 5xx, timeout, wrong content type or invalid JSON.
- `ModelHealth` and the `health`/`status_source`/`status_fetched_at`/`status_stale` metadata triple are additive on snapshot v4; pre-health payloads load with defaults and health survives save/load.
- Health reaches planned models through `attach_health` as a private run-scoped attr and is published as `explanations.<tier>.health` with all seven keys for selected and empty tiers, while `speed_tps` and every Pareto input stay untouched.
- The parser resolves only exact ids from the `go` breakdown, passes states through verbatim, rejects bool/junk speed values (ttft ms → seconds), and derives 7-day degraded/outage window counts from history with `None` when a model is never observed.

## Task Commits

Each task was committed atomically:

1. **Task 1: Status feed to select explanation (tracer)** - `4a7958b` (feat)
2. **Task 2: Tolerant parser completeness** - `49d6261` (feat)
3. **Task 3: Degradation matrix, credential hygiene and v4 round-trip** - `9985cb2` (test)

**Plan metadata:** see the final docs commit on this branch.

## Files Created/Modified

- `src/opencode_go_model_optimizer/ingest/status.py` - Status feed fetch, tolerant parse, window counts.
- `src/opencode_go_model_optimizer/ingest/models.py` - `ModelHealth`, snapshot status provenance, run-scoped `health` property.
- `src/opencode_go_model_optimizer/ingest/snapshot.py` - Status future, source label, `create_snapshot` kwargs, `attach_health`.
- `src/opencode_go_model_optimizer/cli.py` - Attach health after plan application; snapshot status provenance; pass fetch time to explanations.
- `src/opencode_go_model_optimizer/formatters/select.py` - `_health_object` and the health key in both explanation branches.
- `tests/conftest.py` - `status` stub in `patched_sources`.
- `tests/fixtures/status.json` - Synthetic trimmed status payload with 56 history buckets.
- `tests/test_ingest.py` - Parser, projection, degradation, credential, round-trip and exit-code tests.
- `tests/test_matching_provenance.py` - Exact source set now includes `status`.

## Decisions Made

- Health is stored at snapshot level and projected per run through a private attr, matching the `_request_estimate` precedent; no serialized per-model field, so the snapshot stays v4 and `diff` is untouched.
- Exact bare-id matching against the `go` breakdown only; the service's own state is never interpolated onto models.
- The status fetch is submitted in the existing ThreadPool block and its result is consumed defensively; a status outage only adds a warning.
- Error strings carry the exception type or HTTP status only, and the request passes no headers, because fetch logs are published.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- The tracer commit intentionally left two legacy AA tests needing an explicit `fetch_status` stub and the provenance source-set assertion needing the new `status` key; task 3 repaired both as the plan directed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The health slice is end-to-end on v4 with the offline suite (469 passed, 13 skipped), `ruff check` and `ruff format --check` green.
- Later plans can build the opt-in `--exclude-outage` / `--exclude-degraded` filters, table column and `models.json` projection on this projection.

---
*Phase: 03-status-health-end-to-end*
*Completed: 2026-12-21*

## Self-Check: PASSED
