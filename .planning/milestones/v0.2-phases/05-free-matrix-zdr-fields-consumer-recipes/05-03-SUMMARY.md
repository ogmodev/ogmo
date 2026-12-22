---
phase: 05-free-matrix-zdr-fields-consumer-recipes
plan: 03
subsystem: docs
tags: [docs, consumer-recipes, jq, zdr, tri-state, pytest, opencode-config]

# Dependency graph
requires:
  - phase: 05-01
    provides: "scripts/build_free_matrix.py typed seven-key row builder"
  - phase: 05-02
    provides: "scripts/free_matrix_contract.jq published-artifact gate"
provides:
  - "docs/how-to/consume-published-json.md: four marked jq recipes (fallback-chain, v1-agent-config, v2-plugin-options, zdr-only)"
  - "tests/test_consumer_recipes.md harness: marker extraction, verbatim bash execution, per-recipe assertions"
  - "tests/fixtures/recipe/{select,free-matrix}.json: offline artifacts the recipes run against"
  - "docs/reference/outputs.md: free-matrix ZDR keys and null model_id contract note"
affects: []

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
# Same estimateTokens scale (chars/4 over the realized diff), never a harness token count.
actuals:
  tokens: 2342
  tasks: 3
  commits: 3
  plan_head_before: 026231d0ef31ae9d50a520453087bcaff5140ea7
  plan_head_after: e8d94e38221eebeb1f1fbe778c319e66ec0d0e87

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Docs-as-contract: HTML-comment markers fence bash recipes that pytest extracts with one regex and runs verbatim offline"
    - "Fixture directory as the recipe's working directory, so marked blocks contain only the jq pipeline and downloads stay in prose"
    - "Tri-state safety pinned by test: select(.zdr_eligible == true), never // or bare truthiness"

key-files:
  created:
    - tests/fixtures/recipe/free-matrix.json
    - tests/fixtures/recipe/select.json
    - tests/test_consumer_recipes.py
  modified:
    - docs/how-to/consume-published-json.md
    - docs/reference/outputs.md

key-decisions:
  - "The marker regex requires the fence immediately after the marker, so a marked block can never silently drift into an unexecuted code sample"
  - "Download commands live in prose or unmarked blocks; only pure jq pipelines are marked, which is what makes offline verbatim execution possible"
  - "The ZDR recipe asserts an exact single-element output list, so widening the filter to false or unknown rows fails a test instead of a trust decision"
  - "Both config forms are asserted against the same fixture chain, proving the v1 singular agent map and the v2 plugin options cannot disagree"
  - "The absent-fallbacks case runs the real chain recipe against a tmp copy without fallbacks.heavy, verifying // [] without a second code path"

patterns-established:
  - "Consumer documentation recipes are executable fixtures: a marker convention plus pytest subprocess execution"

requirements-completed: [REQ-008]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "Every marked recipe block in the consumer doc runs verbatim with bash and jq against checked-in fixtures, offline"
    requirement: REQ-008
    verification:
      - kind: integration
        ref: "tests/test_consumer_recipes.py::test_required_recipes_present"
        status: pass
      - kind: integration
        ref: "tests/test_consumer_recipes.py::test_recipe_runs_verbatim"
        status: pass
    human_judgment: false
  - id: D2
    description: "ZDR-only recipe returns exactly the rows whose zdr_eligible is true, excluding false and null"
    requirement: REQ-008
    verification:
      - kind: integration
        ref: "tests/test_consumer_recipes.py::test_zdr_only_returns_only_proven_zdr"
        status: pass
    human_judgment: false
  - id: D3
    description: "Fallback chain is primary-first, tolerates an absent fallbacks key, and both config forms agree with it"
    requirement: REQ-008
    verification:
      - kind: integration
        ref: "tests/test_consumer_recipes.py::test_fallback_chain_primary_first"
        status: pass
      - kind: integration
        ref: "tests/test_consumer_recipes.py::test_config_forms_agree"
        status: pass
      - kind: integration
        ref: "tests/test_consumer_recipes.py::test_chain_recipe_tolerates_absent_fallbacks"
        status: pass
    human_judgment: false

# Metrics
duration: 2min
completed: 2026-12-21
status: complete
---

# Phase 5 Plan 3: Consumer Recipes & Reference Summary

**Four marked jq recipes in the consumer doc now run verbatim offline against checked-in fixtures, proving the primary-first fallback chain, both OpenCode config forms and the tri-state-safe ZDR filter; the reference doc records the new ZDR keys and the sentinel-to-null `model_id` change.**

## Performance

- **Duration:** 2 min
- **Started:** 2026-12-22T00:06:48Z
- **Completed:** 2026-12-22T00:08:24Z
- **Tasks:** 3
- **Files modified:** 5 (3 created, 2 modified)

