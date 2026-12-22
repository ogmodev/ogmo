---
phase: 05-free-matrix-zdr-fields-consumer-recipes
reviewed: 2026-12-22T00:21:55Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - scripts/build_free_matrix.py
  - scripts/free_matrix_contract.jq
  - .github/workflows/run-optimizer.yml
  - scripts/optimizer_issue/analysis.py
  - docs/how-to/consume-published-json.md
  - docs/reference/outputs.md
  - tests/test_build_free_matrix.py
  - tests/test_consumer_recipes.py
  - tests/test_render_issue.py
  - tests/fixtures/recipe/free-matrix.json
  - tests/fixtures/recipe/select.json
findings:
  critical: 0
  warning: 4
  info: 10
  total: 14
  necessity: 0
status: findings_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-12-22T00:21:55Z
**Depth:** standard
**Files Reviewed:** 11
**Status:** findings_found

## Summary

Reviewed the Phase 5 free-matrix/ZDR slice: the typed builder (`scripts/build_free_matrix.py`), the checked-in jq contract gate (`scripts/free_matrix_contract.jq`), the workflow swap (`.github/workflows/run-optimizer.yml:354-358`), the null-safe renderer (`scripts/optimizer_issue/analysis.py:42-66`), the two consumer docs, the three test files and the two recipe fixtures.

The core of REQ-008 holds. `_zdr_fields` is a verbatim `Privacy` projection with an all-null missing-record path, failure rows keep all seven keys, the builder reuses `select_tiers` through the same `effective_plan` → `plan_models`/`attach_health` sequence as `cli._prepare_selection_context`, and the workflow gate runs on the exact bytes pytest executes. I could not construct a sentinel, a dropped key or a coerced ZDR value through the builder: every path either projects a typed attribute or emits `null`. No Critical issue was found.

The defects below are at the edges: a test invariant that is wrong for `retention_days`, an execution gap in the recipe harness, a gate whose failure is silent in CI, and a missing download prerequisite in the copy-paste recipes, plus lower-severity contract and documentation gaps.

## Narrative Findings (AI reviewer)

No structural pre-pass was provided; every finding below comes from direct code review, and no external reviewer evidence was supplied.

## Warnings

### WR-01: Row-shape test asserts a boolean-only invariant over `retention_days`

**File:** `tests/test_build_free_matrix.py:49-55`

**Issue:** `zdr_values` bundles `retention_days` with the three boolean fields, then asserts `all(type(value) is bool or value is None ...)`. `Privacy.retention_days` is `int | None` (`src/opencode_go_model_optimizer/ingest/models.py:49`), so the assertion is wrong for that field. It passes today only because the live fixture's picked model has `retention_days: null`; a fixture refresh that picks a model with `retention_days: 0` or `30` fails the test with a misleading message even though nothing is broken.

**Fix:**
```python
assert all(type(v) is bool or v is None for v in (row.zdr_eligible, row.trains_on_data, row.limited_regions))
assert row.retention_days is None or type(row.retention_days) is int
```

### WR-02: Marked recipes outside `EXPECTED_RECIPES` are silently never executed

**File:** `tests/test_consumer_recipes.py:20,39-47`

**Issue:** The module docstring promises "every marked bash block in the how-to doc runs verbatim", but `test_required_recipes_present` asserts only a superset (`set(_recipes()) >= EXPECTED_RECIPES`) and `test_recipe_runs_verbatim` is parametrized over `EXPECTED_RECIPES`. A new `<!-- recipe: ... -->` block added to the document is therefore extracted but never run unless someone also edits the set - exactly the "marked block silently drifts into an unexecuted sample" failure the marker convention is meant to prevent.

**Fix:**
```python
@pytest.mark.parametrize("name", sorted(_recipes()))
def test_recipe_runs_verbatim(name: str) -> None:
```
(or keep the set but assert equality: `assert set(_recipes()) == EXPECTED_RECIPES`).

### WR-03: A contract-gate failure in CI is silent

**File:** `.github/workflows/run-optimizer.yml:358` (gate), `scripts/free_matrix_contract.jq`

