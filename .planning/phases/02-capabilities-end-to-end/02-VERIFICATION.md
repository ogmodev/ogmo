---
phase: 02-capabilities-end-to-end
verified: 2026-12-19T00:25:28Z
status: passed
score: 15/15 must-haves verified
covered_files: [".planning/phases/02-capabilities-end-to-end/02-01-PLAN.md", ".planning/phases/02-capabilities-end-to-end/02-01-SUMMARY.md", ".planning/phases/02-capabilities-end-to-end/02-02-PLAN.md", ".planning/phases/02-capabilities-end-to-end/02-02-SUMMARY.md", ".planning/phases/02-capabilities-end-to-end/02-03-PLAN.md", ".planning/phases/02-capabilities-end-to-end/02-03-SUMMARY.md", ".planning/phases/02-capabilities-end-to-end/02-04-PLAN.md", ".planning/phases/02-capabilities-end-to-end/02-04-SUMMARY.md", "docs/reference/cli.md", "docs/reference/outputs.md", "pyproject.toml", "scripts/optimizer_issue/common.py", "src/opencode_go_model_optimizer/cli.py", "src/opencode_go_model_optimizer/cli_parser.py", "src/opencode_go_model_optimizer/engine/__init__.py", "src/opencode_go_model_optimizer/engine/criteria.py", "src/opencode_go_model_optimizer/engine/diff.py", "src/opencode_go_model_optimizer/engine/tiers.py", "src/opencode_go_model_optimizer/formatters/markdown.py", "src/opencode_go_model_optimizer/formatters/select.py", "src/opencode_go_model_optimizer/formatters/table.py", "src/opencode_go_model_optimizer/ingest/catalogue.py", "src/opencode_go_model_optimizer/ingest/models.py", "src/opencode_go_model_optimizer/ingest/models_dev.py", "src/opencode_go_model_optimizer/ingest/snapshot.py", "tests/test_baseline_golden.py", "tests/test_cli.py", "tests/test_diff.py", "tests/test_engine.py", "tests/test_formatters.py", "tests/test_ingest.py", "tests/test_render_issue.py"]
covered_digest: "v4:sha256:2e329e05ce252f87c7cc0fd4ea14f60c9943f833fe093fac80675c80bd6c8f23"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 14/15
  gaps_closed:
    - "The full offline suite, ruff check and ruff format --check are green after the docs change"
  gaps_remaining: []
  regressions: []
---

# Phase 2: Capabilities End-to-End Verification Report

**Phase Goal:** Every model carries tri-state capability metadata that consumers can gate on, and `--require-vision` / `--require-tools` / `--require-reasoning` exclude any model whose required capability is not proven true. Entry gate: the discuss-phase decision on snapshot version is recorded before coding — the snapshot stays `SNAPSHOT_SCHEMA_VERSION=4`.
**Verified:** 2026-12-19T00:25:28Z
**Status:** passed
**Re-verification:** Yes — after gap closure (commit `797f782`)

## Goal Achievement

### Observable Truths

Roadmap Success Criteria (SC1–SC5) merged with PLAN must_haves truths, deduplicated. Every claim below was re-derived by this verifier from source, tests, the CLI, and a full-suite run; SUMMARY.md claims were treated as hypotheses. On re-verification, truth #15 was re-checked from the fixed repository state and the previously verified truths received a regression check (full suite, source-tree format check, and key-symbol presence).

