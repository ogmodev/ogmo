---
phase: 02-capabilities-end-to-end
fixed_at: 2026-12-19T00:11:06Z
review_path: .planning/phases/02-capabilities-end-to-end/02-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 5
skipped: 1
status: partial
---

# Phase 2: Code Review Fix Report

**Source review:** `.planning/phases/02-capabilities-end-to-end/02-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 6
- Fixed: 5
- Left: 1 (IN-02, out of scope by the task's own consolidation rule)

## Fixed Issues

### WR-01: Capability gates omitted from the rendered Run Settings block

**Files modified:** `src/opencode_go_model_optimizer/formatters/markdown.py`, `tests/test_formatters.py`
**Commit:** `be3187d`
**Applied fix:** The Filters line now renders `vision required`, `tools required` and
`reasoning required` alongside ZDR, using `.get(..., False)` so older `select.json`
payloads without the keys keep rendering. A formatter test covers both the new keys and
the legacy-payload default.

### WR-02: A capability gate that empties the pool blamed Artificial Analysis

**Files modified:** `src/opencode_go_model_optimizer/engine/criteria.py`,
`src/opencode_go_model_optimizer/engine/tiers.py`,
`src/opencode_go_model_optimizer/engine/__init__.py`, `tests/test_engine.py`, `tests/test_cli.py`
**Commit:** `597ac20`
**Applied fix:** `criteria.active_capability_gates` names the active `--require-*` options.
When the filtered pool is empty and a capability gate is active, `_rank_paid_tiers` now
raises a distinct `CapabilityGateError` (a `ValueError`, not a
`BenchmarksUnavailableError`), so the CLI reports the named gates and exits 1 instead of
inheriting the snapshot's AA error detail and the transient exit 4. The genuine
AA-missing path is unchanged when models remain in the pool without benchmark data.
**Note:** behavior change; covered by engine and CLI tests, worth a human glance.

### IN-01: Snapshot loading lax-coerced non-bool capability values

**Files modified:** `src/opencode_go_model_optimizer/ingest/models.py`, `tests/test_ingest.py`
**Commit:** `db7ca88`
**Applied fix:** The four capability fields are now `StrictBool | None`, matching the
strict ingest seams. A snapshot test proves `"yes"`, `1`, `"on"`, `"no"` and `0` are
rejected while `true`/`false`/`null` still load.

### IN-03: Stale comment above the snapshot validator's optional set

**Files modified:** `src/opencode_go_model_optimizer/ingest/snapshot.py`
**Commit:** `c1cce11`
**Applied fix:** The comment now names privacy, multipliers and the additive tri-state
capability fields as the optional keys of older v4 payloads.

### IN-04: A malformed modality list became a published `false`

**Files modified:** `src/opencode_go_model_optimizer/ingest/catalogue.py`,
`src/opencode_go_model_optimizer/ingest/models_dev.py`, `tests/test_ingest.py`
**Commit:** `a7569e7`
**Applied fix:** Both vision predicates now keep only string tokens; an input list with
no string token reads as unknown (`None`) instead of `vision=False`. Mixed lists still
return `True` when an `image*` token is present and `False` when valid non-image tokens
are present. Boundary tests cover the all-junk list in both seams.

## Left With Reason

### IN-02: Capability name lists and bool readers duplicated across four modules

**Reason:** left as-is. Consolidating would touch four modules plus a standalone issue
script and rename a public-ish tuple; that is a multi-module refactor with drift risk, not
the small behavior-preserving change the task scopes IN-02 to. No behavior is currently
wrong.

---

_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
