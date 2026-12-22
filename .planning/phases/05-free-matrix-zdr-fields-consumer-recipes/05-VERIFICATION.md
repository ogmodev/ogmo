---
phase: 05-free-matrix-zdr-fields-consumer-recipes
verified: 2026-12-22T00:30:58Z
status: passed
score: 18/18 must-haves verified
covered_files:
  [
    ".github/workflows/run-optimizer.yml",
    ".planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-01-PLAN.md",
    ".planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-01-SUMMARY.md",
    ".planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-02-PLAN.md",
    ".planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-02-SUMMARY.md",
    ".planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-03-PLAN.md",
    ".planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-03-SUMMARY.md",
    "docs/how-to/consume-published-json.md",
    "docs/reference/outputs.md",
    "scripts/build_free_matrix.py",
    "scripts/free_matrix_contract.jq",
    "scripts/optimizer_issue/analysis.py",
    "tests/fixtures/recipe/free-matrix.json",
    "tests/fixtures/recipe/select.json",
    "tests/test_build_free_matrix.py",
    "tests/test_consumer_recipes.py",
    "tests/test_render_issue.py",
  ]
covered_digest: "v4:sha256:5b9f0dd78cb094dba4ab2aad9a095ae8cd731c714a4f9d5a4e1fb5182210a70a"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 5: Free-Matrix ZDR Fields & Consumer Recipes Verification Report

**Phase Goal:** Free-matrix consumers read clean per-model ZDR eligibility from a typed builder instead of a workflow `jq` loop, and can copy verified `jq` recipes that turn published picks into OpenCode agent/fallback configurations.
**Verified:** 2026-12-22T00:30:58Z
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