**Issue:** `jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null` discards the only thing jq prints on a contract violation - the literal `false` on stdout. On a type/count/key mismatch jq exits 1 with empty stderr, so the failed step in Actions shows no reason at all, and `out/free-matrix.json` is not uploaded anywhere for inspection. This makes the gate hardest to debug exactly when it fires.

**Fix:** keep the exit semantics but surface the payload/reason, e.g.
```yaml
jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null \
  || { echo "::error::free-matrix.json violates the published contract"; jq . out/free-matrix.json >&2; exit 1; }
```
or end the jq program with `if (...) then true else error("free-matrix contract violation") end` so jq writes a message to stderr.

### WR-04: Copy-paste recipes read `select.json` as a local file the doc never creates

**File:** `docs/how-to/consume-published-json.md:54,63,101,108`

**Issue:** Four commands (one unmarked example, three marked recipes) take `select.json` as a filename argument, but the document only shows a `curl ... | jq ...` pipe (line 16) - nothing saves the payload to disk. The free-matrix section explicitly adds "Download it first: `curl -s -O ...`" (lines 74-76); the select recipes have no equivalent step, so a reader copy-pasting a "verified" recipe gets `jq: error: Could not open select.json`.

**Fix:** add the download next to the first file-based example, e.g.
```bash
curl -s -O https://ogmo.dev/ogmo/select.json
```
and say once that the recipes below read the downloaded file.

## Info

### IN-01: `--plan` defaults to `go` and can override the snapshot's own plan

**File:** `scripts/build_free_matrix.py:98` (used at `:75,81`)

**Issue:** `--plan` defaults to `"go"`, while `select --plan` defaults to `None` and resolves to `snap.plan` (`src/opencode_go_model_optimizer/cli_parser.py:122-127`, `cli.py:581`). Because `effective_plan` returns the requested plan whenever any model publishes an allowance for it, running the builder without `--plan` against a `go-plus` snapshot silently selects under `go` instead of the snapshot's plan. The workflow always passes `--plan`, so CI is unaffected; the divergence only bites manual runs. (With the live fixture the free picks happen to be identical, so the impact is latent, not demonstrated.)

**Fix:** default to `None` and pass it through, matching the CLI: `effective_plan(snap.plan, plan, snap.models)` already handles `None` by returning `snap.plan`.

### IN-02: `zdr_eligible: null` is documented only as "upstream did not publish it"

**File:** `docs/how-to/consume-published-json.md:78-80`

**Issue:** The tri-state paragraph gives `null` one meaning, but the builder also emits `null` for all four ZDR fields when the combo failed or the free pick was empty (the following sentence mentions this only for `model_id`). A consumer that keys a policy off `zdr_eligible` should know `null` covers both "unknown" and "no model to judge".

**Fix:** extend the sentence: "`null` means the upstream did not publish it - or that the row has no picked model (`model_id` is null), in which case there is nothing to judge."

### IN-03: The `//` warning overstates what `select(.zdr_eligible // true)` includes

**File:** `docs/how-to/consume-published-json.md:87-89`

**Issue:** The text says `//` treats both `false` and `null` as absent "so `select(.zdr_eligible // true)` would include every unknown row". In jq, `false // true` is `true`, so that filter includes every row - the `false` rows too, not just the unknown ones (`jq -n '[true,false,null] | map(select(. // true))'` → `[true,true,true]`).

**Fix:** say "would include every row - `false` and `null` alike - not just the proven-ZDR ones."

### IN-04: The contract gate accepts the legacy sentinel `model_id` and non-string `label`/`flags`

**File:** `scripts/free_matrix_contract.jq:10-13`

**Issue:** `(.model_id | . == null or type == "string")` accepts `"Error"` and `"None"` - the exact legacy sentinels this phase removes - and `has("label")`/`has("flags")` do not check types at all, so `label: null` passes (the renderer then prints `None` in the table, see IN-08). I confirmed `jq -e -f` returns 0 for a row with `model_id: "Error"` and `label: null`. The builder is separately tested, so this is defense-in-depth, not an open hole.

