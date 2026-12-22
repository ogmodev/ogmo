---
phase: "3"
slug: "status-health-end-to-end"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-19"
validated: "2026-12-22"
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_ingest.py tests/test_engine.py -x -q` |
| **Full suite command** | `uv run pytest` (plus `uv run ruff check` and `uv run ruff format --check`) |
| **Estimated runtime** | ~90 seconds |

---

## Sampling Rate

- **After every task commit:** Run the targeted test file(s) for that task (`-x -q`)
- **After every plan wave:** Run `uv run pytest -q` and `uv run ruff check`
- **Before `/gsd-verify-work`:** Full suite green (plus `uv run ruff format --check`)
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

Task IDs are filled by the planner; requirement-level rows come from `03-RESEARCH.md` § Validation Architecture.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| W0-parse | 03-01 | 0 | REQ-004 | T-03-01 | go-only exact id, state passthrough, unknown on absence/junk, `base` ignored, speed guarded | unit | `uv run pytest tests/test_ingest.py -k status -x` | ✅ | ✅ green (23 passed) |
| W0-degrade | 03-01 | 0 | REQ-004 | T-03-02 | 404/HTML, 5xx, timeout, wrong content-type, invalid JSON ⇒ unavailable, snapshot succeeds | integration | `uv run pytest tests/test_ingest.py -k status_unavailable -x` | ✅ | ✅ green (5 passed) |
| W0-creds | 03-01 | 0 | REQ-004 | T-03-03 | No AA credential header on the status request | unit | `uv run pytest tests/test_ingest.py -k status_no_credentials -x` | ✅ | ✅ green (1 passed) |
| W0-roundtrip | 03-01 | 0 | REQ-004 | T-03-04 | Health/status provenance persists through save/load/cache; old v4 loads | integration | `uv run pytest tests/test_ingest.py -k "status_snapshot_roundtrip or snapshot_lifecycle" -x` | ✅ | ✅ green (4 passed) |
| W0-explain | 03-01 | 0 | REQ-004 | T-03-05 | `explanations.<tier>.health` all seven keys; schema_version stays 1; empty tier included | unit | `uv run pytest tests/test_ingest.py -k status_health_reaches_select_explanation -x` | ✅ | ✅ green (1 passed) |
| W0-modelsjson | 03-03 | 0 | REQ-004 | T-03-05 | `models.json` rows carry health, unknown when unmatched | integration | `uv run pytest tests/test_render_issue.py -k health -x` | ✅ | ✅ green (2 passed) |
| W0-table | 03-03 | 0 | REQ-004 | T-03-05 | `--explain` Health column; unknown distinct from operational | integration | `uv run pytest tests/test_formatters.py -k health_table -x` | ✅ | ✅ green (1 passed) |
| W0-gate | 03-02 | 0 | REQ-005 | T-03-06 | Reason matrix: outage/degraded/unknown × each flag; unknown passes both | unit | `uv run pytest tests/test_engine.py -k health_gate -x` | ✅ | ✅ green (26 passed) |
| W0-paths | 03-02 | 0 | REQ-005 | T-03-06 | Both filter paths agree: pick changes and reasons name the flag | integration | `uv run pytest tests/test_cli.py -k exclude_health -x` | ✅ | ✅ green (2 passed) |
| W0-free | 03-02 | 0 | REQ-005 | T-03-06 | Free pool shares gate; `--prefer` cannot bypass (and warns) | unit | `uv run pytest tests/test_engine.py tests/test_cli.py -k "health_free or health_prefer" -x` | ✅ | ✅ green (2 passed) |
| W0-unavail | 03-02 | 0 | REQ-005 | T-03-02 | Status unavailable + both flags ⇒ selection identical to no flags | integration | `uv run pytest tests/test_cli.py -k status_unavailable_selection -x` | ✅ | ✅ green (1 passed) |
| W0-pareto | 03-04 | 0 | Both | T-03-07 | Health permuted/removed ⇒ identical tiers, BPE, rank, paid picks; speed_tps unchanged | regression | `uv run pytest tests/test_engine.py -k health_non_scoring -x` | ✅ | ✅ green (1 passed) |
| W0-diff | 03-04 | 0 | Both | T-03-07 | `diff` ignores health-only changes | integration | `uv run pytest tests/test_diff.py -k health -x` | ✅ | ✅ green (1 passed) |
| W0-golden | 03-02 | 0 | Both | T-03-05 | Baseline golden `SETTINGS_KEYS` updated | regression | `uv run pytest tests/test_baseline_golden.py -x` | ✅ | ✅ green (3 passed) |
| W0-live | 03-04 | 0 | Both | T-03-01 | Live: status feed reachable, JSON content type, structural keys only | live (opt-in) | `OCGO_LIVE=1 uv run pytest tests/live -m live -k status` | ✅ | ⏭ skip (offline: 1 skipped; needs network + OCGO_LIVE=1) |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky · ⏭ justified skip*

Reconciled 2026-12-22 against the executed phase: every mapped command was re-run and selects ≥1 test. The `W0-live` row is the phase's single manual-only check (upstream feed shape); it is collected and skipped offline, and the live run is exercised by the scheduled workflow, not this audit.

---

## Wave 0 Requirements

- [x] `tests/fixtures/status.json` (synthetic, trimmed): go/payg/free components, a `base` variant, degraded + outage entries, malformed speed, unknown enum, 56-bucket history with per-model states
- [x] `tests/conftest.py::patched_sources` status stub (default: available but empty `StatusSnapshot()`; `status=None` means unavailable) so no offline test hits the network
- [x] Status snapshot / health entry helpers — not needed: each test constructs `StatusSnapshot`/`ModelHealth` inline (no `tests/factories.py` change planned)
- [x] All W0 test files above (`test_ingest`, `test_engine`, `test_formatters`, `test_render_issue`, `test_cli`, `test_diff`, `test_baseline_golden`, `tests/live/test_contract`)
- [x] Docs: `docs/reference/cli.md`, `docs/reference/outputs.md`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Upstream feed shape drift | REQ-004 | Upstream-controlled, unversioned | Optional `OCGO_LIVE=1` live contract check; structural invariants only |

*All other phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-22 (Nyquist audit)

## Audit Evidence

Full phase gate re-run on the executed tree:

| Gate | Command | Result |
|------|---------|--------|
| Offline suite | `uv run pytest -q` | ✅ 572 passed, 18 skipped |
| Lint | `uv run ruff check` | ✅ All checks passed |
| Format | `uv run ruff format --check .` | ✅ 91 files already formatted |

Requirement verdicts: **REQ-004** (status ingestion, degradation, credential hygiene, seven-key health projection) and **REQ-005** (opt-in health filters, fail-open, non-scoring) are both fully covered by named automated tests; no gap required a new test. The only non-automated item is the opt-in live status contract, which is network-dependent and intentionally skipped offline.