Sources merged: ROADMAP Phase 5 Success Criteria (4) + PLAN frontmatter truths (05-01: 7, 05-02: 5, 05-03: 6). Plan truths add detail; no roadmap criterion was reduced.

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Roadmap SC1 / 05-01: `free-matrix.json` is a bare JSON array with one seven-key row per flag combo, produced by a typed builder, and the `jq` loop is gone from `run-optimizer.yml` | ✓ VERIFIED | Ran `scripts/build_free_matrix.py --snapshot tests/fixtures/live_snapshot.json --plan go` → bare array of 4 rows, each exactly `label, flags, model_id, zdr_eligible, trains_on_data, retention_days, limited_regions`. `FreeMatrixRow` (`scripts/build_free_matrix.py:45-55`) is a frozen dataclass serialized via `asdict` + `json.dumps` (no `exclude_none`). Workflow contains no while-loop/heredoc/sentinel (grep for `free_matrix='[]'`, `model_id="Error"`, heredoc combo line → no match); `tests/test_build_free_matrix.py:255-272` pins their absence. |
| 2 | 05-01: `zdr_eligible` is the picked model's `Privacy.zdr` passed through verbatim — tri-state, never coerced or composite-inferred | ✓ VERIFIED | `_zdr_fields` (`scripts/build_free_matrix.py:58-67`) reads attributes directly; no `or False`, `bool()`, or inference. `test_rows_shape` asserts identity (`is`) against the picked model's `privacy.zdr`; `test_tristate_passthrough` asserts `is True` / `is False` / `is None` and that `trains_on_data` stays independent. |
| 3 | 05-01: A combo that raises (no benchmarked paid model, capability gate) or has an empty free pick emits a row keeping label/flags with `model_id` and all ZDR fields null | ✓ VERIFIED | `build_rows` catches `BenchmarksUnavailableError, CapabilityGateError` and appends `FreeMatrixRow(label, flags, None, **_zdr_fields(None))` (`:83-90`); empty pick normalized with `or None` (`:91`). Exercised by `test_failure_row_all_null`, `test_capability_gate_failure_row_is_null`, `test_empty_free_pick_is_null_model_id` (all pass). |
| 4 | Roadmap SC2 / 05-01: No ZDR field carries a string or legacy sentinel; `model_id` is never a sentinel; null keys survive serialization | ✓ VERIFIED | `test_no_sentinel_strings_and_key_set_equality` asserts seven-key equality for success and failure rows, no string ZDR values, and absence of `"Error"`/`"None"` in the serialized rows. Contract gate additionally rejects both sentinels (`scripts/free_matrix_contract.jq:13`). |
| 5 | 05-01: Each combo selects from a freshly deep-copied, health-attached list, so permuting combo order cannot change any row | ✓ VERIFIED | `plan_models` + `attach_health` run inside the loop (`:80-81`). `test_combo_order_permutation_is_stable` reverses `COMBOS` and asserts row equality keyed by label (passes). |
| 6 | 05-01: The builder reuses `engine.tiers.select_tiers` and the ingest snapshot helpers; no second ranking/filter implementation | ✓ VERIFIED | Imports and calls `select_tiers` (`:24,84`), `load_snapshot`/`plan_models`/`attach_health` (`:27,74,81`), `effective_plan` (`:26,76`). No ranking or filtering logic is reimplemented in `scripts/`. |
| 7 | 05-01: A fallback chain is never a matrix row; one row per flag combo stays the identity | ✓ VERIFIED | `COMBOS` has exactly four entries (`:31-40`); `build_rows` appends exactly one row per combo. `test_rows_one_per_combo` asserts labels/flags equal the four combos in order. |
| 8 | 05-02: The workflow no longer shells out per combo; the builder is invoked once with `--snapshot out/snapshot.json --plan "$OPTIMIZER_PLAN" --output out/free-matrix.json` | ✓ VERIFIED | `.github/workflows/run-optimizer.yml:354-357` contains exactly that invocation; old loop deleted (grep + `test_workflow_uses_builder`). |
| 9 | 05-02: The workflow gates the artifact with `jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json` before render or site copy | ✓ VERIFIED | Gate at `run-optimizer.yml:358-362` (with `::error::` annotation and artifact dump on failure), preceding the render branch (`:364`) and site copies (`:395`). |
| 10 | 05-02: The contract gate accepts a valid four-row array and rejects a string ZDR field, a string retention field, a dropped key and a wrong row count, executed in pytest against the same bytes CI runs | ✓ VERIFIED | `scripts/free_matrix_contract.jq` is checked in and invoked by both workflow and `test_contract_gate_accepts_and_rejects`; the test asserts accept for builder output and `zdr_eligible: false`, reject for `"Error"` ZDR, `"None"` retention, dropped `limited_regions`, three rows, sentinel `model_id`, null `label`/`flags`. Passes with jq present. |
| 11 | 05-02: The analysis renderer shows a visible placeholder for a null `model_id` in both table and Mermaid graph, never the literal `None` | ✓ VERIFIED | `analysis.py:42-66` derives `model_ids = [row.get("model_id") or "-" ...]` once and uses it for the table cell and `_short_model_id` graph label. `test_render_analysis_placeholders_a_null_free_pick` asserts `` `-` ``, `["-"]`, and absence of `["None"]` / backticked `` `None` `` (passes). |
| 12 | 05-02: Downstream consumers stay unchanged (`--free-matrix-json`, site copy) | ✓ VERIFIED | `run-optimizer.yml:378` (`--free-matrix-json out/free-matrix.json`) and `:395` (`cp out/free-matrix.json out/site/free-matrix.json`) still present; asserted by `test_workflow_uses_builder`. |
| 13 | Roadmap SC3 / 05-03: Every marked recipe block runs verbatim with bash and jq against checked-in fixtures, offline | ✓ VERIFIED | `tests/test_consumer_recipes.py` extracts all `<!-- recipe: -->` blocks with one regex and `test_recipe_runs_verbatim` is parametrized over the extracted set (`bash -c`, cwd = fixtures, no network). All 4 recipes execute with exit 0 and empty stderr. |
| 14 | Roadmap SC3 / 05-03: The fallback-chain recipe prints the primary first then fallbacks in published order, and an empty array when a tier has no fallbacks | ✓ VERIFIED | `test_fallback_chain_primary_first` asserts the parsed chain equals `plans.go.fallbacks.heavy` and element 0 equals `tiers.heavy`; `test_chain_recipe_tolerates_absent_fallbacks` deletes the key in a tmp copy and asserts stdout `[]`. Both pass. |
| 15 | Roadmap SC3 / 05-03: The ZDR-only recipe returns exactly rows whose `zdr_eligible` is true, excluding false and null | ✓ VERIFIED | Doc block is `jq -r '.[] | select(.zdr_eligible == true) | .model_id' free-matrix.json`; `test_zdr_only_returns_only_proven_zdr` asserts stdout split equals exactly `["opencode-go/free-a"]` while the fixture also holds false, null and failure rows. |
| 16 | Roadmap SC4 / 05-03: The v2 plugin-options and v1 agent recipes both emit parseable JSON from the same `select.json` tiers and agree on the fallback chain | ✓ VERIFIED | `test_config_forms_agree` parses both outputs and asserts `agent.build.fallback_models` == `plugins[0].options.agents.build.fallback_models` == fixture chain, and v1 `agent.build.model` == tier primary. Passes. |
| 17 | 05-03: `docs/reference/outputs.md` documents the four ZDR keys and the sentinel-to-null `model_id` change without contradicting additive contract stability | ✓ VERIFIED | `outputs.md:353` names all four keys and null semantics; `:376-379` states the keys are additive, `model_id` sentinel→null is an observable value change (not a removal/rename), no deprecation period, envelope unchanged. |
| 18 | 05-03: The full phase gate passes (`uv run pytest -q`, `uv run ruff check`, `uv run ruff format --check .`) | ✓ VERIFIED | Re-run by the verifier: `541 passed, 14 skipped`; ruff `All checks passed!`; format `86 files already formatted`. `git diff --stat 0475691..HEAD -- pyproject.toml` is empty (zero new dependencies). |

