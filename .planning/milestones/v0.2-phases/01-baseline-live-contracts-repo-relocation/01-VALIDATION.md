---
phase: "01"
slug: "baseline-live-contracts-repo-relocation"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-17"
validated: "2026-12-22"
---

# Phase 01 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Detail sourced from `01-RESEARCH.md` ## Validation Architecture.
>
> **Reconciled 2026-12-22 against the executed phase** (plans 01-01/01-02/01-03,
> their SUMMARYs, `01-VERIFICATION.md`, `01-UAT.md`). Every draft row was
> re-checked against the current tree; the map now covers all three plans, and
> one genuine gap was filled with a committed offline test
> (`tests/test_live_contract_workflow.py`).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=9.0.0, ruff >=0.15.0 (dev group, `pyproject.toml`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_aa_failure_issue.py tests/test_issue_monitor.py tests/test_baseline_golden.py tests/test_refresh_test_fixtures.py tests/test_live_contract_workflow.py -q` |
| **Full suite command** | `uv run pytest -q && uv run ruff check && uv run ruff format --check .` |
| **Estimated runtime** | quick: ~0.2s (40 passed) · full: ~6s (567 passed, 18 skipped; measured 2026-12-22) |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run `uv run pytest -q && uv run ruff check && uv run ruff format --check .`
- **Before `/gsd-verify-work`:** Full suite must be green, V0 D-08 smoke recorded, REQ-009 verification outputs recorded
- **Max feedback latency:** 120 seconds (measured: quick 0.2s, full ~6s)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Secure Behavior / Truth | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|--------------------------|-----------|-------------------|-------------|--------|
| 01-W0-V0 | 01 | 0 | REQ-001 (D-01/D-08) | Failed live job never replaces last-good deploy; job red while workflow green | workflow smoke (manual/API, one-off) | `gh api repos/ogmodev/ogmo/actions/runs/<RUN_ID>/jobs` + `gh run view <RUN_ID>` + publish run list | ✅ recorded — runs 50111671256 (persistent), 50111981345 (retry), re-proved 50113098864/50113317860/50113617171; post-merge green-live trigger 50159868419 | ✅ green (manual evidence; red-live publish leg N/A off-main by recorded human decision, tracked in `deferred-items.md`) |
| 01-01-01 | 01 | 1 | REQ-001 / SC1 | Hardened live-tests wiring: job-level CoE, exact command, retry, artifact, outputs, monitor-live, optimize gating | offline workflow-structure + unit | `uv run pytest tests/test_live_contract_workflow.py tests/test_docsify_pages.py -q` | ✅ `tests/test_live_contract_workflow.py` (5 tests, added at reconciliation) | ✅ green |
| 01-01-02 | 01 | 1 | REQ-001 / SC2 | Exit 4 stays neutral on PR, exit 1 real; publish gates unchanged | unit | `uv run pytest tests/test_docsify_pages.py::test_pareto_check_conclusions_and_non_fatal_api_failure tests/test_cli.py::test_cli_transient_aa_error_exits_four tests/test_cli.py::test_cli_real_aa_error_exits_one -q` | ✅ existing | ✅ green |
| 01-01-03 | 01 | 1 | REQ-001 (D-03) | Retry absorbs one transient failure without failing job or opening issue | workflow smoke (inject fail-then-pass) | dispatch 50111981345 (Live Contract Tests job `success`) | ✅ recorded | ✅ green (manual evidence) |
| 01-01-04 | 01 | 1 | REQ-001 (D-02/D-04/D-07) | Issue body carries run link + FAILED nodeids; close-on-recovery; AA behaviour unchanged | monitor unit (fake `gh`) | `uv run pytest tests/test_issue_monitor.py tests/test_aa_failure_issue.py -q` | ✅ existing (15 live-mode + 4 AA guardrail) | ✅ green |
| 01-01-05 | 01 | 1 | REQ-009 / SC3 | No hardcoded owner in fixture refresh; origin-derived only | unit + one-off evidence | `uv run pytest tests/test_refresh_test_fixtures.py -q`; recorded one-off commands in `01-03-SUMMARY.md` | ✅ existing | ✅ green |
| 01-01-06 | 01 | 1 | SC4 | Baseline golden + runtime-deps lock | golden test | `uv run pytest tests/test_baseline_golden.py -q` | ✅ existing (3 tests) | ✅ green |
| 01-02-01 | 02 | 2 | REQ-001 (D-08) | Publish gate byte-untouched; conclusion + docs-site artifact gates intact (primary path) | structure + recorded evidence | `uv run pytest tests/test_docsify_pages.py -q`; `git diff HEAD -- .github/workflows/publish-pages.yml` (0 lines) | ✅ existing | ✅ green |
| 01-02-02 | 02 | 2 | REQ-001 (D-02/D-06) | Single-issue update, recovery close, push no-op | integration smoke (manual) + offline anchor | `uv run pytest tests/test_issue_monitor.py -q`; dispatches A/B/C (50113098864 / 50113317860 / 50113617171) | ✅ offline; live main leg deferred | ✅ green (offline; issue open/update/close live legs justified manual-only below) |
| 01-03-01 | 03 | 1 | REQ-001 / SC4 | Golden tiers, schema_version 1, 14-key lock, deps lock | golden test | `uv run pytest tests/test_baseline_golden.py -q` | ✅ existing (3 tests) | ✅ green |
| 01-03-02 | 03 | 1 | REQ-009 | Relocation verified-and-closed: zero old slug, canonical URLs, Pages origin, origin-derived refresh, identity unchanged, origin-less edge fails loudly | unit + one-off evidence | `uv run pytest tests/test_refresh_test_fixtures.py -q`; seven recorded checks in `01-03-SUMMARY.md` | ✅ existing | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_baseline_golden.py` — SC4 fixture golden (schema_version 1, go tiers heavy=`india-4`, balanced/light=`tango-free`, free=`sierra-free`) + runtime-deps lock
- [x] Live-mode monitor tests (`tests/test_issue_monitor.py`) — D-02/D-07, AA guardrail file untouched
- [x] V0 D-08 smoke procedure executed and recorded in `01-01-SUMMARY.md` / `01-02-SUMMARY.md` (job conclusion, workflow conclusion, publish trigger, artifact presence, retry behaviour)
- [x] `tests/test_live_contract_workflow.py` (added at reconciliation) — offline lock on job-level CoE, retry/PIPESTATUS, artifact-before-fail ordering, monitor-live wiring, optimize gating

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions | Status |
|----------|-------------|------------|-------------------|--------|
| Job-level continue-on-error renders red check while workflow concludes success and publish-pages still deploys | REQ-001 (D-08) | GitHub Actions live semantics; publish-pages `workflow_run` filters `branches: [main]` | Conclusion semantics proved live (run 50111671256: job failure, workflow success, docs-site present). Red-live deploy trigger: on first scheduled main run with a red Live Contract Tests job, confirm a Publish Pages run deploys that cycle's docs-site artifact. Green-live trigger already proved post-merge (run 50159868419) | ⏸ deferred (main-branch follow-up, `deferred-items.md`) |
| Retry fail-then-pass yields job success, no issue | REQ-001 (D-03) | Requires live GitHub runner | Dispatch 50111981345: Live Contract Tests `success`, no issue opened | ✅ recorded |
| Monitor-live issue open/update/close on main | REQ-001 (D-02) | `monitor-live` guarded to `refs/heads/main` | On first persistent live failure on main: one open `live-contract-failure` issue with FAILED lines + run URL; on next passing run: recovery comment + close. Offline lifecycle proven by `tests/test_issue_monitor.py` (15 tests) | ⏸ deferred (main-branch follow-up, `deferred-items.md`) |
| Pages serves from ogmodev/ogmo origin | REQ-009 | External service state | `gh api repos/ogmodev/ogmo/pages --jq .html_url` → `https://ogmo.dev/ogmo/`; published `schema_version` parsed from full payload → 1 | ✅ recorded |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies (manual smoke rows carry recorded live evidence)
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s (measured ~6s full gate)
- [x] `nyquist_compliant: true` set in frontmatter

**Verdict: COMPLIANT** — every requirement (REQ-001, REQ-009) has automated offline coverage for its scriptable surface; the two remaining live legs (red-live publish trigger, monitor-live issue lifecycle on main) are manual-only, justified by the `refs/heads/main` guards, recorded as deferred follow-ups, and never counted as passing. No gap is red or escalated.

**Approval:** validated 2026-12-22
