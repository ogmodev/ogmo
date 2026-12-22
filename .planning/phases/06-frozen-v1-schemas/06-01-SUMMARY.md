---
phase: 06-frozen-v1-schemas
plan: 01
subsystem: contract-schemas
tags: [pydantic, json-schema, draft-2020-12, github-actions, pytest]

# Dependency graph
requires: []
provides:
  - "scripts/published_schemas.py: schema-only models plus --write/--check/--validate-dir"
  - "docs/schemas/v1/{select,models,free-matrix}.v1.schema.json: frozen v1 contracts"
  - "run-optimizer.yml: pre-publish validation step gating the docs-site upload"
  - "tests/test_published_schemas.py: drift, identity, real-payload and workflow-wiring tests"
affects: [06-02, 06-03]

# Actuals (#2632) - same estimateTokens scale as the plan estimate (chars/4 of the realized diff).
actuals:
  tokens: 12597
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []  # pydantic was already a pinned runtime dependency; no jsonschema library
  patterns:
    - "Schema-only pydantic models: extra=allow, no defaults on required fields, serialization mode"
    - "One ARTIFACTS registry derives file paths and $id values from a single URL base"

key-files:
  created:
    - scripts/published_schemas.py
    - docs/schemas/v1/select.v1.schema.json
    - docs/schemas/v1/models.v1.schema.json
    - docs/schemas/v1/free-matrix.v1.schema.json
    - tests/test_published_schemas.py
  modified:
    - .github/workflows/run-optimizer.yml
    - tests/conftest.py

key-decisions:
  - "check_schemas compares exact committed text (json.dumps(indent=2) + newline), so formatting drift fails too"
  - "validate_dir formats ValidationError locations and messages only, never the payload body"
  - "The schema step has no failure tolerance and the upload if: requires steps.schema.outcome == 'success' (always() alone would re-enable it)"
  - "Explanation requires only the intersection of both explain_tiers branches (8 keys); conditional keys stay optional"
  - "main() returns 1 for any drift or validation error and never imports the AA exit-4 path"

requirements-completed: [REQ-007]

coverage:
  - id: D1
    description: "Free-matrix v1 schema generated from a schema-only model and validated against real build_rows output"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_free_matrix_payload_validates"
        status: pass
      - kind: unit
        ref: "tests/test_published_schemas.py#test_committed_schemas_match_models"
        status: pass
    human_judgment: false
  - id: D2
    description: "Select v1 schema validates the workflow publish payload (serialization mode, unlimited) and an empty-tier explanation"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_select_payload_validates"
        status: pass
      - kind: unit
        ref: "tests/test_published_schemas.py#test_select_empty_tier_explanation"
        status: pass
      - kind: unit
        ref: "tests/test_published_schemas.py#test_select_schema_requires_only_always_emitted_keys"
        status: pass
    human_judgment: false
  - id: D3
    description: "Models v1 row schema validates real build_models_rows output and the unknown-health skeleton"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_models_rows_validate"
        status: pass
    human_judgment: false
  - id: D4
    description: "Every schema is Draft 2020-12 with a versioned $id, open root and required teeth"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_schema_identity_and_open_root"
        status: pass
    human_judgment: false
  - id: D5
    description: "The optimize job validates before upload and the upload requires the validation outcome"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_published_schemas.py#test_workflow_gates_upload_on_schema_validation"
        status: pass
    human_judgment: false
  - id: D6
    description: "Validation failures exit 1 (never the AA-transient 4) and name locations without the payload body"
    requirement: REQ-007
    verification:
      - kind: integration
        ref: "uv run python scripts/published_schemas.py --validate-dir <dir with plans removed from select.json> => exit 1, 'select.json: plans: Field required'"
        status: pass
    human_judgment: false

# Metrics
duration: 7min
completed: 2026-12-22
status: complete
plan_head_before: e57f45c4da93086598b241cdcea5bd50192ed89c
plan_head_after: 29e9e90bb31b4e6d7cafbbd652fb56a0e5b37acd
---

# Phase 6 Plan 1: Frozen v1 Schemas Summary