**Score:** 18/18 truths verified (0 present, behavior-unverified)

### Required Artifacts

All artifacts declared across the three plans exist, are substantive, and are wired.

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `scripts/build_free_matrix.py` | Typed builder (`FreeMatrixRow`, `COMBOS`, `_zdr_fields`, `build_rows`, `main`) | ✓ VERIFIED | 122 lines; runs end-to-end on the live fixture; wired into the workflow. |
| `tests/test_build_free_matrix.py` | Row-shape, tri-state, failure, key-set, combo-parity, permutation, workflow, gate tests | ✓ VERIFIED | 17 tests, all pass. |
| `scripts/free_matrix_contract.jq` | Type-aware artifact gate shared by CI and pytest | ✓ VERIFIED | Checked-in jq program; accepts builder output, rejects all mutations. |
| `.github/workflows/run-optimizer.yml` | One builder invocation + gate; old loop deleted | ✓ VERIFIED | Lines 354-362; downstream consumers intact. |
| `scripts/optimizer_issue/analysis.py` | Null-safe `_render_free_matrix_section` | ✓ VERIFIED | Placeholder shared by table and graph; wired from `render_optimizer_issue.py:170-175`. |
| `tests/test_render_issue.py` | Null-model-id rendering case | ✓ VERIFIED | `test_render_analysis_placeholders_a_null_free_pick` and label-fallback test pass. |
| `docs/how-to/consume-published-json.md` | Four marked recipes + tri-state/plugin warnings + download steps | ✓ Verified | Markers `fallback-chain`, `v1-agent-config`, `v2-plugin-options`, `zdr-only`; relative links to `../reference/outputs.md` and `choose-models-for-a-workload.md` resolve. |
| `docs/reference/outputs.md` | ZDR keys + null `model_id` contract note | ✓ VERIFIED | Artifact row and contract-stability paragraph present. |
| `tests/test_consumer_recipes.py` | Marker harness + per-recipe assertions | ✓ VERIFIED | 9 tests, all pass; extraction restricted to the how-to doc. |
| `tests/fixtures/recipe/select.json` | Minimal `plans.go` tiers/fallbacks (3-element, 1-element, absent) | ✓ VERIFIED | Matches plan; consumed by the recipes. |
| `tests/fixtures/recipe/free-matrix.json` | ZDR true/false/null rows plus a null-`model_id` failure row | ✓ VERIFIED | Four seven-key rows; validated against the contract gate by `test_free_matrix_fixture_satisfies_contract`. |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `scripts/build_free_matrix.py` | `engine/tiers.py` | `select_tiers(models, SelectionCriteria(...))` per combo | WIRED | Import at `:21-25`, call at `:84`. |
| `scripts/build_free_matrix.py` | `ingest/models.py` | `Privacy` attributes projected onto `FreeMatrixRow` | WIRED | Import `Privacy, effective_plan` at `:26`; attribute reads at `:62-67`. |
| `scripts/build_free_matrix.py` | `ingest/snapshot.py` | `load_snapshot` + `plan_models` + `attach_health` | WIRED | Import at `:27`; used at `:74,81`. |
| `.github/workflows/run-optimizer.yml` | `scripts/build_free_matrix.py` | Builder invocation | WIRED | `:354-357`. |
| `.github/workflows/run-optimizer.yml` | `scripts/free_matrix_contract.jq` | `jq -e -f ... out/free-matrix.json` | WIRED | `:358`. |
| `scripts/optimizer_issue/analysis.py` | `out/free-matrix.json` | `_render_free_matrix_section` reading `model_id` (may be null) | WIRED | `render_optimizer_issue.py:170-175` → `analysis.py:253-254` → `:42-66`. |
| `docs/how-to/consume-published-json.md` | `tests/test_consumer_recipes.py` | `<!-- recipe: <name> -->` markers extracted by one regex and executed verbatim | WIRED | `test_consumer_recipes.py:22,60-66`. |
| `tests/test_consumer_recipes.py` | `tests/fixtures/recipe/select.json` | `bash -c` executed with cwd = fixture directory | WIRED | `_run(..., _FIXTURES)` at `:39-42,64`. |
| `docs/how-to/consume-published-json.md` | `docs/reference/outputs.md` | Relative doc links that must resolve | WIRED | `../reference/outputs.md` exists. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `scripts/build_free_matrix.py` | `model_id` | `select_tiers(...).primary["free"]` over snapshot models | Yes — ran on the live fixture: `opencode-go/sierra-free`, not a hardcoded literal | ✓ FLOWING |
| `scripts/build_free_matrix.py` | `zdr_eligible`, `trains_on_data`, `retention_days`, `limited_regions` | `picked.privacy` attributes from the loaded snapshot | Yes — typed attribute projection, no static return | ✓ FLOWING |
| `scripts/optimizer_issue/analysis.py` | `model_ids`, `labels` | `free_matrix` parsed from `--free-matrix-json` (`render_optimizer_issue.py:170`) | Yes — parsed payload, only null→placeholder substitution | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Builder emits four seven-key rows from the live fixture | `uv run python scripts/build_free_matrix.py --snapshot tests/fixtures/live_snapshot.json --plan go --at 2026-12-21T00:00:00+00:00` | Exit 0; bare array of 4 rows, all seven keys, tri-state ZDR values | ✓ PASS |
| Builder output satisfies the published contract gate | `jq -e -f scripts/free_matrix_contract.jq /tmp/opencode/fm.json` | `true`, exit 0 | ✓ PASS |
| Phase test files pass | `uv run pytest tests/test_build_free_matrix.py tests/test_consumer_recipes.py tests/test_render_issue.py -q` | 49 passed | ✓ PASS |
| Full offline suite | `uv run pytest -q` | 541 passed, 14 skipped | ✓ PASS |
| Lint and format | `uv run ruff check` / `uv run ruff format --check .` | All checks passed / 86 files already formatted | ✓ PASS |

