---
phase: "6"
slug: "frozen-v1-schemas"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: validated
nyquist_compliant: true
wave_0_complete: true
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
| W0-drift | 06-0x | 0 | REQ-007 | T-06-01 | Committed schemas equal regenerated models (drift) | unit | `uv run pytest tests/test_published_schemas.py::test_committed_schemas_match_models -x` | ✅ | ✅ green |
| W0-identity | 06-0x | 0 | REQ-007 | T-06-01 | `$schema`/`$id`/open root/required[] invariants per schema file | unit | `uv run pytest tests/test_published_schemas.py::test_schema_identity_and_open_root -x` | ✅ | ✅ green |
| W0-select | 06-0x | 0 | REQ-007 | T-06-02 | Real select payload validates (incl. `"unlimited"`, all profiles, empty tier) | unit | `uv run pytest tests/test_published_schemas.py -k select -x` | ✅ | ✅ green (6 passed) |
| W0-models | 06-0x | 0 | REQ-007 | T-06-02 | Real models.json and free-matrix.json validate (incl. null failure rows) | unit | `uv run pytest tests/test_published_schemas.py -k "models or free_matrix" -x` | ✅ | ✅ green (6 passed) |
| W0-rich | 06-0x | 0 | REQ-007 | T-06-02 | v0.2-rich payload (capabilities/health/ZDR values) validates | unit | `uv run pytest tests/test_published_schemas.py -k rich -x` | ✅ | ✅ green |
| W0-broken | 06-0x | 0 | REQ-007 | T-06-03 | Deliberately broken payload exits 1 (never 4) | integration | `uv run pytest tests/test_published_schemas.py -k broken -x` | ✅ | ✅ green (3 passed) |
| W0-workflow | 06-0x | 0 | REQ-007 | T-06-03 | Upload gate wired to the schema step outcome | unit (workflow text) | `uv run pytest tests/test_published_schemas.py -k workflow -x` | ✅ | ✅ green |
| W0-prev02 | 06-0x | 0 | REQ-007 | T-06-01 | Pre-v0.2 key sets are subsets of today's payloads; `schema_version == 1` | unit | `uv run pytest tests/test_published_schemas.py -k pre_v0_2 -x` | ✅ | ✅ green |
| W0-deps | 06-0x | 0 | REQ-007 | T-06-05 | No new runtime dependency | unit (existing) | `uv run pytest tests/test_baseline_golden.py::test_runtime_dependencies_lock -x` | ✅ exists | ✅ green |
| W0-live | 06-0x | 0 | REQ-007 | T-06-04 | Published artifacts validate (transient-neutral) | live | `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live` | ✅ | ✅ green (post-deploy 4 passed) |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

**W0-live note:** the module exists and is transient-neutral by construction. Without `OCGO_LIVE` it reports 4 skipped (exit 0). After PR #114 merged and the docs site deployed green on `e78fa78`, `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live -q` → `4 passed, 4 deselected`: all three deployed artifacts validated against the deployed v1 schemas and the in-process free-matrix payload passed. Before deploy it was `1 passed, 3 skipped` on the schema 404; the offline probe regressions (`test_contract_skew_is_transient`, `test_matching_contract_proceeds`, `test_missing_schema_skips`, `test_transient_responses_skip_and_transport_errors_too`) cover the skip/fail classification.

---

## Wave 0 Requirements

- [x] `scripts/published_schemas.py` — schema-only models + `--write`/`--check`/`--validate-dir`
- [x] `docs/schemas/v1/select.v1.schema.json`, `models.v1.schema.json`, `free-matrix.v1.schema.json` (generated, committed)
- [x] `tests/test_published_schemas.py` — drift, invariants, payload matrix, broken payload, workflow wiring, pre-v0.2 superset
- [x] `tests/live/test_published_schemas.py` — published-artifact validation
- [x] `.github/workflows/run-optimizer.yml` validation step + upload gate
- [x] `scripts/optimizer_issue/data_page.py` schema links; `docs/reference/outputs.md` / `docs/how-to/consume-published-json.md` text
- [x] No test-framework install needed (pytest already present)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Docsify rendering of schema links | REQ-007 | Visual review | Completed 2026-12-23: deployed `https://ogmo.dev/ogmo/#/data` renders all three "v1 schema" links; each resolves to `https://ogmo.dev/ogmo/schemas/v1/<name>.v1.schema.json` and returns HTTP 200 `application/json` parseable JSON |
| Live deployed artifact validation (200 path) | REQ-007 | The schemas were not on `ogmo.dev` until this phase merged and published; pre-deploy the live check skipped on the 404 schema probe | Completed 2026-12-23 after deploy: `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live -q` → `4 passed, 4 deselected` |

*All other phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-12-22

---

## Validation Audit

Reconciled 2026-12-22 against the executed phase (06-01/02/03 SUMMARY + VERIFICATION).

| Gaps audited | Covered green | Environment-gated | New tests required |
|--------------|---------------|-------------------|--------------------|
| 10 | 9 | 1 (W0-live) | 0 |

Evidence: `uv run pytest tests/test_published_schemas.py -q` → 22 passed; `uv run python scripts/published_schemas.py --check` → exit 0; full offline suite → 572 passed, 18 skipped.

Post-deploy closure (2026-12-23): the environment-gated live validation and both manual-only checks completed against the deployed site; recorded in `06-UAT.md` tests 1–2 (16/16 passed).
