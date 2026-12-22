---
phase: "6"
slug: "frozen-v1-schemas"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-22"
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (markers `live`, `browser` in `pyproject.toml`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (`pythonpath = ["."]`) |
| **Quick run command** | `uv run pytest tests/test_published_schemas.py -x` |
| **Full suite command** | `uv run pytest` (+ `uv run ruff check && uv run ruff format --check`) |
| **Estimated runtime** | ~90 seconds |

---

## Sampling Rate

- **After every task commit:** `uv run pytest tests/test_published_schemas.py -x`
- **After every plan wave:** `uv run pytest`
- **Before `/gsd-verify-work`:** Full suite green + `uv run ruff check` + `uv run ruff format --check`
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| W0-drift | 06-0x | 0 | REQ-007 | T-06-01 | Committed schemas equal regenerated models (drift) | unit | `uv run pytest tests/test_published_schemas.py::test_committed_schemas_match_models -x` | ❌ W0 | ⬜ pending |
| W0-identity | 06-0x | 0 | REQ-007 | T-06-01 | `$schema`/`$id`/open root/required[] invariants per schema file | unit | `uv run pytest tests/test_published_schemas.py::test_schema_identity_and_open_root -x` | ❌ W0 | ⬜ pending |
| W0-select | 06-0x | 0 | REQ-007 | T-06-02 | Real select payload validates (incl. `"unlimited"`, all profiles, empty tier) | unit | `uv run pytest tests/test_published_schemas.py -k select -x` | ❌ W0 | ⬜ pending |
| W0-models | 06-0x | 0 | REQ-007 | T-06-02 | Real models.json and free-matrix.json validate (incl. null failure rows) | unit | `uv run pytest tests/test_published_schemas.py -k "models or free_matrix" -x` | ❌ W0 | ⬜ pending |
| W0-rich | 06-0x | 0 | REQ-007 | T-06-02 | v0.2-rich payload (capabilities/health/ZDR values) validates | unit | `uv run pytest tests/test_published_schemas.py -k rich -x` | ❌ W0 | ⬜ pending |
| W0-broken | 06-0x | 0 | REQ-007 | T-06-03 | Deliberately broken payload exits 1 (never 4) | integration | `uv run pytest tests/test_published_schemas.py -k broken -x` | ❌ W0 | ⬜ pending |
| W0-workflow | 06-0x | 0 | REQ-007 | T-06-03 | Upload gate wired to the schema step outcome | unit (workflow text) | `uv run pytest tests/test_published_schemas.py -k workflow -x` | ❌ W0 | ⬜ pending |
| W0-prev02 | 06-0x | 0 | REQ-007 | T-06-01 | Pre-v0.2 key sets are subsets of today's payloads; `schema_version == 1` | unit | `uv run pytest tests/test_published_schemas.py -k pre_v0_2 -x` | ❌ W0 | ⬜ pending |
| W0-deps | 06-0x | 0 | REQ-007 | T-06-05 | No new runtime dependency | unit (existing) | `uv run pytest tests/test_baseline_golden.py::test_runtime_dependencies_lock -x` | ✅ exists | ⬜ pending |
| W0-live | 06-0x | 0 | REQ-007 | T-06-04 | Published artifacts validate (transient-neutral) | live | `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `scripts/published_schemas.py` — schema-only models + `--write`/`--check`/`--validate-dir`
- [ ] `docs/schemas/v1/select.v1.schema.json`, `models.v1.schema.json`, `free-matrix.v1.schema.json` (generated, committed)
- [ ] `tests/test_published_schemas.py` — drift, invariants, payload matrix, broken payload, workflow wiring, pre-v0.2 superset
- [ ] `tests/live/test_published_schemas.py` — published-artifact validation
- [ ] `.github/workflows/run-optimizer.yml` validation step + upload gate
- [ ] `scripts/optimizer_issue/data_page.py` schema links; `docs/reference/outputs.md` / `docs/how-to/consume-published-json.md` text
- [ ] No test-framework install needed (pytest already present)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Docsify rendering of schema links | REQ-007 | Visual review | Inspect the data page after deploy |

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
