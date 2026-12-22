---
phase: 06-frozen-v1-schemas
plan: 02
subsystem: testing
tags: [pydantic, json-schema, pytest, contract-tests, subprocess]

# Dependency graph
requires:
  - plan: 06-01
    provides: "scripts/published_schemas.py contract models + --validate-dir, and the committed v1 schemas under docs/schemas/v1/"
provides:
  - "tests/test_published_schemas.py: v0.2-rich, empty and failed payload matrix for select/models/free-matrix"
  - "tests/test_published_schemas.py: broken-payload subprocess test asserting exit 1 (never the AA-transient 4), filename attribution and no payload echo"
  - "tests/test_published_schemas.py: PRE_V0_2_* key-set constants and the superset lock with schema_version == 1"
affects: [06-03]

# Actuals (#2632) - same estimateTokens scale as the plan estimate (chars/4 of the realized diff).
actuals:
  tokens: 3558
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []  # no new dependency; the tests reuse pydantic, pytest and the existing emitters
  patterns:
    - "Emitter-first payload matrix: every payload comes from the real CLI/builders, never a hand-written dict"
    - "Tri-state capability rotation across the explanation target models so each field sees True, False and None"
    - "Subprocess validator test: exit-code classification, filename attribution and no payload echo in one assertion block"

key-files:
  created: []
  modified:
    - tests/test_published_schemas.py

key-decisions:
  - "The rich select runs the all-plan envelope (no --plan go): the literal command emits a PlanPayload without plans/schema_version, while the task requires SelectPayload and plans.* coverage"
  - "Health metadata is keyed by bare model id on every explanation target, and the test asserts state == 'operational' (not 'unknown') for exactly those models"
  - "The zero-model free-matrix goes through the builder's failure branches and must yield four rows with model_id and all four ZDR fields null"
  - "The broken-payload test runs the validator as a subprocess and asserts returncode == 1 and != 4, the filename in stderr, and a payload model id absent from stderr"
  - "The pre-v0.2 lock is set inclusion only (never equality on an 'unlimited'-bearing numeric field), with explanation/privacy compared as unions across tiers"
  - "PRE_V0_2_* sets are frozen constants with the origin commit (a01a720) and fixture named in a comment, so CI never checks out old code"

requirements-completed: [REQ-007]

coverage:
  - id: D1
    description: "v0.2-rich select, models and free-matrix payloads validate (capabilities true/false/null, ZDR privacy, health metadata)"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_rich_payloads_validate"
        status: pass
    human_judgment: false
  - id: D2
    description: "Empty shapes validate: four all-null free-matrix rows and the 8-key empty-tier explanation"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_empty_shapes_validate"
        status: pass
    human_judgment: false
  - id: D3
    description: "A broken payload exits 1, never the AA-transient 4, names its file and never echoes payload content"
    requirement: REQ-007
    verification:
      - kind: integration
        ref: "tests/test_published_schemas.py#test_broken_payload_exits_1"
        status: pass
    human_judgment: false
  - id: D4
    description: "The recorded v0.1 key surface remains a subset of today's payloads and schema_version stays 1"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_pre_v0_2_keys_are_subsets"
        status: pass
    human_judgment: false

# Metrics
duration: 3min
completed: 2026-12-22
status: complete
plan_head_before: ac96d223f810ff3daee697bf964de3e5883b4dff
plan_head_after: 12efa3f195673968b996b08bc2e13d0ea3681313
---

# Phase 6 Plan 2: Frozen v1 Schemas Summary

**Payload matrix, broken-payload exit-code lock and the pre-v0.2 key-set superset guard as executable evidence for the frozen v1 schemas**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-22T14:33:41Z
- **Completed:** 2026-12-22T14:36:15Z
- **Tasks:** 3
- **Files modified:** 1

