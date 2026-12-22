---
phase: "2"
slug: "capabilities-end-to-end"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-18"
validated: "2026-12-22"
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
>
> **Reconciled 2026-12-22 against the executed phase** (plans 02-01…02-04, their
> SUMMARYs, `02-VERIFICATION.md`). Every draft row was re-run against the current
> tree. Four draft `-k` expressions (`capabilities_alone`, `free_pool_capability`,
> `prefer_capability`, `capability_table`) selected **zero** tests because the
> executed tests were named differently; they are remapped below to the real
> node IDs that prove the same behavior. No behavior was found uncovered, so no
> new test was needed. All rows are green.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=9.0.0, ruff >=0.15.0 (dev group, `pyproject.toml`); Python 3.15.3 at reconciliation |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_ingest.py tests/test_engine.py -x -q` (225 passed, ~0.5s) |
| **Full suite command** | `uv run pytest -q && uv run ruff check && uv run ruff format --check .` |
| **Estimated runtime** | quick ~0.5s · full ~6s (572 passed, 18 skipped, measured 2026-12-22) |

---

## Sampling Rate

- **After every task commit:** Run the targeted test file(s) for that task (`-x -q`)
- **After every plan wave:** Run `uv run pytest -q && uv run ruff check && uv run ruff format --check .`
- **Before `/gsd-verify-work`:** Full suite green (plus `uv run ruff format --check .`)
- **Max feedback latency:** 90 seconds (measured full gate ~6s)

---

## Per-Task Verification Map

Task IDs map to the executed plan tasks (`02-<plan>.<task>`); the draft row label is kept in parentheses for traceability. Every command below was run on 2026-12-22 against this tree.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior / Truth | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-------------------------|-----------|-------------------|-------------|--------|
| 02-01.1 (W0-ingest) | 01 | 1 | REQ-002 | T-02-01 | Malformed upstream capability payloads tolerated, never coerced | unit | `uv run pytest tests/test_ingest.py -k "catalogue_capabilities" -x -q` (2 passed) | ✅ `test_catalogue_capabilities_extraction`, `test_catalogue_capabilities_malformed_values_ignored` | ✅ green |
| 02-01.1 (W0-mdev) | 01 | 1 | REQ-002 | T-02-01 | models.dev flat bools, `{supported}` reasoning, `attachment` ignored | unit | `uv run pytest tests/test_ingest.py -k "models_dev_capabilities or models_dev_attachment" -x -q` (2 passed) | ✅ `test_models_dev_capabilities_extraction`, `test_models_dev_attachment_is_not_vision` | ✅ green |
| 02-02.3 (W0-merge) | 02 | 2 | REQ-002 | T-02-02 | Catalogue `false` preserved over models.dev `true` | unit | `uv run pytest tests/test_ingest.py -k "merge_capabilities" -x -q` (1 passed) | ✅ `test_merge_capabilities_catalogue_wins_over_models_dev` | ✅ green |
| 02-01.1–2 (W0-snapshot) | 01 | 1 | REQ-002 | T-02-05 | Pre-capability v4 snapshot loads; roundtrip keeps fields; lax values rejected | integration | `uv run pytest tests/test_ingest.py -k "snapshot_lifecycle or snapshot_rejects_lax" -x -q` (4 passed) | ✅ three lifecycle tests + `test_snapshot_rejects_lax_capability_values` | ✅ green |
| 02-02.1 / 02-03.1 (W0-explain) | 02, 03 | 2, 3 | REQ-002 | T-02-05 | `explanations.<tier>` always has the four keys, `null` preserved; `max_output == limit.output`; run-settings lines echo the gates | unit | `uv run pytest tests/test_formatters.py -k "explain_tiers or render_run_settings_lines_shows_capability" -x -q` (7 passed) | ✅ | ✅ green |
| 02-03.1 (W0-modelsjson) | 03 | 3 | REQ-002 | T-02-05 | `models.json` rows always carry the keys + `max_output` | integration | `uv run pytest tests/test_render_issue.py -k "models" -x -q` (3 passed) | ✅ `test_models_rows_carry_capabilities` (+ health rows) | ✅ green |
| 02-03.2 (W0-diff) | 03 | 3 | REQ-002 | T-02-05 | `diff` across boundary reports `(None, True/False)` without version rejection | integration | `uv run pytest tests/test_diff.py -k "capability" -x -q` (2 passed) | ✅ boundary test + detect/render test | ✅ green |
| 02-01.1 / 02-02.1 (W0-gate) | 01, 02 | 1, 2 | REQ-003 | T-02-03 | Gate matrix: `false`/`null`/missing × each flag excludes; `true` passes; a gated-empty pool is not an AA failure | unit | `uv run pytest tests/test_engine.py -k "capability" -x -q` (9 passed) | ✅ matrix, all-flags, no-flag, free pool, prefer, emptied-pool classification | ✅ green |
| 02-02.1 (W0-alone) | 02 | 2 | REQ-003 | T-02-03 | No flag ⇒ capability data alone excludes nothing | unit | `uv run pytest tests/test_engine.py::test_capability_gate_no_flag_excludes_nothing -x -q` (1 passed) | ✅ draft `-k capabilities_alone` selected zero → remapped | ✅ green |
| 02-02.1 (W0-free) | 02 | 2 | REQ-003 | T-02-03 | Free pool shares the gate | unit | `uv run pytest tests/test_engine.py::test_capability_gate_free_pool -x -q` (1 passed) | ✅ draft `-k free_pool_capability` selected zero → remapped | ✅ green |
| 02-02.1 / 02-03.2 (W0-prefer) | 02, 03 | 2, 3 | REQ-003 | T-02-03 / T-02-08 | `--prefer` cannot bypass; the warning names the capability cause | unit + integration | `uv run pytest tests/test_engine.py::test_capability_gate_prefer_cannot_bypass tests/test_cli.py::test_prefer_capability_excluded_warns_named_reason -x -q` (2 passed) | ✅ draft `-k prefer_capability` selected zero → remapped | ✅ green |
| 02-02.1 (W0-cli) | 02 | 2 | REQ-003 | T-02-03 | CLI flags echo in `settings`, named reasons in `excluded`, capability-empty pool not transient AA | integration | `uv run pytest tests/test_cli.py -k "require_vision or require_tools_and_reasoning or prefer_capability or capability_gate_empty" -x -q` (4 passed) | ✅ | ✅ green |
| 02-03.2 (W0-table) | 03 | 3 | REQ-003 | T-02-05 | `--explain` table shows tri-state columns (`?` distinct from `no`) | integration | `uv run pytest tests/test_formatters.py::test_select_table_capability_columns -x -q` (1 passed) | ✅ draft `-k capability_table` selected zero → remapped | ✅ green |
| 02-02.1 (W0-golden) | 02 | 2 | Both | T-02-05 | Baseline golden updated for settings keys | regression | `uv run pytest tests/test_baseline_golden.py -x -q` (3 passed) | ✅ `SETTINGS_KEYS` contains the three `require_*` keys | ✅ green |
| 02-04.1 (docs) | 04 | 4 | Both | T-02-10 | Reference docs name every published key | doc-token gate | `grep -q -- '--require-vision' docs/reference/cli.md && grep -q 'require_vision' docs/reference/outputs.md && grep -Eq 'max_output([^_]|$)' docs/reference/outputs.md && grep -q 'structured_output' docs/reference/outputs.md` (all present) | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] Capability fixture shapes — **superseded**: capability shapes are built as synthetic inline payloads in the tests (SC4 conflict included, in `test_merge_capabilities_catalogue_wins_over_models_dev`). The shared fixtures `tests/fixtures/catalogue_http.json` / `models_dev.json` intentionally carry no capability keys so unrelated tests cannot shift (CONTRIBUTING: no raw catalogue committed; 02-02 task 3 decision).
- [x] `tests/test_ingest.py` extraction/merge/absence tests (`test_catalogue_capabilities_extraction`, `test_models_dev_capabilities_extraction`, `test_structured_output_absent_is_null`, `test_merge_capabilities_catalogue_wins_over_models_dev`, malformed-value and attachment tests)
- [x] `tests/test_engine.py` gate matrix, free-pool and `--prefer` tests (`test_capability_gate_matrix`, `test_capability_gate_matrix_all_flags`, `test_capability_gate_free_pool`, `test_capability_gate_prefer_cannot_bypass`)
- [x] `tests/test_formatters.py` explanation/table/settings tests (`test_explain_tiers_capability_keys`, `test_explain_tiers_structured_output_key`, `test_explain_tiers_max_output_alias`, `test_explain_tiers_all_tiers_have_keys`, `test_select_table_capability_columns`, `test_render_run_settings_lines_shows_capability_gates`)
- [x] `tests/test_render_issue.py` `models.json` projection test (`test_models_rows_carry_capabilities`)
- [x] `tests/test_diff.py` boundary capability-change test (`test_diff_reports_capability_change_across_milestone_boundary`)
- [x] `tests/test_cli.py` end-to-end flag/settings/excluded tests (`test_require_vision_excludes_unproven`, `test_require_tools_and_reasoning_flags_echo_and_exclude`, `test_prefer_capability_excluded_warns_named_reason`, `test_cli_capability_gate_empty_pool_is_not_transient_aa`)
- [x] `tests/test_baseline_golden.py` `SETTINGS_KEYS` update (contains `require_vision`, `require_tools`, `require_reasoning`)
- [x] Docs: `docs/reference/cli.md`, `docs/reference/outputs.md` (settings, explanations, models.json, diff fields)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions | Status |
|----------|-------------|------------|-------------------|--------|
| Live upstream capability shapes | REQ-002 | Upstream payloads evolve without versioned contracts | Optional `OCGO_LIVE=1` live contract run (`tests/live/test_contract.py`); structural invariants only. Not run during this reconciliation (needs network + real sources); the offline strict-bool ingest tests cover every recorded shape. | ⏸ optional (env-gated) |

*All other phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s (measured full gate ~6s)
- [x] `nyquist_compliant: true` set in frontmatter

**Verdict: COMPLIANT** — REQ-002 and REQ-003 each have passing behavioral coverage at every seam the phase shipped: ingest extraction/merge (tri-state, malformed shapes, catalogue precedence), v4 snapshot compatibility and round-trip, fail-closed gates in both filter paths (matrix over every flag, free pool, `--prefer` bypass), CLI settings/exclusion reasons, and every consumer projection (explanations + `max_output` alias, models.json null preservation, diff boundary changes, `--explain` table columns, `--prefer` warning). Reconciliation re-ran every draft row: four `-k` expressions matched zero tests and were remapped to the actual node IDs proving the same behavior; nothing was red and no new test was required. The only non-automated item is the optional live upstream-shape check, which stays manual and is not counted as passing.

**Approval:** validated 2026-12-22
