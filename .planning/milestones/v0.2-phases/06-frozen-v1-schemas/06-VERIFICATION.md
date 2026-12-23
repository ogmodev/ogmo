---
phase: 06-frozen-v1-schemas
verified: 2026-12-22T15:17:50Z
reverified: 2026-12-23T00:58:49Z
status: passed
score: 12/12 must-haves verified
covered_files: [".github/workflows/run-optimizer.yml", ".planning/phases/06-frozen-v1-schemas/06-01-PLAN.md", ".planning/phases/06-frozen-v1-schemas/06-01-SUMMARY.md", ".planning/phases/06-frozen-v1-schemas/06-02-PLAN.md", ".planning/phases/06-frozen-v1-schemas/06-02-SUMMARY.md", ".planning/phases/06-frozen-v1-schemas/06-03-PLAN.md", ".planning/phases/06-frozen-v1-schemas/06-03-SUMMARY.md", "docs/how-to/consume-published-json.md", "docs/reference/outputs.md", "docs/schemas/v1/free-matrix.v1.schema.json", "docs/schemas/v1/models.v1.schema.json", "docs/schemas/v1/select.v1.schema.json", "scripts/optimizer_issue/data_page.py", "scripts/published_schemas.py", "tests/conftest.py", "tests/live/__init__.py", "tests/live/test_published_schemas.py", "tests/test_published_schemas.py", "tests/test_render_issue.py"]
covered_digest: "v4:sha256:0e16644be7f9eac2378089336ec701f0607df9cd5899312feb86e5cb03b2e2dc"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 6: Frozen v1 Schemas Verification Report

