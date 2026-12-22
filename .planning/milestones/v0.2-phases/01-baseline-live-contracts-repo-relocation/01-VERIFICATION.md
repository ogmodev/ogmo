---
phase: 01-baseline-live-contracts-repo-relocation
verified: 2026-12-22T17:10:34Z
status: passed
score: 14/16 must-haves verified
covered_files: [".github/workflows/publish-pages.yml", ".github/workflows/run-optimizer.yml", ".planning/phases/01-baseline-live-contracts-repo-relocation/01-01-PLAN.md", ".planning/phases/01-baseline-live-contracts-repo-relocation/01-01-SUMMARY.md", ".planning/phases/01-baseline-live-contracts-repo-relocation/01-02-PLAN.md", ".planning/phases/01-baseline-live-contracts-repo-relocation/01-02-SUMMARY.md", ".planning/phases/01-baseline-live-contracts-repo-relocation/01-03-PLAN.md", ".planning/phases/01-baseline-live-contracts-repo-relocation/01-03-SUMMARY.md", "pyproject.toml", "scripts/aa_failure_issue.py", "scripts/pareto_check.py", "scripts/refresh_test_fixtures.py", "tests/test_aa_failure_issue.py", "tests/test_baseline_golden.py", "tests/test_issue_monitor.py"]
covered_digest: "v4:sha256:3315375053ade5b18696272c3bdbf87a209a29f3f25016665a180b084eeb7ab4"
behavior_unverified: 2
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 14/16
  gaps_closed: []
  gaps_remaining: []
  regressions: []
deferred: # Acknowledged standing-watch proofs, not later-phase work and not gaps
  - truth: "Publish Pages still deploys the cycle's docs-site artifact when the Live Contract Tests job is red (D-08 publish leg)"
    addressed_in: "Post-merge standing watch on main"
    evidence: "publish-pages.yml filters branches:[main]; the trigger leg was proven on main for the green-live case (Publish Pages 50159868419 <- Run Optimizer 50159520078) but the red-live case needs a natural live failure"
  - truth: "monitor-live opens/updates exactly one live-contract-failure issue and closes it with a recovery comment on main (D-02)"
    addressed_in: "Post-merge standing watch on main"
    evidence: "monitor-live requires refs/heads/main; it executed live on main as a healthy no-op (run 50159520078, job success, zero issues); open/update/close legs need a natural persistent live failure"
behavior_unverified_items:
  - truth: "A persistent live-contract failure still deploys that cycle's optimize output via publish-pages.yml (workflow_run.conclusion == 'success' gate + docs-site artifact check) even when the Live Contract Tests job is red (D-08 publish leg)"
    test: "On the first scheduled main run whose Live Contract Tests job is red, list Publish Pages workflow_run runs for that Run Optimizer run and confirm a Pages deploy of that cycle's docs-site artifact"
    expected: "A Publish Pages run triggered by that completed Run Optimizer run deploys the docs-site artifact uploaded that cycle, despite the red live job"
    why_human: "publish-pages.yml filters workflow_run branches:[main], so no branch dispatch can exercise the trigger; the conclusion semantics were proved live (run 50111671256: job failure, workflow success) and both gates are present in code, but the trigger-to-deploy leg with a red live job has never executed"
  - truth: "A persistent live failure opens or updates exactly one live-contract-failure issue carrying the failing nodeids and the run URL, and closes it with a comment on recovery — exercised live on main (D-02)"
    test: "On the first persistent live failure on main, confirm exactly one open live-contract-failure issue exists carrying the FAILED/ERROR lines and run URL; on the next passing scheduled run confirm it is closed with a recovery comment"
    expected: "One open issue after the failing run (edited in place with preserved Started-failing timestamp on repeats), zero open issues and a recovery comment after the passing run"
    why_human: "monitor-live is guarded to refs/heads/main, so branch dispatches record it skipped; the script lifecycle is proven offline by fake-gh tests and the job now runs live on main, but the GitHub open/update/close side effects need a natural persistent failure to observe"
