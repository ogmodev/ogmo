---
phase: 03-status-health-end-to-end
verified: 2026-12-22T17:16:35Z
status: passed
score: 15/15 must-haves verified
covered_files: [
  ".planning/phases/03-status-health-end-to-end/03-01-PLAN.md",
  ".planning/phases/03-status-health-end-to-end/03-01-SUMMARY.md",
  ".planning/phases/03-status-health-end-to-end/03-02-PLAN.md",
  ".planning/phases/03-status-health-end-to-end/03-02-SUMMARY.md",
  ".planning/phases/03-status-health-end-to-end/03-03-PLAN.md",
  ".planning/phases/03-status-health-end-to-end/03-03-SUMMARY.md",
  ".planning/phases/03-status-health-end-to-end/03-04-PLAN.md",
  ".planning/phases/03-status-health-end-to-end/03-04-SUMMARY.md",
  "docs/reference/cli.md",
  "docs/reference/outputs.md",
  "scripts/optimizer_issue/common.py",
  "scripts/refresh_test_fixtures.py",
  "src/opencode_go_model_optimizer/cli.py",
  "src/opencode_go_model_optimizer/cli_parser.py",
  "src/opencode_go_model_optimizer/constants.py",
  "src/opencode_go_model_optimizer/engine/criteria.py",
  "src/opencode_go_model_optimizer/engine/tiers.py",
  "src/opencode_go_model_optimizer/formatters/markdown.py",
  "src/opencode_go_model_optimizer/formatters/select.py",
  "src/opencode_go_model_optimizer/formatters/table.py",
  "src/opencode_go_model_optimizer/ingest/models.py",
  "src/opencode_go_model_optimizer/ingest/snapshot.py",
  "src/opencode_go_model_optimizer/ingest/status.py",
  "tests/conftest.py",
  "tests/fixtures/status.json",
  "tests/live/test_contract.py",
  "tests/test_baseline_golden.py",
  "tests/test_cli.py",
  "tests/test_diff.py",
  "tests/test_engine.py",
  "tests/test_formatters.py",
  "tests/test_ingest.py",
  "tests/test_matching_provenance.py",
  "tests/test_refresh_test_fixtures.py",
  "tests/test_render_issue.py",
]
covered_digest: "v4:sha256:d8da8619cd7c6b0d69733ddece72f26846f59c33524081c4159d3e41cdd051e3"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 15/15
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 3: Status / Health End-to-End Verification Report

