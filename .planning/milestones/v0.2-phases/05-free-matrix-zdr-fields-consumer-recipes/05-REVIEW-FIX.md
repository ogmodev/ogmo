---
phase: 05-free-matrix-zdr-fields-consumer-recipes
fixed_at: 2026-12-22T00:27:30Z
review_path: .planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-REVIEW.md
iteration: 1
findings_in_scope: 14
fixed: 14
skipped: 0
status: all_fixed
---

# Phase 05: Code Review Fix Report

**Fixed at:** 2026-12-22T00:27:30Z
**Source review:** `.planning/phases/05-free-matrix-zdr-fields-consumer-recipes/05-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 14 (4 Warnings + 10 Info; the Info items were explicitly requested in addition to the default critical/warning scope)
- Fixed: 14
- Skipped: 0

**Isolation and verification location:** this session already runs in a Paseo-managed git worktree
(`/home/pengwin/.paseo/worktrees/0uuzkugp/jobless-yak`), so no nested GSD worktree was created.
Every edit, commit and gate ran in that worktree. Final gate there: `uv run pytest -q` →
`541 passed, 14 skipped`; `uv run ruff check` → clean; `uv run ruff format --check .` → 86 files formatted.

## Fixed Issues

### WR-01: Row-shape test asserts a boolean-only invariant over `retention_days`

**Files modified:** `tests/test_build_free_matrix.py`
**Commit:** `f83c198`
**Applied fix:** Split the assertion: the tri-state boolean check now covers only `zdr_eligible`, `trains_on_data` and `limited_regions`, and `retention_days` is asserted as `None` or exactly `int` (`type(...) is int`, so `bool` is rejected). A fixture refresh picking a model with `retention_days: 0`/`30` now passes, while a non-null non-int still fails.

### WR-02: Marked recipes outside `EXPECTED_RECIPES` are silently never executed

**Files modified:** `tests/test_consumer_recipes.py`
**Commit:** `34ae893`
**Applied fix:** `test_recipe_runs_verbatim` is parametrized over `sorted(_recipes())` (the extracted set) instead of `EXPECTED_RECIPES`. `EXPECTED_RECIPES` remains the required minimum in `test_required_recipes_present`. A newly marked block is now executed automatically.

### WR-03: A contract-gate failure in CI is silent

**Files modified:** `.github/workflows/run-optimizer.yml`, `tests/test_build_free_matrix.py`
**Commit:** `0285cc3`
**Applied fix:** The gate now runs under `if ! jq -e ... > /dev/null; then`, emits an `::error::` annotation, dumps the offending artifact to stderr with `jq . out/free-matrix.json >&2`, and exits 1. `test_workflow_uses_builder` asserts both the annotation and the stderr dump, while keeping the original jq invocation assertion.

### WR-04: Copy-paste recipes read `select.json` as a local file the doc never creates

**Files modified:** `docs/how-to/consume-published-json.md`
**Commit:** `5b62cdb`
**Applied fix:** Added `curl -s -O https://ogmo.dev/ogmo/select.json` next to the first file-based example and stated that the examples below read the downloaded `select.json`.

### IN-01: `--plan` defaults to `go` and can override the snapshot's own plan

**Files modified:** `scripts/build_free_matrix.py`, `tests/test_build_free_matrix.py`
**Commit:** `2b7f643`
**Applied fix:** `--plan` now defaults to `None`; `build_rows` resolves `snap.plan` when no plan is requested (mirroring `select --plan`). A regression test spies on `select_tiers` and asserts the criteria plan is the snapshot's `go-plus`, not `go`.

### IN-02: `zdr_eligible: null` documented only as "upstream did not publish it"

**Files modified:** `docs/how-to/consume-published-json.md`
**Commit:** `2e58fe4`
**Applied fix:** Extended the tri-state paragraph: `null` also means the row has no picked model (`model_id` is null, failed combo or no free pick), in which case there is nothing to judge.

### IN-03: The `//` warning overstates what `select(.zdr_eligible // true)` includes

**Files modified:** `docs/how-to/consume-published-json.md`
**Commit:** `ada403e`
**Applied fix:** Reworded to say the filter includes every row - `false` and `null` alike - not just the proven-ZDR ones, since `false // true` is `true`.

### IN-04: The contract gate accepts the legacy sentinel `model_id` and non-string `label`/`flags`

**Files modified:** `scripts/free_matrix_contract.jq`, `tests/test_build_free_matrix.py`
**Commit:** `dd0c7c3`
**Applied fix:** `model_id` must be null or a string that is neither `"Error"` nor `"None"`; `label` and `flags` must be strings. Tests reject both sentinels and a null `label`/`flags`, while the valid rows still pass.

### IN-05: The recipe fixture is never validated against the contract gate

**Files modified:** `tests/test_consumer_recipes.py`
**Commit:** `a12feaa`
**Applied fix:** Added `test_free_matrix_fixture_satisfies_contract`, which runs the checked-in `free_matrix_contract.jq` over `tests/fixtures/recipe/free-matrix.json` (module already skips when jq is absent).

### IN-06: The `CapabilityGateError` catch is unreachable with the current COMBOS

**Files modified:** `scripts/build_free_matrix.py`, `tests/test_build_free_matrix.py`
**Commit:** `a1a4a37`
**Applied fix:** Documented the catch as defensive for future combo overrides and added a test that monkeypatches a `{"require_vision": True}` combo and asserts a null row instead of a crash. The handler is now exercised.

### IN-07: `--output` does not create parent directories

**Files modified:** `scripts/build_free_matrix.py`, `tests/test_build_free_matrix.py`
**Commit:** `e1d534f`
**Applied fix:** `args.output.parent.mkdir(parents=True, exist_ok=True)` before writing, plus a test writing to `nested/dir/free-matrix.json`.

### IN-08: Two label fallbacks in the free-matrix renderer can disagree

**Files modified:** `scripts/optimizer_issue/analysis.py`, `tests/test_render_issue.py`
**Commit:** `2009418`
**Applied fix:** Computed `labels` once per row (`row.get("label") or f"Setting {i + 1}"`) and used it in both the table and the Mermaid graph, so a missing key and an explicit null agree and the literal `None` never reaches a cell. Regression test covers both surfaces.

### IN-09: The v2 plugin-options shape is an unverified, plugin-defined contract presented as fact

**Files modified:** `docs/how-to/consume-published-json.md`
**Commit:** `869ce34`
**Applied fix:** Hedged the prose ("what the plugin's README documented at the time of writing - check its options after upgrading") and added a pin-the-reviewed-version comment to the recipe. The schema itself remains plugin-defined and unverified against a real plugin install; that limitation is flagged, not resolved, by this repo.

### IN-10: Marked doc blocks are executed bash in CI

**Files modified:** `tests/test_consumer_recipes.py`
**Commit:** `351d90e`
**Applied fix:** Extended the harness docstring to state that a `<!-- recipe: ... -->` marker is executable code to review like a test change, and that extraction is restricted to `consume-published-json.md`. Kept execution as the intended design.

---

_Fixed: 2026-12-22T00:27:30Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
