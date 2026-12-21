---
phase: 03-status-health-end-to-end
verified: 2026-12-21T02:15:40Z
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
covered_digest: "v4:sha256:c8810cb91fc43e9a7e4cbe49d1ecda47a2c840c9d0a64c6e4bb943298fa0e908"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 3: Status / Health End-to-End Verification Report

**Phase Goal:** Consumers see orthogonal, non-scoring `health` metadata for monitored models and an honest `unknown` for everything else, can opt in to excluding outage/degraded models, and a status outage can never break selection, ranking, or exit codes.
**Verified:** 2026-12-21T02:15:40Z
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `models.json` and `select.json` `explanations.<tier>` carry the seven-key `health` object (`state`, `degraded_windows_7d`, `outage_windows_7d`, `observed_ttft_s`, `observed_tps`, `fetched_at`, scope) for every tier including an empty one and every models.json row; `select.json` keeps `schema_version: 1` and the snapshot stays v4 | ✓ VERIFIED | `formatters/select.py:166-180` (`_health_object`, explicit unknown skeleton in both branches); `scripts/optimizer_issue/common.py:528-548,661`; `SNAPSHOT_SCHEMA_VERSION = 4` (`ingest/models.py:19`); `schema_version: 1` at `formatters/select.py:117`. Tests `test_status_health_reaches_select_explanation`, `test_models_rows_carry_health` pass. CLI run on the fixture: all 4 tiers carry exactly the 7 keys. |
| 2 | A model absent from the status breakdowns maps to `state: "unknown"`, never penalized or inferred from its name; near-match ids, `base` targets and ids from `payg`/`free` stay unknown | ✓ VERIFIED | `ingest/status.py:42-53` (`_go_breakdown` consults only the `go` component), `parse_status` matches the exact entry id and never follows `base`; `ingest/snapshot.py:91-97` `attach_health` resolves by exact bare id. Tests `test_status_parse_exact_go_id`, `test_status_parse_near_match_and_base_unknown` pass. Pre-health fixture loads `health: {}`, every row reads `unknown`. |
| 3 | The status source is exactly unauthenticated `GET https://status.opencode.ai/api/status`; 404/HTML, 5xx, timeout, wrong content type and invalid JSON degrade to `status_source: "unavailable"`, health empty, the snapshot still succeeds, exit codes 1/4 are unchanged, and no AA credential header is sent | ✓ VERIFIED | `ingest/status.py:20,31-39` (no `headers=`), `:124-143` (`fetch_status` catches `Exception`, error strings carry only type/HTTP code); `ingest/snapshot.py:505,513,532-542,617-618` (future in the existing ThreadPool, warning, `status_source` live/unavailable). Tests `test_status_unavailable_degrades` (404/HTML, 500, wrong ctype, invalid JSON, timeout), `test_status_no_credentials`, `test_status_outage_preserves_exit_codes` (4 transient AA / 1 real AA), `test_status_snapshot_roundtrip` (fetch exits 0, exactly one warning) all pass. |
| 4 | Health metadata persists through snapshot save/load, and a pre-health v4 payload loads with empty health and `status_source: "unknown"` | ✓ VERIFIED | `test_status_snapshot_roundtrip` passes (round-trip preserves health map and provenance; `tests/fixtures/live_snapshot.json` loads `health == {}`, `status_source == "unknown"`). Direct check: fixture loads schema 4 with `health {}`, `status_source unknown`, `status_fetched_at None`, `status_stale None`. |
| 5 | `--exclude-outage` excludes only outage; `--exclude-degraded` excludes degraded and outage; both filter paths agree and record `health state {state} (--exclude-{flag})` in `excluded[].reasons`; unknown/missing/other states pass both (fail-open-but-labelled) | ✓ VERIFIED | `engine/criteria.py:108-129` (`_HEALTH_GATES`, `health_reasons`, `active_health_gates`), `:148-150` (in `exclusion_reasons`, before the free-tier early return); `engine/tiers.py:79` (in `_apply_filters`, pre-Pareto). Tests `test_health_gate_outage_reason`, `test_health_gate_reason_matrix` (6 states × 4 flag combos, both-flag ordering), `test_health_gate_empty_health_map_passes`, `test_exclude_health_outage_flag_end_to_end` pass. |
| 6 | The free pool shares the gate, `--prefer` cannot bypass it (a health-excluded pin warns instead of vanishing), and an empty paid pool names the active health gates instead of blaming Artificial Analysis | ✓ VERIFIED | `engine/tiers.py:195-205` (gates in `CapabilityGateError`); `cli.py:320-331` (`excluded by health filters` after privacy → capability). Tests `test_health_free_pool_gate`, `test_health_prefer_cannot_bypass`, `test_cli_exclude_health_gate_empty_pool_is_not_transient_aa` (exit 1, names `--exclude-outage`, no AA-missing message) pass. |
| 7 | With the status feed unavailable and both flags set, selection is identical to a run with no flags (a status outage can never empty a tier) | ✓ VERIFIED | `test_cli_status_unavailable_selection` sets `status_source="unavailable"`, `health={}`, compares `tiers` with and without both flags and asserts every tier non-empty; passes. |
| 8 | Pareto invariant: permuting or removing all health data reproduces tiers, BPE, rank, effective quality and `speed_tps`; status `observed_tps` never appears in AA `speed_tps`; gating is pre-Pareto and adds no health term to BPE; the settings echo gains flat `exclude_outage`/`exclude_degraded` keys | ✓ VERIFIED | `tests/test_engine.py:497-540` `test_health_non_scoring_invariants` (full-outage and sparse health, sentinel `9999.0`, per-id rank/bpe/quality/speed_tps, explain speed_tps) passes. Grep confirms `speed_tps` is assigned only from AA benchmarks (`ingest/snapshot.py:153-154`) and read by pareto/tiers/diff; no health path writes it. `formatters/select.py:137-138` echoes both keys. |
| 9 | The `--explain` select table has a Health column immediately after Reasoning, and the unknown cell is visibly distinct from operational | ✓ VERIFIED | `formatters/table.py:36-41` (`format_health`: `?` for None/empty/unknown, `ok`/`deg`/`out`, verbatim otherwise); `formatters/select.py:448` header/cell placement after Reasoning. `test_health_table_column` passes (asserts header position and `?`, `?`, `ok`, `deg`, `out`). |
| 10 | The issue Run Settings line echoes both health filter states, defaulting to False for older payloads | ✓ VERIFIED | `formatters/markdown.py:275-276` uses `settings.get('exclude_outage', False)` / `.get('exclude_degraded', False)`. `test_render_run_settings_lines_shows_health_filters` passes (True labels, absent keys render False). |
| 11 | `refresh_test_fixtures` clears health and status provenance so renamed ids can never leave dangling health keys | ✓ VERIFIED | `scripts/refresh_test_fixtures.py:151-154` resets `health`, `status_source`, `status_fetched_at`, `status_stale` beside the `sources` reset. `test_rename_snapshot_clears_health` passes. |
| 12 | No projection is built from a null-dropping dump: `rank.json` rows and the `rank_row`/`snap_row`/explanation whole-row choice cannot erase a null health field | ✓ VERIFIED | `scripts/optimizer_issue/common.py:661` assigns `row["health"]` after the whole-row choice and nothing overwrites it; `_health_row` starts from an explicit seven-key skeleton. Malformed metadata is guarded (`test_health_row_tolerates_malformed_metadata` passes). |
| 13 | A snapshot pair differing only in health metadata produces no diff (has_changes false) and no capability change entries | ✓ VERIFIED | `engine/diff.py` contains no health reference (grep); `test_diff_ignores_health_only_changes` passes, including a save/load round-trip proving the metadata really differs. |
| 14 | The live status contract asserts reachability, JSON content type and structural keys only, warns instead of failing on go/catalogue skew, skips on 5xx, and is skipped unless OCGO_LIVE=1; the provenance test shape-checks the status entry only when recorded | ✓ VERIFIED | `tests/live/test_contract.py:100-135` (no upstream id/state/count hardcoded; `pytestmark = pytest.mark.live`). `uv run pytest tests/live -m live -k status -q` → `1 skipped, 19 deselected` offline. |
| 15 | Reference docs describe both flags, the fail-open rule, the health explanation object, the settings keys, the snapshot status provenance and the models.json health key; the full offline suite, ruff check and ruff format --check pass | ✓ VERIFIED | `docs/reference/cli.md:135-136,148-149`; `docs/reference/outputs.md:98-99,123-125,143,168,175,185,190,350`. Gate: `uv run pytest -q` → 513 passed, 14 skipped; `uv run ruff check` → All checks passed; `uv run ruff format --check .` → 83 files already formatted. |

