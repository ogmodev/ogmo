---
phase: 03-status-health-end-to-end
fixed_at: 2026-12-21T02:09:31Z
review_path: .planning/phases/03-status-health-end-to-end/03-REVIEW.md
iteration: 1
findings_in_scope: 7
fixed: 7
skipped: 0
status: all_fixed
---

# Phase 3: Code Review Fix Report

**Fixed at:** 2026-12-21T02:09:31Z
**Source review:** .planning/phases/03-status-health-end-to-end/03-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 7
- Fixed: 7
- Skipped: 0

## Fixed Issues

### CR-01: Unhandled parser exceptions crash the snapshot fetch instead of degrading

**Files modified:** `src/opencode_go_model_optimizer/ingest/status.py`, `src/opencode_go_model_optimizer/ingest/snapshot.py`, `tests/test_ingest.py`
**Commit:** 561b3e0
**Applied fix:** `_go_breakdown` and `window_counts` now require list-shaped `components`/`history` and return unknown instead of raising `TypeError`; `_positive` catches `OverflowError` from an oversized JSON integer. The best-effort boundary is now unconditional: `fetch_status` and the `fut_status.result()` wrapper in `_fetch_and_build` catch `Exception`, so any residual parse failure records its type name and degrades to `status_source: "unavailable"`. Regression tests cover wrong-shaped containers, an overflowing speed, a residual parse exception at `fetch_status`, and an unexpected exception at the snapshot boundary.

### WR-01: Non-finite observed speeds serialize as `Infinity` into published select JSON

**Files modified:** `src/opencode_go_model_optimizer/ingest/status.py`, `tests/test_ingest.py`
**Commit:** b01cd8e
**Applied fix:** `_positive` now returns `None` for non-finite floats (`math.isfinite`), so an upstream `1e400`, `inf` or `NaN` speed becomes unknown before it can reach `ModelHealth` and `select --explain` JSON. Regression test asserts `inf`, `-inf`, `nan` and `1e400` are all rejected for both `ttft` and `tps`.

### IN-01: `_HEALTH_GATES` carries a third element that nothing reads

**Files modified:** `src/opencode_go_model_optimizer/engine/criteria.py`
**Commit:** 1639dd3
**Applied fix:** Dropped the dead label column; the tuple is now `(flag, states)` and both consumers unpack two elements.

### IN-02: `StatusSnapshot.updated_at` is parsed and tested but never consumed

**Files modified:** `src/opencode_go_model_optimizer/ingest/status.py`, `tests/test_ingest.py`
**Commit:** 8746ecb
**Applied fix:** Removed `updated_at`, `_epoch_ms_iso`, and the now-unused `datetime`/`format_timestamp` imports, plus the tests that only exercised them. Persisting it instead would have changed the snapshot metadata JSON contract, which the run explicitly forbids. **Status: fixed: requires human verification** (necessity finding; code was removed).

### IN-03: `_health_row` assumes stored health entries are dicts and crashes on malformed metadata

**Files modified:** `scripts/optimizer_issue/common.py`, `tests/test_render_issue.py`
**Commit:** 6cf7015
**Applied fix:** The health map and each stored entry are `isinstance`-checked before use; non-dict metadata projects as the explicit seven-key unknown row. Regression test covers a list health map and a scalar entry.

### IN-04: Bare-id normalization differs between the two health projections

**Files modified:** `src/opencode_go_model_optimizer/constants.py`, `src/opencode_go_model_optimizer/ingest/snapshot.py`, `scripts/optimizer_issue/common.py`, `tests/test_engine.py`, `tests/test_render_issue.py`
**Commit:** 45e323e
**Applied fix:** Added one shared `bare_model_id` helper that strips only the known `PROVIDER_ID` prefix. `attach_health` and the issue projection both use it (the old first-segment `_bare_id` partition was deleted), so a nested id keeps its path and both surfaces agree. Regression tests cover `opencode-go/nested/model` on both sides.

### IN-05: `format_health` renders an empty-string state as a blank cell

**Files modified:** `src/opencode_go_model_optimizer/formatters/table.py`, `tests/test_formatters.py`
**Commit:** aad9736
**Applied fix:** An empty state now renders as `?` alongside `None` and `"unknown"`; the health table test includes an empty-state model and asserts the cell is never blank.

## Skipped Issues

None.

## Verification

- Worktrees are disabled for this project (`workflow.use_worktrees: false`), so all fixes and gates ran in the main checkout.
- Per-fix: re-read the changed section, plus targeted `pytest` and `ruff check` / `ruff format --check` on every touched file.
- Final gate (all in the main checkout): `uv run pytest -q` -> 513 passed, 14 skipped; `uv run ruff check` -> clean; `uv run ruff format --check .` -> 83 files already formatted.

---

_Fixed: 2026-12-21T02:09:31Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