**One pydantic contract module generating drift-locked v1 schemas for select, models and free-matrix, validated against real emitter output and gated before the docs-site upload**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-22T14:21:22Z
- **Completed:** 2026-12-22T14:27:07Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments
- `scripts/published_schemas.py` is the single schema/validation seam: schema-only pydantic models, a three-artifact `ARTIFACTS` registry, and `--write` / `--check` / `--validate-dir` verbs that never return the AA-transient exit 4.
- The three frozen v1 contracts are committed under `docs/schemas/v1/`: Draft 2020-12 `$schema`, canonical versioned `$id` under `https://ogmo.dev/ogmo/schemas/v1/`, open roots, and `required[]` teeth (8-key explanation core, 21 settings, 13-key models row, 7-key free-matrix row and health).
- Each schema was validated against real emitter output rather than a mock: the publish `select` payload (including `"unlimited"` and an empty tier), `build_rows` free-matrix rows, and `build_models_rows` models rows (including the unknown-health skeleton).
- The `optimize` job now runs a `Validate published artifacts against v1 schemas` step before the upload, and the upload `if:` requires `steps.schema.outcome == 'success'` so the pre-existing `always()` cannot re-enable it.

## Task Commits

Each task was committed atomically:

1. **Task 1: Free-matrix schema end-to-end** - `3fe3647` (feat)
2. **Task 2: Select.json schema** - `92ceddb` (feat)
3. **Task 3: Models.json row schema** - `29e9e90` (feat)

**Plan metadata:** `docs(06-01): complete ...` (final commit)

## Files Created/Modified
- `scripts/published_schemas.py` - Schema-only models (`SelectPayload`, `PlanPayload`, `Explanation`, `Settings`, `SnapshotInfo`, `Health`, `PrivacyRecord`, `PriceChange`, `ExcludedEntry`, `ModelsPayload`, `FreeMatrixPayload`) plus the three-verb CLI.
- `docs/schemas/v1/select.v1.schema.json` - Frozen select.json v1 contract.
- `docs/schemas/v1/models.v1.schema.json` - Frozen models.json v1 contract (bare array).
- `docs/schemas/v1/free-matrix.v1.schema.json` - Frozen free-matrix.json v1 contract (bare array).
- `tests/test_published_schemas.py` - Drift, identity/open-root, real-payload and workflow-wiring tests.
- `.github/workflows/run-optimizer.yml` - Schema validation step and the upload gate.
- `tests/conftest.py` - `load_script` registers the module in `sys.modules` before execution.

## Decisions Made
- `check_schemas` compares exact committed text, not parsed JSON, so formatting drift fails the check as well.
- `validate_dir` reports `filename: <loc>: <msg>` built from `ValidationError.errors()`, so a failure never echoes the payload body.
- `ARTIFACTS` is the single registry; schema file paths and `$id` values are both derived from it and one `SCHEMA_URL_BASE` constant.
- The upload condition adds `steps.schema.outcome == 'success'` before `hashFiles`, since `always()` would otherwise re-enable the upload after a failed step.
- `Explanation` requires only the 8 keys common to both `explain_tiers` branches; all conditional keys are declared but optional.
- `PlanPayload.model_rebuild()` resolves the self-referencing `profiles` map.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `load_script` did not register the module in `sys.modules`**
- **Found during:** Task 1 (test collection)
- **Issue:** Pydantic's generic machinery resolves `RootModel[list[FreeMatrixRow]]` through `sys.modules[module]` while the module body executes; the importlib recipe in `load_script` created the module without registering it, so collection failed with `KeyError: 'published_schemas'`.
- **Fix:** Registered the module in `sys.modules` before `exec_module` (the standard importlib recipe) and added `import sys` to `tests/conftest.py`.
- **Files modified:** `tests/conftest.py`
- **Verification:** `uv run pytest tests/test_published_schemas.py -x` collects and passes; the full offline suite stays green.
- **Committed in:** `3fe3647` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The helper fix is required for any schema module with parametrized generics to be importable by tests; no scope creep.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Known Stubs
None.

## Threat Flags
None - no new surface beyond the plan's threat model.

## Next Phase Readiness
- 06-02 can extend the payload matrix (broken payload, rich snapshot, null free-matrix) and the full-directory `validate_dir` control on top of the registered three-artifact seam.
- 06-03 can add the live published-artifact test and the data-page/docs links; every relative link must resolve to the committed `docs/schemas/v1/` files.

## Self-Check: PASSED

- Created files exist: `scripts/published_schemas.py`, `docs/schemas/v1/select.v1.schema.json`, `docs/schemas/v1/models.v1.schema.json`, `docs/schemas/v1/free-matrix.v1.schema.json`, `tests/test_published_schemas.py`
- Commits exist: `3fe3647`, `92ceddb`, `29e9e90`
- Plan-level verification: `--check` exits 0, `tests/test_published_schemas.py` green, full offline suite 551 passed / 14 skipped, `ruff check` and `ruff format --check` clean

---
*Phase: 06-frozen-v1-schemas*
*Completed: 2026-12-22*