### Probe Execution

No probes are declared or implied by this phase (no migration/CLI-tooling probe scripts; PLAN/SUMMARY make no PASS-marker claims). Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| REQ-008 | 05-01, 05-02, 05-03 | `free-matrix.json` exposes clean per-model ZDR eligibility fields via a typed Python builder replacing the `jq` loop in `run-optimizer.yml`; verified copy-paste `jq` recipes in `docs/` mapping `select.json` tiers/fallbacks to OpenCode v2 `agent` configs and `opencode-fallback` chains | ✓ SATISFIED | All 18 truths above: typed builder + gate replacing the loop (truths 1-12), executable recipes and reference docs (truths 13-18). `REQUIREMENTS.md` traceability maps REQ-008 to Phase 5 and marks it Complete; no other requirement maps to this phase, so no orphaned requirements. |

### Prohibitions

All must-NOT items across the three plans were checked and hold:

| Plan | Prohibition | Status | Evidence |
| ---- | ----------- | ------ | -------- |
| 05-01 | Never publish a ZDR claim the catalogue did not prove: unknown stays null | ✓ HELD | `_zdr_fields` verbatim passthrough; `test_tristate_passthrough` (`is None`). |
| 05-01 | Never hide a failed selection behind an absent key or sentinel | ✓ HELD | Catch-all-null row; `test_failure_row_all_null`, key-set equality test. |
| 05-01 | Never add a matrix row for a fallback candidate | ✓ HELD | Four `COMBOS`, one row each; `test_rows_one_per_combo`. |
| 05-02 | Never publish an ungated free-matrix artifact | ✓ HELD | Gate at `run-optimizer.yml:358` precedes render (`:364`) and copy (`:395`). |
| 05-02 | Never render a null model as a model-looking word | ✓ HELD | `analysis.py:45` `or "-"`; graph label `["-"]` asserted, `["None"]` absent. |
| 05-03 | Never widen the ZDR-only recipe to unknown or false rows | ✓ HELD | `select(.zdr_eligible == true)`; exact-output test. |
| 05-03 | Never present the named fallback plugin as first-party or unpinned | ✓ HELD | Doc `:99-101,114` names it third-party and says to pin the version. |
| 05-03 | Never mutate a consumer's OpenCode config from this repo | ✓ HELD | Recipes only read JSON and print; doc states the repo never installs the plugin or changes config. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| — | — | None. Debt-marker scan (`TBD/FIXME/XXX/TODO/HACK/PLACEHOLDER`) over all 11 phase files returned no matches; no stub returns, no hardcoded-empty data paths. | — | — |

### Human Verification Required

None. Every truth was verified programmatically (the exception/empty-pick paths and all recipes are exercised by passing tests; the renderer and gate are executed).

### Notes / Open Assumptions (carried, not blocking)

- The `v2-plugin-options` shape (`plugins[].options.agents.<name>.fallback_models`) is plugin-defined, not an OpenCode core contract. It is documented as such ("what the plugin's README documented at the time of writing — check its options after upgrading") and remains an open assumption for review, per `05-03-PLAN.md`.
- `05-01-PLAN.md` records one REQ-008 edge-probe item as unclassified, left unresolved for manual review. It is an assumption, not a must-have, and no verification evidence in this phase contradicts any requirement.

### Gaps Summary

None. All roadmap Success Criteria and all 18 must-have truths are verified against the actual codebase, every declared artifact is present, substantive and wired, all key links are connected, and the full offline suite, lint and format gates are green. The SUMMARY.md claims match what exists in the code.

---

_Verified: 2026-12-22T00:30:58Z_
_Verifier: the agent (gsd-verifier)_
