---
phase: "2"
slug: "capabilities-end-to-end"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-18"
---

# Phase 2 — Validation Strategy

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

Task IDs are filled by the planner; requirement-level rows below come from `02-RESEARCH.md` § Validation Architecture.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| W0-ingest | 02-0x | 0 | REQ-002 | T-02-01 | Malformed upstream capability payloads tolerated, never coerced | unit | `uv run pytest tests/test_ingest.py -k catalogue_capabilities -x` | ❌ W0 | ⬜ pending |
| W0-mdev | 02-0x | 0 | REQ-002 | T-02-01 | models.dev flat bools, `{supported}` reasoning, `attachment` ignored | unit | `uv run pytest tests/test_ingest.py -k models_dev_capabilities -x` | ❌ W0 | ⬜ pending |
| W0-merge | 02-0x | 0 | REQ-002 | T-02-02 | Catalogue `false` preserved over models.dev `true` | unit | `uv run pytest tests/test_ingest.py -k merge_capabilities -x` | ❌ W0 | ⬜ pending |
| W0-snapshot | 02-0x | 0 | REQ-002 | T-02-05 | Pre-capability v4 snapshot loads; roundtrip keeps fields | integration | `uv run pytest tests/test_ingest.py -k snapshot_lifecycle -x` | ✅ (extend) | ⬜ pending |
| W0-explain | 02-0x | 0 | REQ-002 | T-02-05 | `explanations.<tier>` always has four keys, `null` preserved; `max_output == limit.output` | unit | `uv run pytest tests/test_formatters.py -k explain_tiers -x` | ✅ (extend) | ⬜ pending |
| W0-modelsjson | 02-0x | 0 | REQ-002 | T-02-05 | `models.json` rows always carry the keys + `max_output` | integration | `uv run pytest tests/test_render_issue.py -k models -x` | ✅ (extend) | ⬜ pending |
| W0-diff | 02-0x | 0 | REQ-002 | T-02-05 | `diff` across boundary reports `(None, True/False)` without version rejection | integration | `uv run pytest tests/test_diff.py -x` | ✅ (extend) | ⬜ pending |
| W0-gate | 02-0x | 0 | REQ-003 | T-02-03 | Gate matrix: `false`/`null`/missing × each flag excludes; `true` passes | unit | `uv run pytest tests/test_engine.py -k capability_gate -x` | ❌ W0 | ⬜ pending |
| W0-alone | 02-0x | 0 | REQ-003 | T-02-03 | No flag ⇒ capability data alone excludes nothing | unit | `uv run pytest tests/test_engine.py -k capabilities_alone -x` | ❌ W0 | ⬜ pending |
| W0-free | 02-0x | 0 | REQ-003 | T-02-03 | Free pool shares the gate | unit | `uv run pytest tests/test_engine.py -k free_pool_capability -x` | ❌ W0 | ⬜ pending |
| W0-prefer | 02-0x | 0 | REQ-003 | T-02-03 | `--prefer` cannot bypass | unit | `uv run pytest tests/test_engine.py -k prefer_capability -x` | ❌ W0 | ⬜ pending |
| W0-cli | 02-0x | 0 | REQ-003 | T-02-03 | CLI flags echo in `settings`, named reasons in `excluded` | integration | `uv run pytest tests/test_cli.py -k require_vision -x` | ❌ W0 | ⬜ pending |
| W0-table | 02-0x | 0 | REQ-003 | T-02-05 | `--explain` table shows tri-state columns | integration | `uv run pytest tests/test_formatters.py -k capability_table -x` | ❌ W0 | ⬜ pending |
| W0-golden | 02-0x | 0 | Both | T-02-05 | Baseline golden updated for settings keys | regression | `uv run pytest tests/test_baseline_golden.py -x` | ✅ (update SETTINGS_KEYS) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Capability fixture shapes in `tests/fixtures/catalogue_http.json` (nested `supported`, MIME modalities, absent `structured_output`) and `tests/fixtures/models_dev.json` (`tool_call`, `reasoning`, optional `structured_output`, `attachment`, short modalities) — including the SC4 conflict model
- [ ] `tests/test_ingest.py` extraction/merge/absence tests
- [ ] `tests/test_engine.py` gate matrix, free-pool and `--prefer` tests
- [ ] `tests/test_formatters.py` explanation/table/settings tests
- [ ] `tests/test_render_issue.py` `models.json` projection test
- [ ] `tests/test_diff.py` boundary capability-change test
- [ ] `tests/test_cli.py` end-to-end flag/settings/excluded test
- [ ] `tests/test_baseline_golden.py` `SETTINGS_KEYS` update
- [ ] Docs: `docs/reference/cli.md`, `docs/reference/outputs.md` (settings, explanations, models.json, diff fields)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live upstream capability shapes | REQ-002 | Upstream payloads evolve without versioned contracts | Optional `OCGO_LIVE=1` live contract check; structural invariants only |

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