**Phase Goal:** Consumers see orthogonal, non-scoring `health` metadata for monitored models and an honest `unknown` for everything else, can opt in to excluding outage/degraded models, and a status outage can never break selection, ranking, or exit codes.
**Verified:** 2026-12-22T17:16:35Z
**Status:** passed
**Re-verification:** Yes — at current HEAD (`9a65b62`), because later phases (05, 06) edited covered files after the previous report.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `models.json` and `select.json` `explanations.<tier>` carry the seven-key `health` object (`state`, `degraded_windows_7d`, `outage_windows_7d`, `observed_ttft_s`, `observed_tps`, `fetched_at`, scope) for every tier including an empty one and every models.json row; `select.json` keeps `schema_version: 1` and the snapshot stays v4 | ✓ VERIFIED | `formatters/select.py:166-180` (`_health_object` returns the model dump or an explicit seven-key unknown skeleton; both branches at `:214`, `:235`); `scripts/optimizer_issue/common.py:528,661`; `SNAPSHOT_SCHEMA_VERSION = 4` (`ingest/models.py:19`); `schema_version: 1` (`formatters/select.py:117`). `ModelHealth.model_fields` = exactly the 7 keys. Tests `test_status_health_reaches_select_explanation`, `test_models_rows_carry_health` pass. |
| 2 | A model absent from the status breakdowns maps to `state: "unknown"`, never penalized or inferred from its name; near-match ids, `base` targets and ids from `payg`/`free` stay unknown | ✓ VERIFIED | `ingest/status.py:42-53` (`_go_breakdown` consults only the `go` component), `parse_status:96-121` matches exact entry ids only and never follows `base`; `ingest/snapshot.py:91-97` `attach_health` resolves by exact bare id via `bare_model_id`. Tests `test_status_parse_exact_go_id`, `test_status_parse_near_match_and_base_unknown` pass. The pre-health fixture loads `health: {}`, `status_source: unknown`. |
| 3 | The status source is exactly unauthenticated `GET https://status.opencode.ai/api/status`; 404/HTML, 5xx, timeout, wrong content type and invalid JSON degrade to `status_source: "unavailable"`, health empty, the snapshot still succeeds, exit codes 1/4 are unchanged, and no AA credential header is sent | ✓ VERIFIED | `ingest/status.py:20` (`STATUS_URL`), `:31-39` (`http.get(url)` with no `headers=`; strict `application/json`; `raise_for_status`), `:124-143` (`fetch_status` catches at the best-effort boundary; error strings carry only type/HTTP code); `ingest/snapshot.py:543` (unavailable warning), `:320` (metadata health), `status_source` live/unavailable wiring. Tests `test_status_unavailable_degrades`, `test_status_no_credentials`, `test_status_outage_preserves_exit_codes`, `test_status_snapshot_roundtrip` all pass (23 status tests green). |
| 4 | Health metadata persists through snapshot save/load, and a pre-health v4 payload loads with empty health and `status_source: "unknown"` | ✓ VERIFIED | `test_status_snapshot_roundtrip` passes; direct load of `tests/fixtures/live_snapshot.json` gives `schema_version 4`, `health {}`, `status_source unknown`, `status_fetched_at None`, `status_stale None`. |
| 5 | `--exclude-outage` excludes only outage; `--exclude-degraded` excludes degraded and outage; both filter paths agree and record `health state {state} (--exclude-{flag})` in `excluded[].reasons`; unknown/missing/other states pass both (fail-open-but-labelled) | ✓ VERIFIED | `engine/criteria.py:108-129` (`_HEALTH_GATES`, `health_reasons` emitting the exact reason string, `active_health_gates`), `:148-150` (in `exclusion_reasons`, before the free-tier early return at `:151`); `engine/tiers.py:79` (`_apply_filters`, pre-Pareto, shares the same helper). Tests `test_health_gate_outage_reason`, `test_health_gate_reason_matrix`, `test_health_gate_empty_health_map_passes`, `test_exclude_health_outage_flag_end_to_end` pass. |
| 6 | The free pool shares the gate, `--prefer` cannot bypass it (a health-excluded pin warns instead of vanishing), and an empty paid pool names the active health gates instead of blaming Artificial Analysis | ✓ VERIFIED | `engine/tiers.py:195-205` (`gates = [*active_capability_gates(c), *active_health_gates(c)]` feeding `CapabilityGateError`); `cli.py:320-331` (`excluded by health filters` after privacy → capability). Tests `test_health_free_pool_gate`, `test_health_prefer_cannot_bypass`, `test_cli_exclude_health_gate_empty_pool_is_not_transient_aa` pass. |
| 7 | With the status feed unavailable and both flags set, selection is identical to a run with no flags (a status outage can never empty a tier) | ✓ VERIFIED | `test_cli_status_unavailable_selection` sets `status_source="unavailable"`, empty health, compares parsed `tiers` with and without both flags, asserts every tier non-empty and exit 0; passes. |
| 8 | Pareto invariant: permuting or removing all health data reproduces tiers, BPE, rank, effective quality and `speed_tps`; status `observed_tps` never appears in AA `speed_tps`; gating is pre-Pareto and adds no health term to BPE; the settings echo gains flat `exclude_outage`/`exclude_degraded` keys | ✓ VERIFIED | `tests/test_engine.py` `test_health_non_scoring_invariants` passes (full-outage and sparse health, sentinel speed, per-id rank/bpe/quality/speed_tps, explain speed_tps). `speed_tps` is assigned only from AA benchmarks (`ingest/snapshot.py:154`) and `engine/pareto.py` has no health reference. `formatters/select.py:137-138` echoes both settings keys. |
| 9 | The `--explain` select table has a Health column immediately after Reasoning, and the unknown cell is visibly distinct from operational | ✓ VERIFIED | `formatters/table.py:36-41` (`format_health`: `?` for None/unknown, `ok`/`deg`/`out`, verbatim otherwise); `formatters/select.py:448` header/cell placement after Reasoning. `test_health_table_column` passes. |
| 10 | The issue Run Settings line echoes both health filter states, defaulting to False for older payloads | ✓ VERIFIED | `formatters/markdown.py:275-276` uses `settings.get('exclude_outage', False)` / `.get('exclude_degraded', False)`. `test_render_run_settings_lines_shows_health_filters` passes. |
| 11 | `refresh_test_fixtures` clears health and status provenance so renamed ids can never leave dangling health keys | ✓ VERIFIED | `scripts/refresh_test_fixtures.py:151-154` resets `health`, `status_source`, `status_fetched_at`, `status_stale` beside the `sources` reset. `test_rename_snapshot_clears_health` passes. |
| 12 | No projection is built from a null-dropping dump: `rank.json` rows and the `rank_row`/`snap_row`/explanation whole-row choice cannot erase a null health field | ✓ VERIFIED | `scripts/optimizer_issue/common.py:661` assigns `row["health"]` after the whole-row choice via `_health_row(_short_model_id(model_id), snapshot_metadata)`; `_health_row` starts from an explicit seven-key skeleton. The malformed-metadata guard test passes. |
| 13 | A snapshot pair differing only in health metadata produces no diff (has_changes false) and no capability change entries | ✓ VERIFIED | `engine/diff.py` contains no health reference (grep); `test_diff_ignores_health_only_changes` passes (including the save/load round-trip proving the metadata really differs). |
| 14 | The live status contract asserts reachability, JSON content type and structural keys only, warns instead of failing on go/catalogue skew, skips on 5xx, and is skipped unless OCGO_LIVE=1; the provenance test shape-checks the status entry only when recorded | ✓ VERIFIED | `tests/live/test_contract.py:114-135` (`test_status_feed_is_json`, structure only, no upstream id/state/count; `pytestmark = pytest.mark.live`), `:110` status source shape check. `uv run pytest tests/live -m live -k status -q` → `1 skipped, 27 deselected` offline. |
| 15 | Reference docs describe both flags, the fail-open rule, the health explanation object, the settings keys, the snapshot status provenance and the models.json health key; the full offline suite, ruff check and ruff format --check pass | ✓ VERIFIED | `docs/reference/cli.md:135-136,149`; `docs/reference/outputs.md:123,143,168,175,190,350`. Gate at HEAD: `uv run pytest -q` → 572 passed, 18 skipped; `uv run ruff check` → All checks passed; `uv run ruff format --check .` → 91 files already formatted. |