## Accomplishments

- Added `tests/fixtures/recipe/free-matrix.json` (four seven-key rows: ZDR true beside training true, false, all-null unknown, and a null-`model_id` failure row) and `tests/fixtures/recipe/select.json` (3-element, 1-element and absent fallback chains).
- Documented four marked recipes in `docs/how-to/consume-published-json.md`: `fallback-chain`, `v1-agent-config`, `v2-plugin-options` and `zdr-only`, with downloads kept in prose and the third-party plugin named, pinned-by-reader and never installed by this repo.
- Built `tests/test_consumer_recipes.py`: one marker regex, a `_recipes()` extractor, a jq `skipif` guard, verbatim `bash -c` execution with the fixture directory as cwd, and per-recipe assertions that pin chain order, cross-form agreement, absent-key tolerance and exact ZDR output.
- Updated `docs/reference/outputs.md`: the `free-matrix.json` artifact row now names all four ZDR keys and null `model_id`, and the contract-stability section explains the sentinel-to-null value change as additive with no deprecation period.
- Full gate green: `uv run pytest -q` (536 passed, 14 skipped), `uv run ruff check`, `uv run ruff format --check .`; `pyproject.toml` unchanged.

## Task Commits

Each task was committed atomically:

1. **Task 1: ZDR-only recipe end-to-end** - `15ccb28` (feat)
2. **Task 2: Fallback-chain and both config-form recipes** - `b52297a` (feat)
3. **Task 3: Reference documentation plus the final phase gate** - `e8d94e3` (docs)

**Plan metadata:** committed separately as the summary commit (docs: complete plan)

## Files Created/Modified

- `tests/fixtures/recipe/free-matrix.json` (new) - tri-state ZDR rows plus a failure row
- `tests/fixtures/recipe/select.json` (new) - minimal `plans.go` tiers and fallbacks
- `tests/test_consumer_recipes.py` (new) - marker harness and nine recipe assertions
- `docs/how-to/consume-published-json.md` - four marked recipes plus tri-state and plugin warnings
- `docs/reference/outputs.md` - artifact row and contract-stability note

## Decisions Made

- The marker regex demands `-->` immediately followed by the bash fence, so a marker separated from its block fails extraction instead of silently skipping execution.
- The ZDR recipe is asserted as an exact list (`["opencode-go/free-a"]`); a widened filter that admitted the false or unknown rows would change the list and fail.
- The v1 and v2 forms carry the same full primary-first chain as `fallback_models`; the doc leaves the plugin's de-duplication out of the recipe so the published order is preserved verbatim.
- The absent-fallbacks test copies the real fixture to `tmp_path` and runs the real recipe there, exercising `// []` without a parallel code path.

## Deviations from Plan

None - plan executed exactly as written. (One lint fix within the task: the subset assertion was written `set(_recipes()) >= EXPECTED_RECIPES` to satisfy ruff SIM300 while preserving the planned semantics.)

## Issues Encountered

- `mise` prints an untrusted-project warning on every `uv` call; it does not affect test or lint results.
- `ruff format` collapsed the one-line dict comprehension in `_recipes()`; formatting-only, applied before the task commit.
- `gsd_run state update-progress` declined to recalculate the progress bar: STATE.md names milestone `v0.2` while ROADMAP.md has no milestone headings (a pre-existing scoping mismatch, not caused by this plan). The plan counter advanced to the last plan; the bar keeps its previous value.

## User Setup Required

None - no external service configuration required. `jq` is the only runtime dependency of the recipes, and the tests skip with an explicit reason when it is absent.

## Next Phase Readiness

- The consumer doc is now an executable contract: any drift in a recipe fails a test, not a reader.
- The phase's three plans are complete; the published artifact, its CI gate, its renderer and its consumer documentation are consistent.
- The v2 plugin option shape remains a documented assumption (`agents.<name>.fallback_models` is plugin-defined, verified against the plugin README) and stays open for review.

## Self-Check: PASSED

- `tests/fixtures/recipe/free-matrix.json`, `tests/fixtures/recipe/select.json`, `tests/test_consumer_recipes.py`, `docs/how-to/consume-published-json.md`, `docs/reference/outputs.md` all exist
- commits `15ccb28`, `b52297a`, `e8d94e3` are ancestors of HEAD
- `uv run pytest tests/test_consumer_recipes.py -x -q` → 9 passed
- `uv run pytest -q` → 536 passed, 14 skipped
- `uv run ruff check` / `uv run ruff format --check .` → clean
- `git diff --stat -- pyproject.toml` → empty

---
*Phase: 05-free-matrix-zdr-fields-consumer-recipes*
*Completed: 2026-12-21*