---

# Phase 1: Baseline — Live Contracts & Repo Relocation Verification Report

**Phase Goal:** The scheduled optimizer proves live contracts against the new `ogmodev/ogmo` home, transient AA failures stay neutral, and a failed run never replaces the last-good published JSON.
**Verified:** 2026-12-22T17:10:34Z
**Status:** passed
**Re-verification:** Yes — the initial report (2026-12-17) predates phases 2–6, which edited covered files (`run-optimizer.yml`, `pyproject.toml`, `tests/test_baseline_golden.py`, `scripts/refresh_test_fixtures.py`, docs). Every must-have was re-checked here at HEAD `9a65b62`; `publish-pages.yml`, `scripts/pareto_check.py`, `scripts/aa_failure_issue.py` and `tests/test_issue_monitor.py` are unchanged since the previous report.

## Goal Achievement

### Observable Truths

Roadmap Success Criteria (ROADMAP.md Phase 1, SC1–SC4) merged with PLAN must_haves truths, deduplicated. Evidence was re-derived from the codebase at HEAD and from the GitHub API; SUMMARY claims were treated as hypotheses.

| # | Truth | Status | Evidence |
| --- | ----- | ------ | -------- |
| 1 | Persistent live failure renders the Live Contract Tests job red while the Run Optimizer workflow conclusion stays success (D-08 legs a/b) | ✓ VERIFIED | `run-optimizer.yml:70` job-level `continue-on-error: true` + terminal fail step (lines 141–145); live-tests block unchanged since the initial report. Re-checked via `gh`: run `50111671256` → Live job `failure`, workflow `success`. |
| 2 | Publish leg: red live job still deploys that cycle's optimize output via the conclusion+artifact gates (D-08) | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED (deferred standing watch) | Gates present: `publish-pages.yml:44` (`workflow_run.conclusion == 'success'`, file byte-unchanged vs pre-phase `2188ac1`) and docs-site `has_artifact` check (lines 76–84) feeding the deploy `if:` (line 104). Trigger leg proven on main only for the green-live case (Publish Pages `50159868419` ← Run Optimizer `50159520078`); red-live case unobserved. See Deferred Verification. |
| 3 | Scheduled/dispatch job runs exactly `OCGO_LIVE=1 uv run pytest tests/live -m live` (report flags `-rfE` per WR-06), schedule `0 */2 * * *` or workflow_dispatch only, no Playwright/browser step | ✓ VERIFIED | `run-optimizer.yml:38` cron, `:68` job `if`, `:93` `OCGO_LIVE: "1"`, `:103/:108` `uv run pytest tests/live -m live -rfE`; grep for playwright/browser in the workflow → no hits. |
| 4 | First-attempt-only live failure is retried once in-job and does not fail the job or open an issue; only a second failure does (D-03) | ✓ VERIFIED | Retry block lines 100–111 with `PIPESTATUS[0]` capture; run `50111981345` re-checked via API → Live job `success`, workflow `success`. |
| 5 | Step summary shows only the trimmed FAILED/ERROR list under `## Live contract tests`; full `out/live-tests.txt` uploads as `live-tests-log` (D-04) | ✓ VERIFIED | Lines 117–130 (heading + `^(FAILED|ERROR) ` extraction), upload lines 133–139 (`always()` + hashFiles, retention 7) before the terminal fail step. |
| 6 | Persistent failure opens/updates exactly one `live-contract-failure` issue with failing nodeids + run URL, closes with a comment on recovery (D-02) — live on main | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED (deferred standing watch) | Offline lifecycle fully proven: `tests/test_issue_monitor.py` 16 tests pass; monitor-live wiring present (`run-optimizer.yml:469–496`). Live on main the job executed successfully as a healthy no-op (run `50159520078`, zero issues opened); open/update/close legs await a natural persistent failure. See Deferred Verification. |
| 7 | Generalized monitor serves both modes via `MONITOR_MODE` (default `aa`) and the four existing AA tests pass with unchanged behaviour (D-07) | ✓ VERIFIED | `scripts/aa_failure_issue.py:196–247` (mode resolution; unknown mode no-op); `tests/test_aa_failure_issue.py` 4 tests pass, file unchanged since the phase; monitor-aa invocation unchanged (lines 440–467). |
| 8 | `optimize` keeps `needs: test` only — live-tests never added (D-01) | ✓ VERIFIED | `run-optimizer.yml:147–148` `optimize: needs: test` (no other `needs` on optimize). |
| 9 | Empty/single/skipped edges defined: one FAILED line still opens the issue; success+zero FAILED closes/no-ops; skipped/empty is a no-op (WR-03: empty status + failed job → failure issue) | ✓ VERIFIED | `_main_live` (script lines 131–162) + passing tests `test_live_single_failure_lists_exactly_that_line`, `test_live_failure_with_empty_failures_still_opens`, `test_live_skipped_status_is_a_noop`, `test_live_empty_status_with_failed_job_opens_issue`, `test_live_empty_status_with_skipped_job_is_a_noop`. |
| 10 | Transient AA outage exits `4` and is handled neutrally (dedicated neutral PR check); real failure exits `1` (SC2 / REQ-001) | ✓ VERIFIED | `scripts/pareto_check.py:23` verdict map (`4 → neutral`, else failure), byte-unchanged vs `2188ac1`; `test_pareto_check_conclusions_and_non_fatal_api_failure` passes; PR wiring `pr-ci.yml:229` unchanged. |
| 11 | A failed run never replaces the last-good published JSON (SC2) | ✓ VERIFIED | docs-site upload gated on `optimizer_status == '0'` (`run-optimizer.yml:425`, now also schema success) with terminal fail step (432–438); publish deploy gated on conclusion success + `has_artifact` (`publish-pages.yml:44,76–84,104`). The red-live deploy sub-leg is truth #2 (deferred); the failed-optimize-never-deploys direction is enforced by these gates. |
| 12 | Push events never open or close the live issue (D-06) | ✓ VERIFIED | live-tests `if` excludes push (line 68); monitor-live `if` requires schedule/dispatch on main (lines 471–474); script no-ops on skipped status (passing test). |
| 13 | SC4 baseline golden: `schema_version == 1`, plans `[go, go-plus, go-teams]`, exact go tiers heavy=india-4, balanced=light=tango-free, free=sierra-free (SC4) | ✓ VERIFIED | `tests/test_baseline_golden.py:107–117` asserts schema_version, plan order, tiers for every plan, and per-plan key sets; deps/settings locks were extended additively by later phases and still pass (3 passed, re-run by verifier). |
| 14 | Top-level key set equals exactly the 14-key lock; runtime deps exactly {httpx, pydantic} | ✓ VERIFIED | Key-set lock lines 120–137; tomllib deps lock lines 140–148; `pyproject.toml` runtime deps re-read → `['httpx>=0.28.1,<1', 'pydantic>=2.12.0,<3']`. Both tests pass. |
| 15 | REQ-009 relocation verified-and-closed: zero `dbensmith` hits over README/docs/scripts; canonical `ogmo.dev/ogmo` URLs; github.io only as fork/dynamic template; Pages from new origin; origin-derived refresh with no hardcoded owner; package/CLI/module unchanged; origin-less edge fails loudly | ✓ VERIFIED | All re-run at HEAD: `git grep dbensmith -- README.md docs/ scripts/` → 0 hits (exit 1); canonical counts README 15 / consumer doc 9; `gh api repos/ogmodev/ogmo/pages` → `https://ogmo.dev/ogmo/`; `resolve_snapshot_url()` → `https://ogmodev.github.io/ogmo/snapshot.json`; origin-less probe → `None None` + cannot-resolve SystemExit (exit 1, no fallback URL); `pyproject.toml:2` name unchanged; published select.json `schema_version` = 1 (parsed from full body). |
| 16 | (backstop) Tier and key-set equality in the golden is exact string/code-point equality, no normalization | ✓ VERIFIED | Plain `==` against literal string sets (lines 107–148); grep for `lower()/upper()/casefold/normalize` in the test file → none; the passing tests exercise the equality directly. |