**Score:** 15/15 truths verified (0 present, behavior-unverified)

### Deferred Items

None. Every must-have is met in this phase.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/opencode_go_model_optimizer/ingest/status.py` | Status fetch/parse module | ✓ VERIFIED | Exists, substantive (143 lines), wired via `ingest/snapshot.py`; no `headers=` on the status request |
| `src/opencode_go_model_optimizer/ingest/models.py` | `ModelHealth`, metadata, run-scoped property | ✓ VERIFIED | `ModelHealth` (exactly 7 fields), `SnapshotMetadata.health/status_*` (defaults `{}`/`unknown`), `NormalizedModel.health` property over `_health` PrivateAttr; `"health" not in NormalizedModel.model_fields` |
| `src/opencode_go_model_optimizer/ingest/snapshot.py` | Fetch wiring, `attach_health`, `create_snapshot` kwargs | ✓ VERIFIED | `attach_health` `:91-97` (exported in `__all__` `:63`); status metadata `:320`; unavailable warning `:543` |
| `src/opencode_go_model_optimizer/formatters/select.py` | `_health_object` + explanation key | ✓ VERIFIED | `:166-180`, `:214`, `:235`; settings echo `:137-138` |
| `tests/fixtures/status.json` | Synthetic status payload | ✓ VERIFIED | Present; go/payg/free components, duplicates, near-matches, 56 history buckets |
| `src/opencode_go_model_optimizer/engine/criteria.py` | `_HEALTH_GATES`, `health_reasons`, `active_health_gates` | ✓ VERIFIED | `:108-129`; exclusion clause `:148-150` before the free-tier return |
| `src/opencode_go_model_optimizer/engine/tiers.py` | Health clause pre-Pareto + gate error | ✓ VERIFIED | `:9,13` imports; `:79` filter clause; `:195-205` gate error |
| `src/opencode_go_model_optimizer/cli_parser.py` | Two flags on shared parent | ✓ VERIFIED | Both `store_true` flags present and wired in `cli.py:290-291` |
| `scripts/optimizer_issue/common.py` | Seven-key row projection | ✓ VERIFIED | `_health_row` `:528`, per-row `:661` |
| `scripts/refresh_test_fixtures.py` | Health/status reset on rename | ✓ VERIFIED | `:151-154` |
| `src/opencode_go_model_optimizer/formatters/table.py` | `format_health` | ✓ VERIFIED | `:36-41` |
| `src/opencode_go_model_optimizer/formatters/markdown.py` | Run Settings echo | ✓ VERIFIED | `:275-276` |
| `tests/test_engine.py`, `tests/test_diff.py`, `tests/live/test_contract.py` | Invariants + live contract | ✓ VERIFIED | Named tests exist and pass/skip as designed at HEAD |
| `docs/reference/cli.md`, `docs/reference/outputs.md` | Health documentation | ✓ VERIFIED | Flags, fail-open rule, seven keys, provenance, models.json key, schema stability |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `ingest/status.py` | `ingest/snapshot.py` | `fetch_status` in ThreadPool, result through `create_snapshot(status=..., status_source=...)` | ✓ WIRED | submitted in the existing ThreadPool block; metadata filled at `:320` |
| `ingest/models.py` | `cli.py` | `attach_health` resolving `SnapshotMetadata.health` onto `NormalizedModel.health` | ✓ WIRED | `cli.py:582,602`; `snapshot.py:91-97`; property in models.py |
| `cli.py` | `formatters/select.py` | `explain_tiers` reading `m.health` + snapshot `status_fetched_at` | ✓ WIRED | `cli.py:403`; `select.py:166-180` |
| `engine/criteria.py` | `engine/tiers.py` | `health_reasons` imported and consumed by `_apply_filters` before Pareto | ✓ WIRED | `tiers.py:13` import, `:79` |
| `engine/criteria.py` | `engine/criteria.py` | Same helper in `exclusion_reasons` before the free-tier early return | ✓ WIRED | `criteria.py:148-150` before `:151` |
| `cli_parser.py` | `cli.py` | Two `store_true` flags wired into `SelectionCriteria` | ✓ WIRED | `cli.py:290-291` |
| `scripts/optimizer_issue/common.py` | snapshot metadata | `build_models_rows` reads `metadata.health` + `metadata.status_fetched_at` per row | ✓ WIRED | `common.py:661` |
| `formatters/table.py` | `formatters/select.py` | `format_health(m)` renders the Health cell from run-scoped `m.health` | ✓ WIRED | `select.py:26` import, `:448` |
| `ingest/status.py` | `engine/pareto.py` | No data path (`observed_tps` never reaches `speed_tps`), locked by permutation test | ✓ WIRED (absent by design) | `speed_tps` only from AA; no health in pareto.py; `test_health_non_scoring_invariants` |
| `engine/diff.py` | snapshot metadata | Health never enumerated as a capability field | ✓ WIRED (absent by design) | No health reference in diff.py; `test_diff_ignores_health_only_changes` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `formatters/select.py` `_health_object` | `m.health` | `attach_health` ← `Snapshot.metadata.health` ← `parse_status(status feed)` | Yes (`test_status_health_reaches_select_explanation` attaches parsed fixture health and it reaches `explanations.<tier>.health`) | ✓ FLOWING |
| `scripts/optimizer_issue/common.py` `_health_row` | `row["health"]` | `snapshot_payload.metadata.health` + `status_fetched_at` | Yes (`test_models_rows_carry_health` covers matched and unmatched rows) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Status parser/projection/degradation/credential suite | `uv run pytest tests/test_ingest.py -k status -q` | 23 passed | ✓ PASS |
| Health gate engine matrix + invariants | `uv run pytest tests/test_engine.py -k health -q` | 29 passed | ✓ PASS |
| Health CLI end-to-end (flags, prefer, unavailable, gate error) | `uv run pytest tests/test_cli.py -k "health or status_unavailable" -q` | 4 passed | ✓ PASS |
| Health formatter/table/settings echo | `uv run pytest tests/test_formatters.py -k health -q` | 2 passed | ✓ PASS |
| Diff ignores health-only change | `uv run pytest tests/test_diff.py -k health -q` | 1 passed | ✓ PASS |
| models.json rows + fixture refresh | `uv run pytest tests/test_render_issue.py tests/test_refresh_test_fixtures.py -k health -q` | 3 passed | ✓ PASS |
| Status source provenance set | `uv run pytest tests/test_matching_provenance.py -k test_source_provenance_records_digests_not_bodies -q` | 1 passed | ✓ PASS |
| Baseline golden with new settings keys | `uv run pytest tests/test_baseline_golden.py -q` | 3 passed | ✓ PASS |
| Full offline gate | `uv run pytest -q` | 572 passed, 18 skipped | ✓ PASS |
| Lint/format | `uv run ruff check` / `uv run ruff format --check .` | All checks passed / 91 files already formatted | ✓ PASS |
| Live status contract collected and skipped offline | `uv run pytest tests/live -m live -k status -q` | 1 skipped, 27 deselected | ✓ PASS |

### Probe Execution

No probes are declared or present for this phase (`find scripts -path '*/tests/probe-*.sh'` → none; no probe reference in any PLAN/SUMMARY). Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| REQ-004 | 03-01, 03-03, 03-04 | Status feed ingestion, graceful degradation to `status_source: "unavailable"`, no credentials, additive seven-key `health` in `models.json` and `explanations.<tier>`, unknown for unmonitored, status `tps` never merged with AA `speed_tps` | ✓ SATISFIED | Truths 1-4, 8, 13-15; `test_status_*` suite, `test_models_rows_carry_health`, `test_health_non_scoring_invariants` all pass |
| REQ-005 | 03-02, 03-03, 03-04 | Opt-in `--exclude-outage`/`--exclude-degraded` with clear `excluded[].reasons`; unknown passes (fail-open-but-labelled); BPE math unchanged | ✓ SATISFIED | Truths 5-8, 10; `test_health_gate_*`, `test_exclude_health_outage_flag_end_to_end`, `test_cli_status_unavailable_selection`, `test_cli_exclude_health_gate_empty_pool_is_not_transient_aa` pass |

No orphaned requirements: REQUIREMENTS.md maps only REQ-004 and REQ-005 to Phase 3 (both traced "Complete"), and every plan declares at least one of them (03-01: REQ-004; 03-02: REQ-005; 03-03: REQ-004, REQ-005; 03-04: REQ-004, REQ-005).

### Prohibitions (judgment-tier, LLM-judge verdicts — non-authoritative)

The plans declare prohibitions as plain flagged strings (no `verification: test` tier), so each is a judgment check. Verdicts:

| Prohibition (plan) | Verdict | Backing evidence |
|--------------------|---------|------------------|
| Never send a credential header to the status host (03-01) | HOLDS | No `headers=` in `_get_status_json`; `test_status_no_credentials` asserts no `x-api-key`/`authorization` and URL == STATUS_URL |
| Never merge status `observed_tps` into AA `speed_tps` (03-01) | HOLDS | `speed_tps` assigned only from AA benchmarks (`ingest/snapshot.py:154`); sentinel invariant test |
| Never coerce an absent/unparseable upstream state to operational or outage (03-01) | HOLDS | `_state` returns the verbatim string or `unknown`; gates match exact known-bad states only |
| Never exclude a model whose health is unknown, missing or unparseable (03-02) | HOLDS | `health_reasons` returns `[]` for None health; unknown strings never match the frozensets; reason-matrix test |
| Never blend health into BPE, Pareto quality or `speed_tps` (03-02) | HOLDS | `test_health_non_scoring_invariants` |
| Never apply a health gate after Pareto or to only one filter path (03-02) | HOLDS | `_apply_filters` (pre-Pareto) and `exclusion_reasons` share `health_reasons` |
| Never read per-model health from `rank_row`/explanation as the whole-row source (03-03) | HOLDS | `common.py:661` reads snapshot metadata |
| Never render unknown health as operational or a healthy yes (03-03) | HOLDS | `format_health` returns `?` for None/unknown |
| Never add health to diff capability fields (03-04) | HOLDS | No health reference in `engine/diff.py`; diff test |
| Never assert hard upstream values in the live contract test (03-04) | HOLDS | Structure-only assertions, skip on 5xx, warn on skew |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| — | — | No TBD/FIXME/XXX/TODO/HACK/PLACEHOLDER markers in any phase-modified source file (re-scanned at HEAD) | — | None |
| `src/opencode_go_model_optimizer/ingest/status.py` | 67 | Unparenthesized `except OverflowError, ValueError:` tuple | ℹ️ Info | Valid for every supported Python (`requires-python = ">=3.15"`); style only, ruff clean |

No stub or hollow implementations: the `unknown` health fallbacks are deliberate, labelled defaults, not placeholders, and every projection is populated from real snapshot/filter data.

### Notes

- Re-verified at HEAD `9a65b62` because phases 05 and 06 edited covered files (notably `formatters/select.py`, `ingest/models.py` and the tests) after the previous report. All fifteen truths still hold, the full suite is green, and the covered-input fingerprint was recomputed (`d8da8619…` vs the previous `c8810cb9…`), which is the expected change from those later edits.
- Since the previous report, `_HEALTH_GATES` was simplified from 3-tuples to `(flag, states)` pairs and `_bare_id` was consolidated into the shared `bare_model_id`/`_short_model_id` helper. Both preserve the phase contract: the reason string is still `health state {state} (--exclude-{flag})`, and health keys are still bare model ids derived from the full id by one helper. No regression.
- Post-review changes from the original implementation round: 03-REVIEW.md found 1 critical (CR-01: unhandled parser exceptions escaping the best-effort boundary), 1 warning (WR-01: non-finite speeds serializing as `Infinity`) and 5 info findings; 03-REVIEW-FIX.md records all 7 fixed. The fixes are present at HEAD (`_positive` rejects non-finite values; `fetch_status` catches at the boundary).
- The GSD `verify.artifacts` / `verify.key-links` verbs return zero items for these plans because `must_haves.artifacts`/`key_links` are declared as plain strings rather than the structured object shape; both were verified manually above.
- The opt-in live status run (`OCGO_LIVE=1`) against the real upstream feed was not executed here: it needs network access and is exercised by the scheduled workflow. The offline skip behavior, which is what the plan's acceptance criteria require, is verified.
- Security audit (03-SECURITY.md): SECURED, 10/10 threats closed (8 mitigated, 2 accepted); no unregistered flags.

---

_Verified: 2026-12-22T17:16:35Z_
_Verifier: the agent (gsd-verifier)_
