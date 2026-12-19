---
phase: "02"
slug: "capabilities-end-to-end"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-18"
---

# Phase 02 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| upstream JSON → ingest | Untrusted OpenCode catalogue and models.dev payloads cross into typed models | Capability flags (`bool`, `{"supported": bool}`, junk shapes), modality token lists |
| ingest → snapshot persistence | Capability values are persisted and later reloaded from disk/cache | Tri-state booleans (`true`/`false`/`null`) under a strict schema |
| catalogue vs models.dev merge | Two sources can disagree; the merge decides the trusted value | Backfilled capability booleans |
| CLI flags → selection | Multiple gates combine; any bypass empties the guarantee | Gate flags, `--prefer` pins |
| engine → published JSON | Values cross from internal models into consumer-facing artifacts | Capability tri-state, `max_output` alias, diff fields |
| snapshot file → diff | An older, pre-capability payload is loaded and compared | Missing additive keys treated as `null` |
| docs → consumer expectations | A doc that promises a key the code does not emit misleads downstream consumers | Documented output contract only |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-02-01 | Tampering | `ingest/catalogue.py::_supported` / `_image_input`, `ingest/models_dev.py::_tri_state_bool` | medium | mitigate | Strict `type(raw) is bool` after unwrapping `{"supported": ...}` (catalogue.py:114-118, models_dev.py:16-20); modality vision reads only str tokens with `any()` short-circuit (catalogue.py:121-130); junk shapes → `None`. Tests: `test_catalogue_capabilities_malformed_values_ignored` (tests/test_ingest.py:162), `test_models_dev_attachment_is_not_vision` (855) | closed |
| T-02-02 | Tampering | `ingest/snapshot.py::merge_catalogue_metadata` | high | mitigate | Per-field `is None` None-fill guard, catalogue authoritative (`_merge_capabilities`, snapshot.py:102-107; limit fill 129-132). Regression: `test_merge_capabilities_catalogue_wins_over_models_dev` (tests/test_ingest.py:915), `test_structured_output_absent_is_null` asserts catalogue `False` survives models.dev `True` (tests/test_ingest.py:279-281) | closed |
| T-02-03 | Spoofing | `engine/criteria.py::capability_reasons` | high | mitigate | Fail-closed predicate `getattr(m, field) is not True` (criteria.py:90-96) excludes `False`, `None` and missing. Gate matrix incl. all-`None` and missing model: `test_capability_gate_matrix` (tests/test_engine.py:293), `test_capability_gate_matrix_all_flags` (339) | closed |
| T-02-04 | Tampering | `ingest/catalogue.py`, `ingest/models_dev.py` boolean readers | medium | mitigate | Same strict `type(value) is bool` readers as T-02-01; persisted values re-validated as `StrictBool` on load (`test_snapshot_rejects_lax_capability_values` rejects `"yes", 1, "on", "no", 0`, tests/test_ingest.py:234). Tests with `1` and `"true"`: tests/test_ingest.py:162, 258-276, 855 | closed |
| T-02-05 | Spoofing | `ingest/models_dev.py` vision predicate | medium | mitigate | `attachment` is never read for vision (only a comment at models_dev.py:41); vision requires an `image*` token in `modalities.input` (models_dev.py:42-46). Test: pdf-only attachment model → vision `False`, attachment-only → `None` (`test_models_dev_attachment_is_not_vision`, tests/test_ingest.py:855) | closed |
| T-02-06 | Elevation of Privilege | `engine/tiers.py::_seed_selection` via `_apply_filters` | high | mitigate | `select_tiers` filters first (`_prepare_models`, tiers.py:281-283; `_apply_filters` incl. `capability_reasons`, tiers.py:62-81) and seeds only from the filtered list (`_allocate_tiers` → `_seed_selection`, tiers.py:258-270, 122-149). Regression: `test_capability_gate_prefer_cannot_bypass` (tests/test_engine.py:407) | closed |
| T-02-07 | Repudiation | `formatters/select.py::explain_tiers`, `scripts/optimizer_issue/common.py::build_models_rows` | medium | mitigate | Explicit key construction, never `exclude_none` dumps (`explain_tiers`, select.py:163-215; `_capability_row` always emits every key with ordered-source fallback, common.py:520-542). Tests assert `null` survives as an explicit value: tests/test_formatters.py:520-539, 542-556 | closed |
| T-02-08 | Elevation of Privilege | `cli.py::_preferred_issues` / `_seed_selection` | high | mitigate | Gate runs before seeding (see T-02-06); `_preferred_issues` names the capability cause ("excluded by capability filters") and warns (cli.py:299-336). Regression: pin cannot bypass the gate and warning names the cause (`test_prefer_capability_excluded_warns_named_reason`, tests/test_cli.py:1062-1081) | closed |
| T-02-10 | Information Disclosure | `docs/reference/outputs.md` contract | low | accept | Only capability booleans and `limit.output` are published, both already public catalogue data (outputs.md:137, 161, 323); docs describe them without adding new data. See Accepted Risks Log | closed |
| T-02-SC | Tampering | package installs (declared in every Phase 2 plan register) | high | accept | Zero-new-deps invariant holds: no `pyproject.toml`/`uv.lock` change in the Phase 2 commit range (`git diff --stat a1d0875~1..HEAD`), runtime deps unchanged ({httpx, pydantic}). See Accepted Risks Log | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

### Register Notes

- The plans carry no `<config>` block; `asvs_level: 1` is taken from the audit request and `block_on` defaults to `high`.
- T-02-09 does not exist in any register (numbering gap between T-02-08 and T-02-10) — no threat entry was dropped from the table, the ID was simply never assigned.
- T-02-SC is repeated in each plan's register with identical disposition; it is one threat, listed once here.
- SUMMARY.md `## Threat Flags` sections are empty in all four plan summaries; no unregistered flag was found in the Phase 2 source diff.

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-02-SC | No package installs this phase (zero-new-deps invariant: no pyproject/uv.lock change across the Phase 2 commits); the package-legitimacy gate applies only if a later change adds an install. | Phase 2 plans (02-01..02-04 threat_model, accept disposition) | 2026-12-18 |
| AR-02 | T-02-10 | The documented outputs add only capability booleans and the `max_output` alias of `limit.output` — already public catalogue data. Docs describe existing keys; nothing sensitive is disclosed. | Phase 2 plan (02-04 threat_model, accept disposition) | 2026-12-18 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-18 | 10 | 10 | 0 | gsd-security-auditor (subagent, ASVS L1 presence+boundary depth; 288 capability-relevant tests passing) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-18