**Score:** 14/16 truths verified (2 present, behavior-unverified as deferred post-deploy standing watches)

### Deferred Verification (Acknowledged Standing-Watch Proofs)

Per the user decision of 2026-12-18 and the PROJECT.md policy "Classify post-deploy proofs as deferred at plan time … never as end-of-phase human gates", these two truths are observable only after merge/deploy on `main`. They are recorded as deferred, not as gaps and not as new findings. Tracked in `deferred-items.md` and STATE.md `## Deferred Verification`.

1. **Publish-trigger leg with a red live job (D-08 publish leg).** Progress since the initial report: on merged main, Run Optimizer `50159520078` (all jobs success, green live) triggered Publish Pages `50159868419`, which deployed its docs-site artifact successfully — the trigger leg is proven for the green-live case. The red-live case still needs a natural live failure and cannot be fabricated without breaking live contracts.
2. **monitor-live issue open/update/close lifecycle on main (D-02).** Progress since the initial report: the Monitor live contract failures job executed live on main for the first time (run `50159520078`, job `success`, healthy no-op, zero issues opened — correct). The open, update-in-place, and recovery-close legs await a natural persistent live failure.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `.github/workflows/run-optimizer.yml` | Hardened live-tests job + monitor-live job | ✓ VERIFIED | Exists, substantive (496 lines), wired (both monitor jobs invoke the script). `verify.artifacts` → valid for all three plans. |
| `scripts/aa_failure_issue.py` | Parameterized monitor (aa default / live) | ✓ VERIFIED | Exists (251 lines), wired by both monitor jobs; offline lifecycle tests pass; unchanged since initial verification. |
| `tests/test_issue_monitor.py` | Offline live-mode fake-gh suite | ✓ VERIFIED | Exists (284 lines, 16 tests), all pass; unchanged since initial verification. |
| `.github/workflows/publish-pages.yml` | Conditional Pattern 6 fallback only; otherwise untouched | ✓ VERIFIED | Zero diff vs pre-phase `2188ac1` (primary path, V0 verdict); conclusion + artifact gates intact. |
| `tests/test_baseline_golden.py` | Offline golden (tiers/key-set/deps locks) | ✓ VERIFIED | Exists, extended additively by later phases, 3 tests pass. |