**Phase Goal:** Consumers can validate every published payload against immutable, versioned v1 schemas, and a payload that breaks the v1 contract fails CI before publish — never replacing the last-good deploy — while the live-contract discipline from Phase 1 stays transient-neutral.
**Verified:** 2026-12-22T15:17:50Z
**Reverified:** 2026-12-23T00:58:49Z (post-deploy closure after PR #114 / deploy green)
**Status:** passed
**Re-verification:** Yes — post-deploy checks verified and closed

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Three v1 schemas exist under `docs/schemas/v1/` as a companion namespace beside the unchanged data artifacts, each Draft 2020-12 `$schema`, versioned `$id` under `https://ogmo.dev/ogmo/schemas/v1/`, open root, `required[]` teeth, generated in serialization mode so `"unlimited"` validates | ✓ VERIFIED | `docs/schemas/v1/{select,models,free-matrix}.v1.schema.json` exist; each `$schema` = Draft 2020-12 and `$id` = `…/v1/<name>.v1.schema.json`; zero `"additionalProperties": false` occurrences across all three; select root `required` = 10 keys incl. `schema_version`/`plans`, `schema_version` is `{"const": 1}`, `plans` → `$ref PlanPayload`; Explanation `required` = 8 always keys and contains `"const": "unlimited"` (3 occurrences); ModelsRow/FreeMatrixRow/Health `required` lists are complete; `docs/schemas/v1` rides `cp -a docs/. out/site/` (run-optimizer.yml:365) so it publishes beside `out/site/*.json` |
| 2 | `uv run python scripts/published_schemas.py --check` exits 0, and `--write` is idempotent (committed schemas byte-identical to generated) | ✓ VERIFIED | Ran `--check` → exit 0; ran `--write` then `git status --porcelain -- docs/schemas/v1 pyproject.toml uv.lock` → empty |
| 3 | The published `select.json` from the frozen fixture validates (incl. `"unlimited"`), an empty-tier explanation (exactly 8 keys) validates, and conditional explanation keys are not required | ✓ VERIFIED | `tests/test_published_schemas.py` 22 passed: `test_select_payload_validates` (validates real CLI payload, asserts `'"unlimited"'`, schema `const`), `test_select_empty_tier_explanation`, `test_select_schema_requires_only_always_emitted_keys` |
| 4 | `models.json` rows from the real `build_models_rows` emitter and `free-matrix.json` rows from `build_rows` validate; unknown health keeps its seven keys | ✓ VERIFIED | `test_models_rows_validate` (13-key rows, empty-health skeleton → `state == "unknown"`, 7 keys), `test_free_matrix_payload_validates`; emitters are the real ones (`render_optimizer_issue.py:191-193` writes the published models.json through `build_models_rows`) |
| 5 | The v0.2-rich payload matrix (capabilities True/False/None, non-null ZDR privacy, operational health) validates for all three artifacts, and empty/failed shapes (four all-null free-matrix rows) validate | ✓ VERIFIED | `test_rich_payloads_validate` (mutates the frozen fixture, asserts tri-state coverage, operational health, `zdr_eligible is True`), `test_empty_shapes_validate` (4 null rows, 8-key explanation), `test_price_multiplier_explanation_validates` |
| 6 | A broken payload (removed required key) makes the validator exit 1 (never the AA-transient 4), names the file and never echoes payload content; the validator cannot import the AA exit-4 path | ✓ VERIFIED | `test_broken_payload_exits_1[select|models|free-matrix]` asserts control 0, then `returncode == 1`, `!= 4`, filename in stderr, model id absent; `scripts/published_schemas.py` imports only stdlib + pydantic and `main` returns 0/1; `test_undecodable_payload_is_reported` covers the non-UTF-8 path |
| 7 | The pre-v0.2 key sets remain subsets of today's output and `schema_version` stays 1 | ✓ VERIFIED | `test_pre_v0_2_keys_are_subsets` passes; `PRE_V0_2_*` constants carry the `a01a720` origin comment; explanation/privacy compared as unions |
| 8 | The optimize job validates `out/site` before upload, the upload `if:` requires `steps.schema.outcome == 'success'`, the schema step has no failure tolerance, and a failed run never replaces the last-good deploy | ✓ VERIFIED | `run-optimizer.yml:411-418` step (`id: schema`, `UV_NO_SYNC`, `--check` then `--validate-dir out/site`, no continue-on-error) sits at 411 between `Run optimizer` (301) and `Upload Docsify site artifact` (424); upload `if:` (425) = `always() && …optimizer_status == '0' && steps.schema.outcome == 'success' && hashFiles(…)`; `publish-pages.yml` package job requires `workflow_run.conclusion == 'success'` |
| 9 | Published select.json, models.json and free-matrix.json fetched over HTTP validate against their v1 schemas, with transport errors / 404 / 5xx skipping | ✓ VERIFIED | Post-deploy live run `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live -q` → `4 passed, 4 deselected in 1.23s` against the deployed `ogmo.dev` artifacts and schemas. Offline regression tests (`test_contract_skew_is_transient`, `test_matching_contract_proceeds`, `test_missing_schema_skips`, `test_transient_responses_skip_and_transport_errors_too`) cover the skip paths. |
| 10 | An in-process free-matrix payload built from the live snapshot validates (failed combos stay null rows) | ✓ VERIFIED | `test_live_free_matrix_payload_validates` passed with `OCGO_LIVE=1` against the real live snapshot |
| 11 | The data page links each v1 schema beside its artifact and the reference/how-to docs name the same schema URLs, every link resolving to a committed file | ✓ VERIFIED | `data_page.py` rows render `[v1 schema](schemas/v1/<name>.v1.schema.json ':ignore')`; `tests/test_render_issue.py -k data_page` 2 passed (link text + target `is_file()`); `docs/reference/outputs.md` has the `v1 schema` column with `../schemas/v1/...` links; `docs/how-to/consume-published-json.md:21-23,89` names the three absolute URLs; `test_relative_doc_links_resolve` passed |
| 12 | Phase freeze gate: full offline suite, `ruff check`, `ruff format --check .` pass; `--write` leaves the tree clean; `pyproject.toml`/`uv.lock` unchanged; no JSON-Schema library imported | ✓ VERIFIED | `uv run pytest -q` → 567 passed, 18 skipped; `ruff check` → All checks passed; `ruff format --check .` → 90 files already formatted; `git status --porcelain -- docs/schemas/v1 pyproject.toml uv.lock` → empty; grep for `jsonschema` over `src scripts tests pyproject.toml uv.lock` → no matches |

**Score:** 12/12 truths verified

### Deferred Items

None. This is the last phase of the milestone, so no gap is addressed by a later phase.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `scripts/published_schemas.py` | schema-only models + `--write`/`--check`/`--validate-dir` CLI | ✓ VERIFIED | 344 lines; `SCHEMA_DIR`, `SCHEMA_URL_BASE`, `ARTIFACTS`, `build_schemas`, `write_schemas`, `check_schemas`, `validate_dir`, `main` all present; wired into the workflow and both test modules |
| `docs/schemas/v1/select.v1.schema.json` | select.json v1 contract | ✓ VERIFIED | 21.7 KB; 8 `$defs`; wired via `ARTIFACTS`, data page, docs, and the byte lock |
| `docs/schemas/v1/models.v1.schema.json` | models.json v1 contract | ✓ VERIFIED | Bare array root; ModelsRow required = 13 keys; Health required = 7 keys |
| `docs/schemas/v1/free-matrix.v1.schema.json` | free-matrix.json v1 contract | ✓ VERIFIED | Bare array root; FreeMatrixRow required = 7 keys |
| `tests/test_published_schemas.py` | drift, identity/open-root, real-payload, workflow, broken-payload, pre-v0.2 tests | ✓ VERIFIED | 576 lines, 22 tests passing; includes the review-fix byte lock (`SCHEMA_SHA256`) |
| `tests/live/test_published_schemas.py` | transient-neutral live validation | ✓ VERIFIED | 143 lines; live tests carry `@pytest.mark.live`; 4 offline regression tests; post-deploy live run 4 passed, 4 deselected |
| `tests/live/__init__.py` | package boundary for the duplicate basename | ✓ VERIFIED | Empty package marker; full suite collects without an import mismatch |
| `.github/workflows/run-optimizer.yml` schema gate | validation step + upload gate | ✓ VERIFIED | Step at 411-418, upload `if:` at 425 |
| `scripts/optimizer_issue/data_page.py` links | v1 schema beside each artifact | ✓ VERIFIED | Three rows updated; rendered and asserted |
| `docs/reference/outputs.md`, `docs/how-to/consume-published-json.md` | discoverability + immutability text | ✓ VERIFIED | `v1 schema` column; `never an in-place edit of v1` at line 382; three absolute URLs |
| `tests/test_render_issue.py` | data-page schema link assertions | ✓ VERIFIED | Asserts link text in `data.md` and target `is_file()` |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `scripts/published_schemas.py` | `docs/schemas/v1/select.v1.schema.json` | `write_schemas()` → `SelectPayload.model_json_schema(mode="serialization")` | ✓ WIRED | `--check` exit 0 and `--write` idempotent prove the committed files are exactly the generated text |
| `.github/workflows/run-optimizer.yml` | `scripts/published_schemas.py` | optimize step runs `--check` + `--validate-dir out/site` | ✓ WIRED | Lines 411-418; `test_workflow_gates_upload_on_schema_validation` passes |
| `tests/test_published_schemas.py` | `.github/workflows/run-optimizer.yml` | workflow text slices assert ordering, outcome clause, UV_NO_SYNC, no failure tolerance | ✓ WIRED | Passing test |
| `scripts/build_free_matrix.py` | `docs/schemas/v1/free-matrix.v1.schema.json` | `build_rows()` rows validate against `FreeMatrixPayload` | ✓ WIRED | `test_free_matrix_payload_validates` + rich/empty matrix |
| `scripts/optimizer_issue/common.py` | `docs/schemas/v1/models.v1.schema.json` | `build_models_rows()` rows validate against `ModelsPayload` | ✓ WIRED | `test_models_rows_validate` + rich matrix |
| `scripts/optimizer_issue/data_page.py` | `docs/schemas/v1/select.v1.schema.json` | `artifact_rows` link rendered into data.md | ✓ WIRED | `tests/test_render_issue.py -k data_page` 2 passed |
| `docs/reference/outputs.md` | `docs/schemas/v1/models.v1.schema.json` | relative link `../schemas/v1/models.v1.schema.json` | ✓ WIRED | `test_relative_doc_links_resolve` passed |
| `tests/live/test_published_schemas.py` | `scripts/published_schemas.py` | `load_script` imports `ARTIFACTS` models to validate fetched payloads | ✓ WIRED | Live run loads and validates; post-deploy live run 4 passed |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `select.v1.schema.json` ← `SelectPayload` | published select payload | real `select --all-profiles --format json --explain --top-n 3` CLI on the frozen fixture and on the mutated rich snapshot | Yes | ✓ FLOWING |
| `models.v1.schema.json` ← `ModelsPayload` | `models.json` rows | real `build_models_rows` (the same function `render_optimizer_issue.py` writes to `out/models.json`) | Yes | ✓ FLOWING |
| `free-matrix.v1.schema.json` ← `FreeMatrixPayload` | `free-matrix.json` rows | real `build_rows` on the fixture, on a zero-model snapshot, and on the live snapshot | Yes | ✓ FLOWING |
| Schema links in `data.md` / docs | link targets | committed files under `docs/schemas/v1/` (the tree `cp -a docs/. out/site/` publishes) | Yes | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Committed schemas match generated | `uv run python scripts/published_schemas.py --check` | exit 0 | ✓ PASS |
| Contract tests | `uv run pytest tests/test_published_schemas.py -x -q` | 22 passed | ✓ PASS |
| Broken payload exits 1, never 4 | `uv run pytest tests/test_published_schemas.py -x -q -k broken` (within the 22) | 3 passed | ✓ PASS |
| Docs relative schema links resolve | `uv run pytest tests/test_docsify_pages.py -x -q -k relative_doc_links` | 1 passed | ✓ PASS |
| Data page renders schema links | `uv run pytest tests/test_render_issue.py -x -q -k data_page` | 2 passed | ✓ PASS |
| Live module without opt-in | `uv run pytest tests/live/test_published_schemas.py -m live -q` | 4 skipped, exit 0 | ✓ PASS |
| Live module against the real site | `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live -q` | 4 passed, 4 deselected (1.23s) post-deploy | ✓ PASS |
| Full offline suite | `uv run pytest -q` | 567 passed, 18 skipped | ✓ PASS |
| Lint / format | `uv run ruff check` / `uv run ruff format --check .` | All checks passed / 90 files already formatted | ✓ PASS |
| No JSON-Schema library | `grep -r jsonschema src scripts tests pyproject.toml uv.lock` | no matches | ✓ PASS |

### Probe Execution

None: the phase declares no probes (`scripts/*/tests/probe-*.sh` conventions do not apply to this Python project, and no probe is named in any PLAN/SUMMARY).

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| REQ-007 | 06-01, 06-02, 06-03 | Published v1 JSON Schemas for select/models/free-matrix, Pydantic serialization mode with Draft 2020-12 `$schema`/versioned `$id`, published to Pages, validated in CI against fixture/live outputs (drift + payload validation, dev/CI-only validator), frozen last, zero breaking key removals, open roots with `required[]` teeth | ✓ SATISFIED | Schemas committed and drift-locked; real payloads validate; CI gate wired; pre-v0.2 superset lock; no new dependency. Deployed-site HTTP validation passed post-deploy (`4 passed, 4 deselected`). |

No orphaned requirements: REQUIREMENTS.md maps only REQ-007 to this phase and all three plans declare `requirements: [REQ-007]`.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| — | — | No debt markers (`TBD`/`FIXME`/`XXX`/`TODO`/`HACK`), empty implementations or hardcoded-empty props in any phase-modified file | ℹ️ Info | The only `placeholder` grep hit is the pre-existing unrelated test name `test_render_analysis_placeholders_a_null_free_pick` |

Additional info notes (planning bookkeeping, not code):
- `deferred-items.md` records one open state-tooling issue: `state.update-progress` declines because STATE.md names milestone `v0.2` while ROADMAP.md has no milestone headings. Out of scope for the phase goal.
- `ROADMAP.md` still shows Phase 6 as "In Progress" and `06-VALIDATION.md` is still `status: draft`; both are planning-state updates for the orchestrator, not code gaps.

### Post-Deploy Verification Completed

#### 1. Live deployed artifact validation

**Test:** After merge and a published run, `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live -q`.
**Result:** `4 passed, 4 deselected in 1.23s` against deployed `ogmo.dev` after PR #114 merged as `e78fa78` and the docs-site deployment succeeded.
**Verified:** `select.json`, `models.json` and `free-matrix.json` each validated against the v1 schema deployed beside them, and the in-process free-matrix payload validated.

#### 2. Docsify rendering of the schema links

**Test:** Open the deployed data page and check each "v1 schema" link beside `select.json`, `models.json` and `free-matrix.json`.
**Result:** `https://ogmo.dev/ogmo/#/data` renders all three "v1 schema" links with hrefs `schemas/v1/{select,models,free-matrix}.v1.schema.json` (resolved under `https://ogmo.dev/ogmo/schemas/v1/`, target `_blank`); all three URLs return HTTP 200 `application/json` with parseable JSON, so Docsify opens the raw schema rather than rendering a page (`:ignore` works).
**Recorded:** `06-UAT.md` tests 1 and 2 passed (16/16 total).

### Gaps Summary

No gaps. All 12 truths are now verified post-deploy. The Phase 6 acknowledged checks (live deployed artifact validation and Docsify schema-link rendering) were exercised against the deployed site and recorded in `06-UAT.md`. All three artifacts, all key links and REQ-007 are accounted for; the full offline suite, lint and format gates are green and the dependency surface is unchanged.

---

## Post-Deploy Closure

Accepted on 2026-12-22 to proceed with the standing-watch items below; verified and closed on 2026-12-23 after PR #114 merged (`e78fa78`) and the docs site deployed green:

1. **Live deployed artifact validation** — `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live -q` → `4 passed, 4 deselected`.
2. **Docsify rendering of schema links** — all three deployed "v1 schema" links resolve to HTTP 200 JSON schemas and open raw JSON instead of a rendered page.

Recorded in `06-UAT.md` (16/16 passed, status complete).

---

_Verified: 2026-12-22T15:17:50Z_
_Verifier: the agent (gsd-verifier)_
_Status passed acknowledged by user delegation: 2026-12-22_
_Post-deploy verification closed: 2026-12-23T00:58:49Z_
