---
phase: 05-free-matrix-zdr-fields-consumer-recipes
plan: 02
subsystem: scripts
tags: [python, jq, ci-workflow, free-matrix, zdr, contract-gate, mermaid]

# Dependency graph
requires:
  - phase: 05-01
    provides: "scripts/build_free_matrix.py typed seven-key row builder"
provides:
  - "scripts/free_matrix_contract.jq: shape/type gate for free-matrix.json, executed by CI and pytest"
  - "run-optimizer.yml: one builder invocation replaces the sentinel jq loop; artifact gated before render/publish"
  - "scripts/optimizer_issue/analysis.py: null free pick renders as '-' in table and Mermaid graph"
affects: [05-03]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
# Same estimateTokens scale (chars/4 over the realized diff), never a harness token count.
actuals:
  tokens: 2439
  tasks: 2
  commits: 2
  plan_head_before: efd47b349c5cc74d35c2f9618e835de330b4b781
  plan_head_after: c052e620e579236b9d100fd1ca3cc12ae2eda537

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Checked-in jq contract file: CI and pytest execute identical bytes instead of an inline YAML expression"
    - "Workflow-text test forbids the deleted sentinel loop from returning"
    - "Display id derived once per row, shared by table cell and Mermaid node label"

key-files:
  created:
    - scripts/free_matrix_contract.jq
  modified:
    - .github/workflows/run-optimizer.yml
    - scripts/optimizer_issue/analysis.py
    - tests/test_build_free_matrix.py
    - tests/test_render_issue.py

key-decisions:
  - "The gate lives in scripts/free_matrix_contract.jq so pytest and CI run the same bytes; an inline YAML expression could only be tested through the workflow text"
  - "The gate checks key presence and types (model_id string|null, ZDR booleans|null, retention number|null) plus exactly four rows; a sentinel string is a type violation, not data"
  - "The gate line runs before the render/publish branch, so under the workflow's bash -e a bad artifact fails the step instead of reaching the site"
  - "Downstream consumers (--free-matrix-json and the site copy) are untouched; the test asserts they remain"
  - "The renderer derives model_ids once (model_id or '-') and feeds both the table and the Mermaid label, so the two surfaces cannot disagree"
  - "The placeholder is '-' rather than a word: a null pick must not read like a model id, and the test asserts [\"-\"] in the graph, not only the table cell"

patterns-established:
  - "Published-artifact gates are checked-in jq programs exercised verbatim by pytest"

requirements-completed: [REQ-008]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "CI invokes the typed builder once and gates its artifact before rendering or publishing, with the old sentinel loop gone"
    requirement: REQ-008
    verification:
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_workflow_uses_builder"
        status: pass
      - kind: integration
        ref: "tests/test_docsify_pages.py::test_workflow_has_pages_and_pr_comment"
        status: pass
    human_judgment: false
  - id: D2
    description: "The checked-in jq gate accepts valid rows (including zdr_eligible false) and rejects string ZDR, string retention, a dropped key and a wrong row count"
    requirement: REQ-008
    verification:
      - kind: unit
        ref: "tests/test_build_free_matrix.py::test_contract_gate_accepts_and_rejects"
        status: pass
    human_judgment: false
  - id: D3
    description: "A null free pick renders as `-` in the table and `[\"-\"]` in the Mermaid graph, never None"
    requirement: REQ-008
    verification:
      - kind: unit
        ref: "tests/test_render_issue.py::test_render_analysis_placeholders_a_null_free_pick"
        status: pass
    human_judgment: false

# Metrics
duration: 3min
completed: 2026-12-21
status: complete
---

# Phase 5 Plan 2: Workflow Integration & Contract Gate Summary

**CI now builds `free-matrix.json` with the typed builder and refuses to publish it unless a checked-in `jq` gate proves four seven-key rows with honest types; a null free pick renders as `-` in both the analysis table and the Mermaid graph instead of `None`.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-22T00:01:28Z
- **Completed:** 2026-12-22T00:04:00Z
- **Tasks:** 2
- **Files modified:** 4 modified, 1 created