| # | Truth | Status | Evidence |
| - | ----- | ------ | -------- |
| 1 | Entry gate: the discuss decision on snapshot version is recorded before coding and the snapshot stays `SNAPSHOT_SCHEMA_VERSION=4` | ✓ VERIFIED | 02-CONTEXT.md / 02-DISCUSSION-LOG.md record "Stay on v4" (commit `a1d0875`, before plans `db23da7` and code `c53ec15`); `SNAPSHOT_SCHEMA_VERSION = 4` at `ingest/models.py:19`; no v5 migration anywhere. Regression: constant still 4. |
| 2 | SC1: snapshots, models.json and `explanations.<tier>` carry `vision`, `tool_calling`, `reasoning`, `structured_output` as only true/false/null; absent upstream stays null (never false); vision true only for an image input modality, never mere attachment | ✓ VERIFIED | `NormalizedModel` fields `StrictBool \| None = None` (`ingest/models.py:105-110`); `catalogue._image_input` matches `image*` tokens only and `models_dev._extract_metadata` never reads `attachment` (`models_dev.py:41-46`); explicit key construction in `explain_tiers` (`formatters/select.py:189-193, 206-213`) and `_capability_row` (`scripts/optimizer_issue/common.py:517-542`); tests `test_catalogue_capabilities_extraction`, `test_models_dev_attachment_is_not_vision`, `test_explain_tiers_all_tiers_have_keys`, `test_models_rows_carry_capabilities` pass in the re-run suite. |
| 3 | SC1: any published `max_output` equals `limit.output`, with no second stored copy | ✓ VERIFIED | `explain_tiers` emits `"max_output": m.limit.output` (`formatters/select.py:189`); `"max_output" not in NormalizedModel.model_fields` (asserted by `test_explain_tiers_max_output_alias`); real CLI run on the fixture: all four tiers' `max_output` equal the snapshot's `limit.output` (262144/270000/270000/4194304); grep of `src/` shows only projection uses, no stored field. |
| 4 | SC2: each `--require-*` flag excludes false/null/missing from the pick with a named reason in `excluded[].reasons`; flags echoed in `settings`; no flag excludes nothing | ✓ VERIFIED | `criteria._CAPABILITY_GATES` (3 rows) + fail-closed `is not True` predicate (`criteria.py:83-96`); `settings_payload` echoes the three flags (`select.py:133-135`); observed JSON: settings false by default; `--require-vision` on the fixture exits 1 with `CapabilityGateError ... (active capability gates: --require-vision)`; tests `test_capability_gate_matrix_all_flags`, `test_capability_gate_no_flag_excludes_nothing`, `test_require_vision_excludes_unproven`, `test_require_tools_and_reasoning_flags_echo_and_exclude` pass in the re-run suite. Regression: the three flags are still parsed (`cli_parser.py:244-257`) and the predicate is still `is not True` (`criteria.py:95`). |
| 5 | SC3: the same fail-closed gates apply inside the free pool and `--prefer` cannot bypass them | ✓ VERIFIED | `_apply_filters` (with `not capability_reasons`) runs before `_allocate_tiers`/`_seed_selection`, and the free pool ranks the same filtered `evaluated` list (`engine/tiers.py:62-81, 258-285`); tests `test_capability_gate_free_pool`, `test_capability_gate_prefer_cannot_bypass`, `test_prefer_capability_excluded_warns_named_reason` pass in the re-run suite. |
| 6 | SC4: catalogue values win per field; models.dev only fills fields the catalogue leaves unknown | ✓ VERIFIED | `_merge_capabilities` fills only when `getattr(m, field) is None` (`ingest/snapshot.py:102-107`); `test_merge_capabilities_catalogue_wins_over_models_dev` and `test_structured_output_absent_is_null` (catalogue False survives models.dev True) pass in the re-run suite. |
| 7 | SC5: `diff` across the milestone boundary loads the pre-capabilities snapshot additively (null → true/false) without a version rejection; pre-capability v4 payloads load and round-trip with nulls | ✓ VERIFIED | `_validate_snapshot_payload` optional set includes `CAPABILITY_FIELDS` (`snapshot.py:336-338`); `tests/fixtures/live_snapshot.json` is `schema_version: 4` with zero capability keys and loads (CLI run exit 0); tests `test_snapshot_lifecycle_pre_capability_v4_loads`, `test_snapshot_lifecycle_capability_values_roundtrip`, `test_diff_reports_capability_change_across_milestone_boundary` (asserts `(None, True)` / `(None, False)` from a genuinely stripped payload) pass in the re-run suite. |
| 8 | `structured_output` absent upstream is null, never false, is published in explanations without a CLI flag, and has no `--explain` column | ✓ VERIFIED | No `--require-structured-output` in `cli_parser.py`; headers list has no Structured column (`select.py:392`); explanations key present via `test_explain_tiers_structured_output_key`; `test_structured_output_absent_is_null` passes in the re-run suite. |
| 9 | Every `explanations.<tier>`, including an empty tier, contains the four capabilities plus `max_output` | ✓ VERIFIED | `explain_tiers` both branches (`select.py:176-214`); `test_explain_tiers_capability_keys`, `test_explain_tiers_all_tiers_have_keys` pass in the re-run suite; observed on a real CLI JSON run. |
| 10 | models.json rows always carry the four capability keys plus `max_output`, preserving null even though rank.json serializes with `exclude_none` | ✓ VERIFIED | `_capability_row(snap_row, rank_row, ex)` per-field fallback always emits every key (`common.py:517-542, 623`); `build_models_rows` is the `--models-output` producer (`scripts/render_optimizer_issue.py:192`); `test_models_rows_carry_capabilities` passes in the re-run suite. |
| 11 | `--explain` shows tri-state capability columns where unknown renders `?` and is distinct from `no` | ✓ VERIFIED | `format_capability` (`formatters/table.py:29-33`) + headers `Vision/Tools/Reasoning` (`select.py:392, 421-423`); observed table: `?` for null values; `test_select_table_capability_columns` passes in the re-run suite. |
| 12 | A capability-excluded `--prefer` pin warns with a capability cause, not "not found" | ✓ VERIFIED | `_preferred_issues` reason precedence privacy → capability → not found (`cli.py:299-326`); `test_prefer_capability_excluded_warns_named_reason` passes in the re-run suite. |
| 13 | docs/reference/cli.md documents `--require-vision`, `--require-tools`, `--require-reasoning` with fail-closed semantics | ✓ VERIFIED | Rows at `docs/reference/cli.md:131-133` plus the fail-closed paragraph at 140-143 ("only a published `true` proves the capability"). |
| 14 | docs/reference/outputs.md documents the settings keys, explanation capability keys plus `max_output` as a `limit.output` alias, models.json row keys and diff capability fields | ✓ VERIFIED | `outputs.md:95-97, 137, 160-161, 299, 323` — all key names match the shipped projections. |
| 15 | The full offline suite, ruff check and `ruff format --check` are green after the docs change | ✓ VERIFIED | Re-run after `797f782`: `uv run pytest -q` → 452 passed, 13 skipped (pre-existing env-gated); `uv run ruff check` → All checks passed (exit 0); `uv run ruff format --check .` → 82 files already formatted (exit 0); narrowed `uv run ruff format --check src tests scripts` → 65 files already formatted (exit 0), so the `.planning` exclusion in `pyproject.toml` hides no shipped code. |

