---
phase: 03-status-health-end-to-end
audited: 2026-12-20
asvs_level: 1
block_on: high
verdict: SECURED
threats_total: 10
threats_closed: 10
threats_open: 0
---

# Phase 3 Security Audit: Status / Health End-to-End

**Verdict:** SECURED
**Threats:** 10/10 closed (2 accepted risks, 8 mitigated and verified in code)
**ASVS level:** 1 (mitigation presence verified at its declared location)

## Threat Verification

| Threat ID | Category | Severity | Disposition | Status | Evidence |
|-----------|----------|----------|-------------|--------|----------|
| T-03-01 | Information Disclosure | high | mitigate | CLOSED | `ingest/status.py:35` `http.get(url)` passes no `headers=`; error strings at `status.py:135-139` carry only exception type or `HTTP {code}`; `tests/test_ingest.py::test_status_no_credentials` captures the request and asserts no `x-api-key`/`authorization` and URL == `STATUS_URL`. |
| T-03-02 | Tampering / DoS | medium | mitigate | CLOSED | Wire-boundary `isinstance`/type guards (`status.py:43-68,92-118`), bounded linear iteration over `history` (`window_counts`, `status.py:77-89`), pydantic only on normalized `ModelHealth` values; 10 s client timeout at `ingest/http.py:34`. |
| T-03-03 | Spoofing | medium | mitigate | CLOSED | `raise_for_status()` then strict `application/json` content-type check (`status.py:36-39`); an HTML error page raises before `response.json()`. |
| T-03-04 | Tampering | high | mitigate | CLOSED | Health clause in `_apply_filters` pre-Pareto (`engine/tiers.py:79`); the same `health_reasons` helper feeds `exclusion_reasons` (`engine/criteria.py:148`); only known-bad exact states match (`criteria.py:108-124`); Pareto-invariance proven by `tests/test_engine.py::test_health_non_scoring_invariants`. |
| T-03-05 | Repudiation | low | mitigate | CLOSED | Flat settings keys `exclude_outage`/`exclude_degraded` (`formatters/select.py:137-138`); every exclusion reason names state and flag (`criteria.py:121`). |
| T-03-06 | Repudiation | low | mitigate | CLOSED | Empty-pool error names capability then health gates before the AA branch (`engine/tiers.py:194-205`). |
| T-03-07 | Repudiation | medium | mitigate | CLOSED | `_HEALTH_KEYS` + explicit unknown skeleton with `fetched_at` provenance and `scope` (`scripts/optimizer_issue/common.py:517-553`); all seven keys always emitted. |
| T-03-08 | Tampering | low | mitigate | CLOSED | Health projected from snapshot metadata by bare id outside the null-dropping whole-row choice (`common.py:664-666`); regression test `tests/test_render_issue.py::test_models_rows_carry_health`. |
| T-03-09 | Spoofing | medium | accept | CLOSED (accepted) | Upstream feed unversioned and outside our control. The live check is opt-in (`pytestmark = pytest.mark.live`, `tests/live/test_contract.py:20`), asserts structure only, skips on 5xx and warns on go/catalogue skew (`test_contract.py:114-135`); provenance entry shape-checked only when recorded (`test_contract.py:100-111`). |
| T-03-10 | Denial of Service | low | mitigate | CLOSED | `patched_sources` stubs `ingest.snapshot.fetch_status` (`tests/conftest.py:109,121-122`), so the offline suite issues no real status request. |
| T-03-SC | Tampering (supply chain) | high | accept | CLOSED (accepted) | No packages installed this phase: `git log 4a7958b^..c74ab2e -- pyproject.toml uv.lock` is empty; all four summaries record `tech-stack added: []`. |

## Accepted Risks

| Threat ID | Severity | Rationale | Owner |
|-----------|----------|-----------|-------|
| T-03-09 | medium | The upstream status feed is unversioned and outside our control. The opt-in live test asserts reachability, JSON content type and structural keys only; it skips on 5xx and warns (never fails) on go/catalogue id skew, so upstream drift cannot block the offline suite or the scheduled job. | ingest |
| T-03-SC | high | Zero-new-deps invariant: this phase adds no dependency (no `pyproject.toml`/`uv.lock` change across its commits). The package-legitimacy gate applies only if a later change adds an install. | project |

## Unregistered Flags

None. No `## Threat Flags` section appears in 03-01..03-04 SUMMARY.md, and no new attack surface was found outside the register.

## Notes

- No files were modified by this audit; implementation code was read-only.
- Threat register sourced from the `<threat_model>` blocks of 03-01-PLAN.md (T-03-01..03), 03-02-PLAN.md (T-03-04..06), 03-03-PLAN.md (T-03-07..08) and 03-04-PLAN.md (T-03-09..10), plus the shared T-03-SC supply-chain row.