## Accomplishments

- Deleted the sentinel-producing shell loop from `run-optimizer.yml` and replaced it with one `uv run python scripts/build_free_matrix.py --snapshot out/snapshot.json --plan "$OPTIMIZER_PLAN" --output out/free-matrix.json`, followed by `jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null` before any render or site copy.
- Added `scripts/free_matrix_contract.jq`: a bare-array-of-four check requiring all seven keys per row and `model_id` string|null, ZDR flags boolean|null, retention number|null. A sentinel string, a dropped key or a three-row array fails the gate.
- Extended `tests/test_build_free_matrix.py` with `test_workflow_uses_builder` (builder invocation, gate, downstream consumers, and absence of `free_matrix='[]'`, the heredoc combo line and `model_id="Error"`) and `test_contract_gate_accepts_and_rejects` (executes the gate with jq against the live fixture's own rows plus four mutations).
- Made `_render_free_matrix_section` derive each row's display id once (`model_id or "-"`) and use it for both the table cell and the Mermaid node label, so a null pick can never print as a model-looking word.
- Added `test_render_analysis_placeholders_a_null_free_pick`, which runs the renderer CLI and asserts the real id, `flowchart LR`, the table placeholder `` `-` ``, the graph label `["-"]`, and the absence of `["None"]` and backticked `` `None` `` anywhere in the analysis output.

## Task Commits

Each task was committed atomically:

1. **Task 1: Workflow builder swap plus shared jq contract gate** - `29f2abf` (feat)
2. **Task 2: Renderer placeholder for a null model_id in table and graph** - `c052e62` (fix)

**Plan metadata:** committed separately as the summary commit (docs: complete plan)

## Files Created/Modified

- `scripts/free_matrix_contract.jq` (new) - shape/type gate shared by CI and pytest
- `.github/workflows/run-optimizer.yml` - builder invocation replaces the jq loop; gate line added
- `scripts/optimizer_issue/analysis.py` - null-safe `_render_free_matrix_section`
- `tests/test_build_free_matrix.py` - workflow-text contract and executable gate tests
- `tests/test_render_issue.py` - null-model-id placeholder rendering test

## Decisions Made

- A checked-in `.jq` file beats an inline YAML expression: only the file lets pytest and CI execute identical bytes.
- The gate enforces types, not just keys: `zdr_eligible: "Error"` and `retention_days: "None"` are rejected while a legitimate `zdr_eligible: false` passes.
- The workflow-text test pins the exact old literals (`free_matrix='[]'`, the heredoc combo line, `model_id="Error"`) so the sentinel loop cannot silently return.
- The placeholder is `-`, and the graph label is asserted directly: a table-only assertion would let `["None"]` survive in Mermaid.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- `gsd_run state update-progress` declined to recalculate the progress bar: STATE.md names milestone `v0.2` while ROADMAP.md has no milestone headings (a pre-existing scoping mismatch, not caused by this plan). The plan counter and `state_head` advanced correctly (Plan 3 of 3, 13/14 plans); the bar keeps its previous value.
- `mise` prints an untrusted-project warning on every `uv` call; it does not affect test or lint results.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `free-matrix.json` now has a published contract (seven keys, typed values, four rows) that plan 05-03's consumer recipes and docs can rely on.
- The gate file is the single source of truth for the artifact shape; future row changes must update it and the builder together.

## Self-Check: PASSED

- `scripts/free_matrix_contract.jq`, `run-optimizer.yml`, `analysis.py`, `test_build_free_matrix.py`, `test_render_issue.py` all exist
- commits `29f2abf` and `c052e62` are ancestors of HEAD
- `uv run pytest tests/test_build_free_matrix.py tests/test_docsify_pages.py tests/test_render_issue.py -x -q` → 45 passed
- `uv run pytest -q` → 527 passed, 14 skipped
- `uv run ruff check` / `uv run ruff format --check .` → clean

---
*Phase: 05-free-matrix-zdr-fields-consumer-recipes*
*Completed: 2026-12-21*