**Score:** 15/15 truths verified (0 present, behavior-unverified)

### Required Artifacts

`verify.artifacts` returned `total: 0` for all four plans (exit 1): the PLAN frontmatter declares artifacts as bare paths or symbol names rather than `path:` mappings, so the verb parses none. Each artifact was therefore checked manually (exists → substantive → wired); on re-verification the same set was spot-checked and none changed since the only new commit (`797f782`) touches `pyproject.toml`.

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `ingest/models.py` | Four flat tri-state capability fields, v4 unchanged, no stored max_output | ✓ VERIFIED | `StrictBool \| None` fields; `SNAPSHOT_SCHEMA_VERSION = 4` (line 19); no `max_output` field. |
| `ingest/catalogue.py` | `_supported`, `_image_input`, `_extract_capabilities` wired into `model_from_dict` | ✓ VERIFIED | Lines 114-142, splatted at line 233; strict `type(...) is bool`; image-token predicate. |
| `ingest/models_dev.py` | `_tri_state_bool` + capability keys in `_extract_metadata`, attachment never read | ✓ VERIFIED | Lines 16-55; comment at 41 documents the attachment exclusion. |
| `ingest/snapshot.py` | `CAPABILITY_FIELDS`, `_merge_capabilities` None-fill, optional validator set | ✓ VERIFIED | Lines 99-107, 133, 336-338. |
| `engine/criteria.py` | `require_vision/tools/reasoning`, `_CAPABILITY_GATES`, `capability_reasons`, capability branch in `exclusion_reasons` | ✓ VERIFIED | Lines 29-31, 83-101, 117-119; `is not True` predicate (line 95). |
| `engine/tiers.py` | Gate consumed by `_apply_filters`; distinct `CapabilityGateError` for an emptied pool | ✓ VERIFIED | Lines 54-59, 76, 192-198. |
| `cli_parser.py` / `cli.py` | Three flags parsed and passed into `SelectionCriteria` | ✓ VERIFIED | `cli_parser.py:244-257`; `cli.py:285-287`. |
| `formatters/select.py` | settings echo, capability + max_output keys, tri-state table columns | ✓ VERIFIED | Lines 133-135, 189-193, 209-213, 392, 421-423. |
| `formatters/table.py` | `format_capability` yes/no/? | ✓ VERIFIED | Lines 29-33. |
| `engine/diff.py` | Capability entries in `CAPABILITY_FIELDS` and `_capabilities` | ✓ VERIFIED | Lines 28-38, 116-128; generic loop unchanged. |
| `scripts/optimizer_issue/common.py` | `_CAPABILITY_KEYS`, `_capability_row`, wired in `build_models_rows` | ✓ VERIFIED | Lines 517-542, 623. |
| `docs/reference/cli.md`, `docs/reference/outputs.md` | Capability contract documented | ✓ VERIFIED | See truths 13-14. |
| `tests/test_ingest.py`, `test_engine.py`, `test_formatters.py`, `test_cli.py`, `test_diff.py`, `test_render_issue.py`, `test_baseline_golden.py` | Phase tests, named per plans | ✓ VERIFIED | All named tests exist (grep) and pass in the full re-run suite. |