## Accomplishments
- A v0.2-rich snapshot is built from the frozen fixture by mutating exactly the models the baseline explanations pick: every capability field sees `True`, `False` and `None`, the free pick gets non-null ZDR privacy, an unpicked model gets `privacy=None`, and every target gets operational health metadata. Real `select`, `rank`/`build_models_rows` and `build_free_matrix` output from it validates against all three v1 schema models.
- The empty/failed shapes are proven: a zero-model snapshot yields four free-matrix rows whose `model_id` and four ZDR fields are all null, and a `--require-zdr` publish select validates with an explanation carrying exactly the eight always keys.
- The validator is proven to be a real failure signal: one valid site directory exits `0`; removing `plans` / `health` / `zdr_eligible` per artifact exits `1` (asserted `!= 4`), names the broken filename and never echoes a payload model id.
- Success criterion 3 is executable: the v0.1 key sets captured from `a01a720` are frozen as `PRE_V0_2_*` constants and asserted as subsets of today's root, plan, profile, explanation, privacy, snapshot, settings, models-row and free-matrix-row outputs, with `schema_version == 1` pinned.

## Task Commits

Each task was committed atomically:

1. **Task 1: v0.2-rich, empty and failed payload matrix** - `545f3e1` (test)
2. **Task 2: Broken payload exits 1, never 4** - `ae36c09` (test)
3. **Task 3: Pre-v0.2 key-set superset lock and schema_version freeze** - `12efa3f` (test)

**Plan metadata:** `docs(06-02): complete ...` (final commit)

## Files Created/Modified
- `tests/test_published_schemas.py` - added the rich/empty payload matrix, the broken-payload subprocess test and the `PRE_V0_2_*` superset lock; the existing empty-tier test now shares the `_ALWAYS_EXPLANATION_KEYS` constant.

## Decisions Made
- The rich select is emitted without `--plan go`, because that flag produces a single-plan payload with no `plans` map or `schema_version`; the task's `SelectPayload.model_validate` and `plans.*` coverage both require the all-plan envelope.
- Capability values rotate `(True, False, None)` per field across the four explanation target models, so every field is exercised with all three states rather than one model owning one state.
- `build_models_rows` is imported lazily through the existing `load_script("render_optimizer_issue", ...)` pattern so `scripts/` is on `sys.path`.
- The pre-v0.2 assertions use `set(...) >= PRE_V0_2_*` (ruff's preferred order) which is the same inclusion check, and only compare unions for conditional explanation/privacy shapes.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Rich select command emitted a PlanPayload, not the SelectPayload the task requires**
- **Found during:** Task 1 (v0.2-rich payload matrix)
- **Issue:** The plan's literal command `select --plan go ... --all-profiles --explain` emits a single-plan payload without `plans` or `schema_version`, so `SelectPayload.model_validate` would always fail and the `plans.*` / `plans.*.profiles.*` collection in the same action would be vacuous.
- **Fix:** Ran the same real select emitter against the rich snapshot without `--plan go`, producing the all-plan collection the task's schema model and id-collection steps describe.
- **Files modified:** `tests/test_published_schemas.py`
- **Verification:** `test_rich_payloads_validate` validates the all-plan payload and asserts health on every explanation target; full file and full suite green.
- **Committed in:** `545f3e1` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The flag removal keeps the task's stated intent (real SelectPayload validation plus `plans.*` coverage); no schema or emitter change was needed.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Known Stubs
None.

## Threat Flags
None - no new surface beyond the plan's threat model (the subprocess test hardens T-06-04 and T-06-06; the superset lock hardens T-06-05).

## Next Phase Readiness
- 06-03 can add the live published-artifact test and the data-page/docs links on top of the now-proven offline matrix.
- Every schema link added in 06-03 must resolve to the committed `docs/schemas/v1/` files.

## Self-Check: PASSED

- Modified file exists: `tests/test_published_schemas.py`
- Commits exist: `545f3e1`, `ae36c09`, `12efa3f`
- Plan-level verification: `uv run pytest tests/test_published_schemas.py -x` 16 passed; full offline suite 557 passed / 14 skipped; `ruff check` and `ruff format --check .` clean

---
*Phase: 06-frozen-v1-schemas*
*Completed: 2026-12-22*
