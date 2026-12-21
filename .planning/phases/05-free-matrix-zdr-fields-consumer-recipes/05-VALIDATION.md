---
phase: "5"
slug: "free-matrix-zdr-fields-consumer-recipes"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-21"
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

Task IDs are filled by the planner; requirement-level rows come from `05-RESEARCH.md` § Validation Architecture.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| W0-shape | 05-0x | 0 | REQ-008 / SC1a | T-05-01 | Four rows, bare array, every row has the 7 keys incl. failure rows | unit | `uv run pytest tests/test_build_free_matrix.py::test_rows_shape -x` | ❌ W0 | ⬜ pending |
| W0-tristate | 05-0x | 0 | REQ-008 / SC1b | T-05-02 | `zdr_eligible` is True/False/None passthrough, never coerced | unit | `uv run pytest tests/test_build_free_matrix.py::test_tristate_passthrough -x` | ❌ W0 | ⬜ pending |
| W0-workflow | 05-0x | 0 | REQ-008 / SC1c | T-05-01 | `jq` loop gone from `run-optimizer.yml`; builder invoked; gate present | contract | `uv run pytest tests/test_build_free_matrix.py::test_workflow_uses_builder -x` | ❌ W0 | ⬜ pending |
| W0-failure | 05-0x | 0 | REQ-008 / SC2 | T-05-01 | Failure rows all-null; no `"Error"`/`"None"` in any ZDR field | unit | `uv run pytest tests/test_build_free_matrix.py::test_failure_rows_are_null -x` | ❌ W0 | ⬜ pending |
| W0-chain | 05-0x | 0 | REQ-008 / SC3a | T-05-03 | Chain recipe lists primary first then fallbacks in order | integration | `uv run pytest "tests/test_consumer_recipes.py::test_recipe_verbatim[fallback-chain]" -x` | ❌ W0 | ⬜ pending |
| W0-zdronly | 05-0x | 0 | REQ-008 / SC3b | T-05-02 | ZDR-only recipe returns only `zdr_eligible == true` rows | integration | `uv run pytest "tests/test_consumer_recipes.py::test_recipe_verbatim[zdr-only]" -x` | ❌ W0 | ⬜ pending |
| W0-v2v1 | 05-0x | 0 | REQ-008 / SC4 | T-05-03 | v2 plugin-options and v1 agent forms both parse from the same select.json tiers | integration | `uv run pytest "tests/test_consumer_recipes.py::test_recipe_verbatim" -x` | ❌ W0 | ⬜ pending |
| W0-render | 05-0x | 0 | REQ-008 / regression | T-05-01 | Renderer handles `model_id: null` without printing `None` | unit | `uv run pytest tests/test_render_issue.py -x` | ✅ (extend) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_build_free_matrix.py` — builder unit/contract tests (all SC1/SC2 behaviors + workflow text)
- [ ] `tests/test_consumer_recipes.py` — marker extraction + verbatim `bash`/`jq` execution + per-recipe assertions
- [ ] `tests/fixtures/recipe/select.json` — plans.go tiers/fallbacks: 3-element chain, 1-element chain, absent fallbacks
- [ ] `tests/fixtures/recipe/free-matrix.json` — `zdr_eligible` true/false/null, `model_id: null` failure row, `trains_on_data` true beside `zdr` true
- [ ] `scripts/free_matrix_contract.jq` (if the checked-in-gate option is chosen)
- [ ] `jq` guard: `pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")` (jq is present locally and in CI)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Published-site rendering of the new matrix columns | REQ-008 | Visual review of the Docsify page | Inspect the data page after a deploy |

*All other phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 90s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