### Key Link Verification

`verify.key-links` also returned `total: 0` (same bare-string declaration issue); links were checked manually:

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `ingest/models_dev.py` | `ingest/snapshot.py` | `_extract_metadata` capability keys consumed by the None-fill merge | ✓ WIRED | `_merge_capabilities` called from `merge_catalogue_metadata` (snapshot.py:133). |
| `engine/criteria.py` | `engine/tiers.py` | `capability_reasons` imported and consumed by `_apply_filters` | ✓ WIRED | tiers.py:6-13, 76. |
| `cli_parser.py` | `engine/criteria.py` | `--require-*` parsed into `SelectionCriteria` flags by `_criteria_from_args` | ✓ WIRED | cli.py:285-287. |
| `ingest/models_dev.py` | `ingest/snapshot.py` | Per-field None-fill keeps catalogue-known values authoritative | ✓ WIRED | snapshot.py:102-107. |
| `formatters/select.py` | select.json `explanations` | `explain_tiers` explicit key construction (nulls survive) | ✓ WIRED | select.py:176-214; real CLI run shows all keys. |
| `scripts/optimizer_issue/common.py` | models.json rows | `_capability_row` per-field fallback snapshot → rank → explanation | ✓ WIRED | common.py:623; consumed by `render_optimizer_issue.py --models-output`. |
| `engine/diff.py` | diff JSON `capability_changes` | `CAPABILITY_FIELDS` + `_capabilities` through the generic diff loop | ✓ WIRED | diff.py:116-128, 178-186. |
| `docs/reference/outputs.md` | select.json explanations | Documented key names match shipped projections | ✓ WIRED | Grep of both sides agrees. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `NormalizedModel` capability fields | vision/tool_calling/reasoning/structured_output | `catalogue._extract_capabilities` / `models_dev._extract_metadata` → `_merge_capabilities` | Yes — real upstream payloads; absent → None | ✓ FLOWING |
| `explanations.<tier>` | capabilities + max_output | `m.<cap>` / `m.limit.output` | Yes — observed non-null max_output on all tiers | ✓ FLOWING |
| models.json rows | five capability keys | `_capability_row(snapshot, rank, explanation)` | Yes — null preserved from the snapshot source | ✓ FLOWING |
| `diff.capability_changes` | four capability fields | `_capabilities(m)` over both snapshots | Yes — test observes real (None, True) transitions | ✓ FLOWING |
| Gate → exclusion | reasons | `capability_reasons` over real model fields | Yes — CLI exits with the named gate | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Full offline suite | `uv run pytest -q` | 452 passed, 13 skipped (all skips are pre-existing live/browser env gates) | ✓ PASS |
| Lint | `uv run ruff check` | All checks passed (exit 0) | ✓ PASS |
| Format | `uv run ruff format --check .` | 82 files already formatted (exit 0) — was exit 1 before `797f782` | ✓ PASS |
| Format, shipped code only | `uv run ruff format --check src tests scripts` | 65 files already formatted (exit 0) | ✓ PASS |
| Fail-closed gate on the fixture | `select --snapshot tests/fixtures/live_snapshot.json --require-vision` | exit 1, `CapabilityGateError: no models remain after filtering (active capability gates: --require-vision)` — not an AA/transient error | ✓ PASS |
| Published JSON surface | `select --snapshot … --format json --explain` | settings echo the three flags (false); every tier carries the four capabilities + max_output; max_output == limit.output | ✓ PASS |
| Tri-state table | `select --snapshot … --explain --format table` | Vision/Tools/Reasoning columns present; unknown renders `?` | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes are declared or implied by the plans/summaries and none exist in the repository — Step 7c not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| REQ-002 | 02-01, 02-02, 02-03, 02-04 | Tri-state capabilities from catalogue (authoritative) + models.dev, absent ⇒ null never false, vision from image modality not attachment, max_output single-sourced from limit.output, emitted additively in snapshots/models.json/explanations, snapshot stays v4 | ✓ SATISFIED | Truths #1–#3, #6–#11, #13–#14; SC4 regression and v4 boundary tests pass. |
| REQ-003 | 02-01, 02-02, 02-03, 02-04 | Fail-closed `--require-vision/--require-tools/--require-reasoning` wired into both filter paths with rejections in `excluded[].reasons` | ✓ SATISFIED | Truths #4–#5, #12; both filter paths share `capability_reasons`; free pool and `--prefer` regressions pass. |

