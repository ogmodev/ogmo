---
phase: "5"
slug: "free-matrix-zdr-fields-consumer-recipes"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-21"
validated: "2026-12-22"
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_build_free_matrix.py tests/test_consumer_recipes.py -x` |
| **Full suite command** | `uv run pytest` (plus `uv run ruff check`) |
| **Estimated runtime** | ~90 seconds |

---

## Sampling Rate

- **After every task commit:** `uv run pytest tests/test_build_free_matrix.py tests/test_consumer_recipes.py -x`
- **After every plan wave:** `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite green plus `uv run ruff check`
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

Task IDs are reconciled against the executed phase (2026-12-22). The plan-seeded
placeholders `test_failure_rows_are_null` and `test_recipe_verbatim[...]` were renamed
during execution to `test_failure_row_all_null` and `test_recipe_runs_verbatim[...]`;
no requirement lost coverage.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| W0-shape | 05-01 | 0 | REQ-008 / SC1a | T-05-01 | Four rows, bare array, every row has the 7 keys incl. failure rows | unit | `uv run pytest tests/test_build_free_matrix.py::test_rows_shape -x` | ✅ | ✅ green |
| W0-tristate | 05-01 | 0 | REQ-008 / SC1b | T-05-02 | `zdr_eligible` is True/False/None passthrough, never coerced | unit | `uv run pytest tests/test_build_free_matrix.py::test_tristate_passthrough -x` | ✅ | ✅ green |
| W0-workflow | 05-02 | 0 | REQ-008 / SC1c | T-05-01 | `jq` loop gone from `run-optimizer.yml`; builder invoked; gate present | contract | `uv run pytest tests/test_build_free_matrix.py::test_workflow_uses_builder -x` | ✅ | ✅ green |
| W0-failure | 05-01 | 0 | REQ-008 / SC2 | T-05-01 | Failure rows all-null; no `"Error"`/`"None"` in any ZDR field | unit | `uv run pytest tests/test_build_free_matrix.py::test_failure_row_all_null tests/test_build_free_matrix.py::test_no_sentinel_strings_and_key_set_equality -x` | ✅ | ✅ green |
| W0-chain | 05-03 | 0 | REQ-008 / SC3a | T-05-03 | Chain recipe lists primary first then fallbacks in order | integration | `uv run pytest tests/test_consumer_recipes.py::test_fallback_chain_primary_first "tests/test_consumer_recipes.py::test_recipe_runs_verbatim[fallback-chain]" -x` | ✅ | ✅ green |
| W0-zdronly | 05-03 | 0 | REQ-008 / SC3b | T-05-02 | ZDR-only recipe returns only `zdr_eligible == true` rows | integration | `uv run pytest tests/test_consumer_recipes.py::test_zdr_only_returns_only_proven_zdr "tests/test_consumer_recipes.py::test_recipe_runs_verbatim[zdr-only]" -x` | ✅ | ✅ green |
| W0-v2v1 | 05-03 | 0 | REQ-008 / SC4 | T-05-03 | v2 plugin-options and v1 agent forms both parse from the same select.json tiers | integration | `uv run pytest tests/test_consumer_recipes.py::test_config_forms_agree "tests/test_consumer_recipes.py::test_recipe_runs_verbatim[v1-agent-config]" "tests/test_consumer_recipes.py::test_recipe_runs_verbatim[v2-plugin-options]" -x` | ✅ | ✅ green |
| W0-render | 05-02 | 0 | REQ-008 / regression | T-05-01 | Renderer handles `model_id: null` without printing `None` | unit | `uv run pytest tests/test_render_issue.py::test_render_analysis_placeholders_a_null_free_pick -x` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_build_free_matrix.py` — builder unit/contract tests (all SC1/SC2 behaviors + workflow text)
- [x] `tests/test_consumer_recipes.py` — marker extraction + verbatim `bash`/`jq` execution + per-recipe assertions
- [x] `tests/fixtures/recipe/select.json` — plans.go tiers/fallbacks: 3-element chain, 1-element chain, absent fallbacks
- [x] `tests/fixtures/recipe/free-matrix.json` — `zdr_eligible` true/false/null, `model_id: null` failure row, `trains_on_data` true beside `zdr` true
- [x] `scripts/free_matrix_contract.jq` — checked-in gate executed by both CI and pytest (the checked-in-gate option was chosen)
- [x] `jq` guard: `pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")` (jq is present locally and in CI)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Published-site rendering of the new matrix columns | REQ-008 | Visual review of the Docsify page | Inspect the data page after a deploy |

*All other phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-22

---

## Reconciliation Notes

- Executed coverage was re-run on 2026-12-22: the phase test files
  (`tests/test_build_free_matrix.py`, `tests/test_consumer_recipes.py`,
  `tests/test_render_issue.py`) gave 49 passed, and the full offline suite gave
  572 passed, 18 skipped. `jq` is installed, so no recipe or gate test skipped.
- No genuine gap required a new test: every REQ-008 success criterion (SC1a/b/c,
  SC2, SC3a/b, SC4) has a passing behavioral test. `05-VERIFICATION.md` independently
  scores 18/18 must-haves verified.
- One manual-only item (published-site rendering) stays manual by nature and does not
  block the requirement; the artifact bytes it renders are covered by the contract gate.