**Fix:** add `(.model_id | . == null or (type == "string" and . != "Error" and . != "None"))` and `(.label | type == "string") and (.flags | type == "string")`.

### IN-05: The recipe fixture is never validated against the contract gate

**File:** `tests/fixtures/recipe/free-matrix.json:1-38`

**Issue:** The fixture is hand-written and drives every recipe assertion, but nothing ties it to `scripts/free_matrix_contract.jq` or to the builder's row shape. If the published contract changes (new key, renamed field), the recipes keep passing against a stale fixture while documenting the old shape. It happens to satisfy the gate today (verified).

**Fix:** in `tests/test_consumer_recipes.py`, add a test that runs the checked-in gate over the fixture (skip when jq is absent), or generate the fixture from `build_rows` and keep it only as a serialized expectation.

### IN-06: The `CapabilityGateError` catch is unreachable with the current COMBOS

**File:** `scripts/build_free_matrix.py:84-87`

**Issue:** `select_tiers` raises `CapabilityGateError` only when a capability or health gate is active and no models remain (`src/opencode_go_model_optimizer/engine/tiers.py:193-201`). `COMBOS` only ever overrides `allow_free_training`/`allow_global_region`, so with today's data this handler is dead code; the only reachable failure is `BenchmarksUnavailableError`. (Kept as forward-defense is defensible because `overrides` is `dict[str, Any]`; it just is not exercised.)

**Fix:** either drop the second type, or add a one-line comment saying it is defensive for future combo overrides, and add a test that monkeypatches a combo with `{"require_vision": True}` to exercise it.

### IN-07: `--output` does not create parent directories

**File:** `scripts/build_free_matrix.py:106-107`

**Issue:** `args.output.write_text(...)` raises `FileNotFoundError` for `--output nested/dir/free-matrix.json`, while the CLI's own `_write_output` (`src/opencode_go_model_optimizer/cli.py:258-261`) creates parents and writes atomically. The workflow's `out/` exists, so CI is fine; manual use is the casualty.

**Fix:** `args.output.parent.mkdir(parents=True, exist_ok=True)` before writing (or reuse `atomic_write_text`).

### IN-08: Two label fallbacks in the free-matrix renderer can disagree

**File:** `scripts/optimizer_issue/analysis.py:48,55`

**Issue:** The table uses `row.get("label", "Default")` (a missing key → "Default", but an explicit `null` → the string `None` in the cell), while the Mermaid graph uses `r.get("label") or f"Setting {i + 1}"` (both missing and null → "Setting N"). The same artifact can therefore label one row differently in the table and the graph, and an explicit null leaks the literal `None` into the table.

**Fix:** compute the label once per row, like `model_ids`: `labels = [row.get("label") or f"Setting {i + 1}" for i, row in enumerate(free_matrix)]` and use it in both surfaces.

### IN-09: The v2 plugin-options shape is an unverified, plugin-defined contract presented as fact

**File:** `docs/how-to/consume-published-json.md:104-109`

**Issue:** `plugins: [{package, options: {agents: ...}}]` and `agents.<name>.fallback_models` are properties of a third-party plugin, not of OpenCode core; `05-RESEARCH.md` rates this MEDIUM confidence and derives it from README text. The surrounding prose warns that the plugin is third-party and should be pinned, but the recipe itself reads like a guaranteed schema, and nothing in this repo can detect a plugin rename.

**Fix:** hedge one sentence ("according to the plugin's README at the time of writing; check its options after upgrading") and include the pinned version in the recipe's comment.

### IN-10: Marked doc blocks are executed bash in CI

**File:** `tests/test_consumer_recipes.py:33-36`

**Issue:** `_run` executes any `<!-- recipe: ... -->`-marked block with `bash -c` in CI. That is the intended design, but it means a docs-only pull request can add executed shell, and a reviewer treating the change as "just Markdown" would not expect code execution. This is not a vulnerability by itself (a PR can already change tests), but it is an easy-to-miss trust boundary.

**Fix:** note in the marker convention (doc or test docstring) that marked blocks are executed code and must be reviewed as such; consider restricting markers to the how-to document that the harness tests.

---

_Reviewed: 2026-12-22T00:21:55Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