**Score:** 15/15 truths verified (0 present, behavior-unverified)

### Deferred Items

None. Every must-have is met in this phase.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/opencode_go_model_optimizer/ingest/status.py` | Status fetch/parse module | ✓ VERIFIED | Exists, substantive (143 lines), wired via `ingest/snapshot.py:58,513` |
| `src/opencode_go_model_optimizer/ingest/models.py` | `ModelHealth`, metadata, run-scoped property | ✓ VERIFIED | `ModelHealth` (7 fields), `SnapshotMetadata.health/status_*`, `NormalizedModel.health` property over `_health` PrivateAttr; `"health"` not in `model_fields` |
| `src/opencode_go_model_optimizer/ingest/snapshot.py` | Fetch wiring, `attach_health`, `create_snapshot` kwargs | ✓ VERIFIED | `attach_health` at :91; create_snapshot at :285-323; status future at :513 |
| `src/opencode_go_model_optimizer/formatters/select.py` | `_health_object` + explanation key | ✓ VERIFIED | :166-180, :214, :235; settings echo :137-138 |
| `tests/fixtures/status.json` | Synthetic status payload | ✓ VERIFIED | 9607 bytes, 56 history buckets, go/payg/free components, duplicates and near-matches |
| `src/opencode_go_model_optimizer/engine/criteria.py` | `_HEALTH_GATES`, `health_reasons`, `active_health_gates` | ✓ VERIFIED | :108-129, exclusion clause :148-150 |
| `src/opencode_go_model_optimizer/engine/tiers.py` | Health clause pre-Pareto + gate error | ✓ VERIFIED | :79 filter clause; :195-205 gate error |
| `src/opencode_go_model_optimizer/cli_parser.py` | Two flags on shared parent | ✓ VERIFIED | :259-265 |
| `scripts/optimizer_issue/common.py` | Seven-key row projection | ✓ VERIFIED | `_HEALTH_KEYS` :517, `_health_row` :528, per-row :661 |
| `scripts/refresh_test_fixtures.py` | Health/status reset on rename | ✓ VERIFIED | :151-154 |
| `src/opencode_go_model_optimizer/formatters/table.py` | `format_health` | ✓ VERIFIED | :36-41 |
| `src/opencode_go_model_optimizer/formatters/markdown.py` | Run Settings echo | ✓ VERIFIED | :275-276 |
| `tests/test_engine.py`, `tests/test_diff.py`, `tests/live/test_contract.py` | Invariants + live contract | ✓ VERIFIED | Named tests exist and pass/skip as designed |
| `docs/reference/cli.md`, `docs/reference/outputs.md` | Health documentation | ✓ VERIFIED | Flags, fail-open rule, seven keys, provenance, models.json key, schema stability |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `ingest/status.py` | `ingest/snapshot.py` | `fetch_status` in ThreadPool, result through `create_snapshot(status=..., status_source=...)` | ✓ WIRED | snapshot.py:513 submit; :617-618 pass |
| `ingest/models.py` | `cli.py` | `attach_health` resolving `SnapshotMetadata.health` onto `NormalizedModel.health` | ✓ WIRED | cli.py:582,602; snapshot.py:91-97; property at models.py:145-151 |
| `cli.py` | `formatters/select.py` | `explain_tiers` reading `m.health` + snapshot `status_fetched_at` | ✓ WIRED | cli.py:403; select.py:166-180 |
| `engine/criteria.py` | `engine/tiers.py` | `health_reasons` imported and consumed by `_apply_filters` before Pareto | ✓ WIRED | tiers.py:13 import, :79 |
| `engine/criteria.py` | `engine/criteria.py` | Same helper in `exclusion_reasons` before the free-tier early return | ✓ WIRED | criteria.py:148-150 before :151 |
| `cli_parser.py` | `cli.py` | Two `store_true` flags wired into `SelectionCriteria` | ✓ WIRED | cli_parser.py:259-265; cli.py:290-291 |
| `scripts/optimizer_issue/common.py` | snapshot metadata | `build_models_rows` reads `metadata.health` + `metadata.status_fetched_at` per row | ✓ WIRED | common.py:661; consumed by `data_page.py:162` for models.json |
| `formatters/table.py` | `formatters/select.py` | `format_health(m)` renders the Health cell from run-scoped `m.health` | ✓ WIRED | select.py:26 import, :448 |
| `ingest/status.py` | `engine/pareto.py` | No data path (observed_tps never reaches speed_tps), locked by permutation test | ✓ WIRED (absent by design) | grep: speed_tps only from AA; `test_health_non_scoring_invariants` |
| `engine/diff.py` | snapshot metadata | Health never enumerated as a capability field | ✓ WIRED (absent by design) | No health reference in diff.py; `test_diff_ignores_health_only_changes` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `formatters/select.py` `_health_object` | `m.health` | `attach_health` ← `Snapshot.metadata.health` ← `parse_status(status feed)` | Yes (tests attach parsed fixture health and it reaches `explanations.<tier>.health`) | ✓ FLOWING |
| `scripts/optimizer_issue/common.py` `_health_row` | `row["health"]` | `snapshot_payload.metadata.health` + `status_fetched_at` | Yes (`test_models_rows_carry_health` covers matched and unmatched rows) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| CLI exposes both health flags | `opencode-go-model-optimizer select --help` | `--exclude-outage`, `--exclude-degraded` listed | ✓ PASS |
| `select --explain` emits seven-key health for every tier incl. the empty free tier, pre-health fixture reads unknown | `select --plan go --explain --format json --snapshot tests/fixtures/live_snapshot.json` | 4 tiers, each health key set == 7 keys, state unknown; `status_source: unknown` | ✓ PASS |
| Pre-health v4 snapshot loads with defaults | `load_snapshot('tests/fixtures/live_snapshot.json')` | schema 4, health {}, status_source unknown | ✓ PASS |
| Live status contract collected and skipped offline | `uv run pytest tests/live -m live -k status -q` | `1 skipped, 19 deselected` | ✓ PASS |

### Probe Execution

No probes are declared or present for this phase (`find scripts -path '*/tests/probe-*.sh'` → none; no probe reference in any PLAN/SUMMARY). Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| REQ-004 | 03-01, 03-03, 03-04 | Status feed ingestion, graceful degradation to `status_source: "unavailable"`, no credentials, additive seven-key `health` in `models.json` and `explanations.<tier>`, unknown for unmonitored, status `tps` never merged with AA `speed_tps` | ✓ SATISFIED | Truths 1-4, 8, 13-15; `test_status_*` suite, `test_models_rows_carry_health`, `test_health_non_scoring_invariants` all pass |
| REQ-005 | 03-02, 03-03, 03-04 | Opt-in `--exclude-outage`/`--exclude-degraded` with clear `excluded[].reasons`; unknown passes (fail-open-but-labelled); BPE math unchanged | ✓ SATISFIED | Truths 5-8, 10; `test_health_gate_*`, `test_exclude_health_outage_flag_end_to_end`, `test_cli_status_unavailable_selection`, `test_cli_exclude_health_gate_empty_pool_is_not_transient_aa` pass |

No orphaned requirements: REQUIREMENTS.md maps only REQ-004 and REQ-005 to Phase 3, and every plan declares at least one of them (03-01: REQ-004; 03-02: REQ-005; 03-03: REQ-004, REQ-005; 03-04: REQ-004, REQ-005).

### Prohibitions (judgment-tier, LLM-judge verdicts — non-authoritative)

The plans declare prohibitions as plain flagged strings (no `verification: test` tier), so each is a judgment check. Verdicts:

| Prohibition (plan) | Verdict | Backing evidence |
|--------------------|---------|------------------|
| Never send a credential header to the status host (03-01) | HOLDS | No `headers=` in `_get_status_json`; `test_status_no_credentials` asserts no `x-api-key`/`authorization` and URL == STATUS_URL |
| Never merge status `observed_tps` into AA `speed_tps` (03-01) | HOLDS | `speed_tps` assigned only from AA benchmarks; sentinel invariant test |
| Never coerce an absent/unparseable upstream state to operational or outage (03-01) | HOLDS | `_state` returns verbatim or `unknown`; gates match exact known-bad states only |
| Never exclude a model whose health is unknown, missing or unparseable (03-02) | HOLDS | `health_reasons` returns `[]` for None health; unknown strings never match the frozensets; reason-matrix test |
| Never blend health into BPE, Pareto quality or `speed_tps` (03-02) | HOLDS | `test_health_non_scoring_invariants` |
| Never apply a health gate after Pareto or to only one filter path (03-02) | HOLDS | `_apply_filters` (pre-Pareto) and `exclusion_reasons` share `health_reasons` |
| Never read per-model health from `rank_row`/explanation as the whole-row source (03-03) | HOLDS | `common.py:661` reads snapshot metadata |
| Never render unknown health as operational or a healthy yes (03-03) | HOLDS | `format_health` returns `?` for None/empty/unknown |
| Never add health to diff capability fields (03-04) | HOLDS | No health reference in `engine/diff.py`; diff test |
| Never assert hard upstream values in the live contract test (03-04) | HOLDS | Structure-only assertions, skip on 5xx, warn on skew |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| — | — | No TBD/FIXME/XXX/TODO/HACK/PLACEHOLDER markers in any phase-modified source file | — | None |
| `src/opencode_go_model_optimizer/ingest/status.py` | 67 | Unparenthesized `except OverflowError, ValueError:` tuple | ℹ️ Info | Valid for every supported Python (`requires-python = ">=3.15"`; verified it catches both types); style only, ruff clean |

No stub or hollow implementations: the `unknown` health fallbacks are deliberate, labelled defaults, not placeholders, and every projection is populated from real snapshot/filter data.

### Notes

- Post-review changes: 03-REVIEW.md found 1 critical (CR-01: unhandled parser exceptions escaping the best-effort boundary), 1 warning (WR-01: non-finite speeds serializing as `Infinity`) and 5 info findings; 03-REVIEW-FIX.md records all 7 fixed (commits `561b3e0`..`aad9736`). The fixes are present in the code and covered by 7 added tests (suite grew from 506 to 513 passed).
- IN-02 removed `StatusSnapshot.updated_at`/`_epoch_ms_iso` and the tests that only exercised them (the value was never consumed; persisting it would have changed the snapshot JSON contract). `test_status_epoch_ms_guard` and `test_status_updated_at_and_ttft_are_never_load_bearing` therefore no longer exist (the latter is now `test_status_ttft_is_never_load_bearing`). This is a task-level detail, not one of the plan's must-haves, and it is documented in 03-REVIEW-FIX.md.
- The GSD `verify.artifacts` / `verify.key-links` verbs return zero items for these plans because `must_haves.artifacts`/`key_links` are declared as plain strings rather than the structured object shape; both were verified manually above.
- The opt-in live status run (`OCGO_LIVE=1`) against the real upstream feed was not executed here: it needs network access and is exercised by the scheduled workflow. The offline skip behavior, which is what the plan's acceptance criteria require, is verified.
- Security audit (03-SECURITY.md): SECURED, 10/10 threats closed (8 mitigated, 2 accepted); no unregistered flags.

---

_Verified: 2026-12-21T02:15:40Z_
_Verifier: the agent (gsd-verifier)_