### Key Link Verification

`verify.key-links` at HEAD: 01-01 → 2/3 verified, 01-02 → 1/2 verified, 01-03 → valid. The two unverified links are the cross-workflow links, reported as "Target not referenced in source" — a literal-reference false negative, since workflows never name each other; the wiring is GitHub event semantics, manually verified below. They are **not** counted as unwired.

| From | To | Via | Status | Details |
| ---- | ---- | --- | ------ | ------- |
| run-optimizer.yml | publish-pages.yml | Job-level CoE keeps workflow conclusion success → publish gate deploys | ✓ WIRED (manual) | live-tests CoE (line 70) + publish gate (`publish-pages.yml:44`); empirically proved by run `50111671256` (job failure, workflow success) and green-live trigger `50159868419`. Red-live deploy leg = deferred truth #2. |
| run-optimizer.yml | publish-pages.yml | Deploy rests on docs-site artifact (uploads only on optimizer_status==0) | ✓ WIRED (manual) | Upload gate line 425; publish `has_artifact` gate lines 76–84/104. Same tool false negative. |
| run-optimizer.yml | scripts/aa_failure_issue.py | monitor-live env MONITOR_MODE=live, LIVE_STATUS/LIVE_FAILURES/RUN_URL/GH_TOKEN | ✓ WIRED | Lines 486–496; tool verified. |
| run-optimizer.yml | scripts/aa_failure_issue.py | monitor-aa invocation unchanged (default mode) | ✓ WIRED | Lines 457–467, no MONITOR_MODE; tool verified. |
| tests/test_baseline_golden.py | tests/fixtures/live_snapshot.json | snap_path fixture; never fetches live | ✓ WIRED | Tool verified; fixture exists and test source has no network fetch. |
| scripts/refresh_test_fixtures.py | tests/fixtures/live_snapshot.json | resolve_snapshot_url origin derivation is the only refresh source | ✓ WIRED | Tool verified; resolver re-run by verifier. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| live-tests step → job outputs | live_status / live_failures | Final-attempt pytest log (`grep -E '^(FAILED\|ERROR) ' "$attempt_log"`) via GITHUB_OUTPUT heredoc | Yes — real pytest output; artifacts from dispatch runs contained the injected FAILED lines | ✓ FLOWING |
| monitor-live → issue body | LIVE_FAILURES / RUN_URL | needs.live-tests.outputs → env → `_live_issue_body` → `--body-file -` stdin | Yes (offline-proven; live main side effects = deferred truth #6) | ✓ FLOWING (offline) |
| Golden test → fixture | snap_path | tests/conftest.py fixture round-trip of frozen live_snapshot.json | Yes — frozen fixture, no live fetch | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Red job + green workflow (D-08 a/b) | `gh run view 50111671256` + jobs API | workflow `success`, live job `failure` | ✓ PASS |
| Fail-then-pass retry absorbed (D-03) | `gh run view 50111981345` + jobs API | workflow `success`, live job `success` | ✓ PASS |
| Monitor lifecycle + AA guardrail + golden | `uv run pytest tests/test_baseline_golden.py tests/test_issue_monitor.py tests/test_aa_failure_issue.py -q` | 23 passed | ✓ PASS |
| Full suite, zero regressions (SC1) | `uv run pytest -q` | 572 passed, 18 skipped (skips are env-gated live/browser tests) | ✓ PASS |
| Lint (SC1) | `uv run ruff check` | All checks passed | ✓ PASS |
| Format | `uv run ruff format --check .` | 91 files already formatted (previous planning-md warning closed: `pyproject.toml` now excludes `.planning`) | ✓ PASS |
| Pareto exit-4 neutrality (SC2) | `uv run pytest tests/test_docsify_pages.py -q -k pareto` | 1 passed | ✓ PASS |
| Relocation (SC3) | slug grep, canonical grep, Pages API, resolver, origin-less probe (truth #15) | 0 hits; ogmo.dev Pages; origin-derived URL; loud failure | ✓ PASS |
| Publish trigger, red-live case (D-08) | standing watch on main | not observable from branch | ? DEFERRED |
| monitor-live open/update/close (D-02) | standing watch on main | job runs on main; lifecycle legs await natural failure | ? DEFERRED |

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes exist or are declared by the plans — Step 7c not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| REQ-001 | 01-01, 01-02, 01-03 | Scheduled live run executes the exact command; failures surface in summary; transient AA exit 4 neutral; failed run never replaces last-good; ruff+pytest green, zero regressions | ✓ SATISFIED (two post-deploy live legs deferred by decision, truths #2/#6) | Truths #1–#14; full suite 572 passed; ruff check and format clean. |
| REQ-009 | 01-03 | Verify-and-close ogmodev/ogmo relocation; canonical URLs; zero dbensmith; Pages from new origin; origin-derived refresh; package identity unchanged | ✓ SATISFIED | Truth #15 — every check independently re-run by the verifier at HEAD. |

Traceability cross-check: REQUIREMENTS.md maps REQ-001 + REQ-009 to Phase 1; both appear in PLAN frontmatter (01-01: REQ-001; 01-02: REQ-001; 01-03: REQ-001+REQ-009). No orphaned requirements. No requirement ID unaccounted.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_issue_monitor.py | REQ-001 | 16 | 0 | No — fake-gh records calls; assertions on call sequences/bodies | Behavioral (multi-step lifecycle) | ✓ |
| tests/test_aa_failure_issue.py | REQ-001 (D-07 guardrail) | 4 | 0 | No | Behavioral | ✓ (file untouched since phase) |
| tests/test_baseline_golden.py | REQ-001 (SC4) | 3 | 0 | No — expected tiers/key-sets are hand-locked literals, not computed from the SUT; publish flags derived from the workflow but asserted equal to the locked set | Value (exact equality) | ✓ |

**Disabled tests on requirements:** 0 in linked files (the 18 suite skips are env-gated live/browser tests, pre-existing design).
**Circular patterns detected:** 0. **Insufficient assertions:** 0.

### Decision Coverage

Carried forward from the initial verification: all 8 CONTEXT.md decisions (D-01…D-08) are honored by shipped artifacts. The `decision-coverage-verify` verb now reports `CONTEXT.md missing` because the phase file is named `01-CONTEXT.md` (prefix mismatch) — the gate is non-blocking and no must-have depends on it; decisions were manually cross-checked above (truths #1–#12 map to D-01…D-08).

### Prohibitions (judgment-tier — LLM-judge verdicts, human review recommended)

| # | Prohibition | Judge verdict | Basis |
| - | ----------- | ------------- | ----- |
| P1 (01-01) | MUST NOT swallow a persistent live failure as green-only warning with no tracked issue | Satisfied in code; live issue leg deferred (truth #6) | Red job proved live; monitor+issue lifecycle wired and offline-proven |
| P2 (01-01) | MUST NOT couple publishing to the live check | Satisfied | `optimize.needs` = test only; publish artifact gate intact |
| P3 (01-01) | MUST NOT create one issue per failed run | Satisfied | List-by-label limit 1, edit-or-create (script lines 62–84, 179–192); tests pass |
| P4 (01-02) | MUST NOT let a red live check replace/block/corrupt the last-good deploy | Satisfied in code; deploy leg deferred (truth #2) | Conclusion + artifact gates present and byte-unchanged |
| P5 (01-02) | MUST NOT report transient exit 4 as failure or exit 1 as neutral | Satisfied | `pareto_check.py:23` + dedicated test; file byte-unchanged |
| P6 (01-03) | MUST NOT hardcode an owner/repo/domain into fixture-refresh derivation | Satisfied | Dynamic f-string derivation only (line 32); origin-less probe fails loudly |
| P7 (01-03) | MUST NOT silently re-baseline the golden in CI | Satisfied | Golden has no fetch/refresh path; no workflow runs the refresh script |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| scripts/aa_failure_issue.py | 122 | IN-02 (info, deferred by disposition): trimmed failure text inserted raw into the public issue body, no fence/truncation | ℹ️ Info | Cosmetic markdown-breakage risk in the issue body only; IN-01 (duplicate test) likewise deferred. Both recorded in `01-REVIEW-DISPOSITION.md`; neither blocks the goal. |

No debt markers (TBD/FIXME/XXX/TODO/HACK) in any phase-modified source file. No stubs: no empty handlers, no static returns — the monitor branches on real env signals and the golden asserts exact values. The planning-md ruff-format warning from the initial report is closed at HEAD.

### Gaps Summary

No gaps. All branch-observable must-haves verify at HEAD `9a65b62`. The only outstanding items are the two post-deploy standing-watch proofs (red-live publish trigger; monitor-live issue open/update/close on main), which the user has acknowledged as deferred, tracked in `deferred-items.md` and STATE.md `## Deferred Verification`, and listed above under Deferred Verification. No blocker, no warning-level finding.

---

_Verified: 2026-12-22T17:10:34Z_
_Verifier: the agent (gsd-verifier)_
