---
phase: "3"
slug: "status-health-end-to-end"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-19"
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
| W0-parse | 03-0x | 0 | REQ-004 | T-03-01 | go-only exact id, state passthrough, unknown on absence/junk, `base` ignored, speed guarded | unit | `uv run pytest tests/test_ingest.py -k status -x` | ❌ W0 | ⬜ pending |
| W0-degrade | 03-0x | 0 | REQ-004 | T-03-02 | 404/HTML, 5xx, timeout, wrong content-type, invalid JSON ⇒ unavailable, snapshot succeeds | integration | `uv run pytest tests/test_ingest.py -k status_unavailable -x` | ❌ W0 | ⬜ pending |
| W0-creds | 03-0x | 0 | REQ-004 | T-03-03 | No AA credential header on the status request | unit | `uv run pytest tests/test_ingest.py -k status_no_credentials -x` | ❌ W0 | ⬜ pending |
| W0-roundtrip | 03-0x | 0 | REQ-004 | T-03-04 | Health/status provenance persists through save/load/cache; old v4 loads | integration | `uv run pytest tests/test_ingest.py -k snapshot_lifecycle -x` | ✅ (extend) | ⬜ pending |
| W0-explain | 03-0x | 0 | REQ-004 | T-03-05 | `explanations.<tier>.health` all seven keys; schema_version stays 1; empty tier included | unit | `uv run pytest tests/test_formatters.py -k health -x` | ❌ W0 | ⬜ pending |
| W0-modelsjson | 03-0x | 0 | REQ-004 | T-03-05 | `models.json` rows carry health, unknown when unmatched | integration | `uv run pytest tests/test_render_issue.py -k health -x` | ❌ W0 | ⬜ pending |
| W0-table | 03-0x | 0 | REQ-004 | T-03-05 | `--explain` Health column; unknown distinct from operational | integration | `uv run pytest tests/test_formatters.py -k health_table -x` | ❌ W0 | ⬜ pending |
| W0-gate | 03-0x | 0 | REQ-005 | T-03-06 | Reason matrix: outage/degraded/unknown × each flag; unknown passes both | unit | `uv run pytest tests/test_engine.py -k health_gate -x` | ❌ W0 | ⬜ pending |
| W0-paths | 03-0x | 0 | REQ-005 | T-03-06 | Both filter paths agree: pick changes and reasons name the flag | integration | `uv run pytest tests/test_cli.py -k exclude_health -x` | ❌ W0 | ⬜ pending |
| W0-free | 03-0x | 0 | REQ-005 | T-03-06 | Free pool shares gate; `--prefer` cannot bypass (and warns) | unit | `uv run pytest tests/test_engine.py -k health_free -x` | ❌ W0 | ⬜ pending |
| W0-unavail | 03-0x | 0 | REQ-005 | T-03-02 | Status unavailable + both flags ⇒ selection identical to no flags | integration | `uv run pytest tests/test_cli.py -k status_unavailable_selection -x` | ❌ W0 | ⬜ pending |
| W0-pareto | 03-0x | 0 | Both | T-03-07 | Health permuted/removed ⇒ identical tiers, BPE, rank, paid picks; speed_tps unchanged | regression | `uv run pytest tests/test_engine.py -k health_non_scoring -x` | ❌ W0 | ⬜ pending |
| W0-diff | 03-0x | 0 | Both | T-03-07 | `diff` ignores health-only changes | integration | `uv run pytest tests/test_diff.py -k health -x` | ❌ W0 | ⬜ pending |
| W0-golden | 03-0x | 0 | Both | T-03-05 | Baseline golden `SETTINGS_KEYS` updated | regression | `uv run pytest tests/test_baseline_golden.py -x` | ✅ (update) | ⬜ pending |
| W0-live | 03-0x | 0 | Both | T-03-01 | Live: status feed reachable, JSON content type, structural keys only | live (opt-in) | `OCGO_LIVE=1 uv run pytest tests/live -m live -k status` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/fixtures/status.json` (synthetic, trimmed): go/payg/free components, a `base` variant, degraded + outage entries, malformed speed, unknown enum, 56-bucket history with per-model states
- [ ] `tests/conftest.py::patched_sources` status stub (default unavailable) so no offline test hits the network
- [x] Status snapshot / health entry helpers — not needed: each test constructs `StatusSnapshot`/`ModelHealth` inline (no `tests/factories.py` change planned)
- [ ] All W0 test files above (`test_ingest`, `test_engine`, `test_formatters`, `test_render_issue`, `test_cli`, `test_diff`, `test_baseline_golden`, `tests/live/test_contract`)
- [ ] Docs: `docs/reference/cli.md`, `docs/reference/outputs.md`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Upstream feed shape drift | REQ-004 | Upstream-controlled, unversioned | Optional `OCGO_LIVE=1` live contract check; structural invariants only |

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