Traceability cross-check: REQUIREMENTS.md maps exactly REQ-002 and REQ-003 to Phase 2, and both appear in the `requirements:` frontmatter of all four plans (`02-01-PLAN.md:17`, `02-02-PLAN.md:18`, `02-03-PLAN.md:18`, `02-04-PLAN.md:11`). No orphaned requirements, no requirement ID unaccounted for.

### Prohibitions (judgment-tier, non-authoritative)

The plans declare these must-NOTs without a `verification:` tier. Verdicts below are LLM-judge only: **unverified-prohibition — human review recommended.** They are unchanged by the gap fix, which touched only `pyproject.toml`.

| # | Prohibition | Judge verdict | Basis |
| - | ----------- | ------------- | ----- |
| P1 (02-01) | Never coerce an absent upstream capability to false; absence stays null | Satisfied | All readers return None for absence; `StrictBool \| None` defaults; merge fills only non-None. |
| P2 (02-01) | Never treat the models.dev attachment boolean as a vision signal | Satisfied | `attachment` appears only in a comment; pdf-only attachment test yields False/None. |
| P3 (02-02) | Never default an absent capability to false | Satisfied | Same as P1 across both seams. |
| P4 (02-02) | Never gate on truthiness; null must fail when its flag is set | Satisfied | `getattr(m, field) is not True`; matrix covers False/None/missing. |
| P5 (02-02) | Never let a `--prefer` pin bypass a required-capability gate | Satisfied | Seeding runs on the filtered list; engine + CLI tests. |
| P6 (02-03) | Never source published capability keys from rank.json's `exclude_none` dump | Satisfied | Snapshot first, per-field fallback, keys always emitted. |
| P7 (02-03) | Never add a second stored copy of max_output; `limit.output` stays the single anchor | Satisfied | No field on NormalizedModel; alias-only projections. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `scripts/optimizer_issue/common.py`, `ingest/snapshot.py`, `engine/diff.py` | 517 / 99 / 28 | IN-02 (info, left by review-fix): the four capability name tuples and the duplicated bool reader across modules | ℹ️ Info | Drift risk when a fifth capability is added; no current behavior is wrong. Documented in 02-REVIEW-FIX.md. |

The previous ⚠️ Warning (`ruff format --check` red on three planning Markdown files) is resolved: `797f782` added `exclude = [".planning"]` under `[tool.ruff]` in `pyproject.toml`, and `uv run ruff format --check .` now exits 0. The exclusion covers only planning docs (there are no `.py` files under `.planning/`), and a narrowed check over `src tests scripts` is also green.

No debt markers (TBD/FIXME/XXX/TODO/HACK) exist in any file modified by this phase. No stubs: every capability path carries real upstream data or an explicit tri-state None, and the gate reads actual model fields.

### Human Verification Required

None. No UI, real-time, external-service or visual behavior is involved, and every behavior-dependent truth has a passing behavioral test (`behavior_unverified: 0`). The single human decision from the previous report (format the planning Markdown or exclude `.planning` from ruff) was resolved in favor of the exclusion in `797f782`.

### Gaps Summary

No gaps remain. The phase goal is achieved: all five roadmap success criteria and the snapshot-version entry gate verify in the codebase, REQ-002 and REQ-003 are satisfied, both filter paths share one fail-closed capability helper, catalogue precedence and v4 additive compatibility are proven by real tests, and every consumer projection (explanations, models.json, diff, table, prefer warning, docs) is wired and carries null-preserving tri-state data.

The sole previous gap — `ruff format --check .` red on three planning Markdown files — is closed by `797f782`. Re-run evidence: pytest 452 passed / 13 pre-existing skips, `ruff check` clean, `ruff format --check .` clean (82 files), and a narrowed `ruff format --check src tests scripts` clean (65 files). No regressions.

---

_Verified: 2026-12-19T00:25:28Z_
_Verifier: the agent (gsd-verifier)_
