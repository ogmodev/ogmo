---
phase: 02-capabilities-end-to-end
reviewed: 2026-12-19T00:02:03Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - src/opencode_go_model_optimizer/ingest/models.py
  - src/opencode_go_model_optimizer/ingest/catalogue.py
  - src/opencode_go_model_optimizer/ingest/models_dev.py
  - src/opencode_go_model_optimizer/ingest/snapshot.py
  - src/opencode_go_model_optimizer/engine/criteria.py
  - src/opencode_go_model_optimizer/engine/tiers.py
  - src/opencode_go_model_optimizer/cli_parser.py
  - src/opencode_go_model_optimizer/cli.py
  - src/opencode_go_model_optimizer/formatters/select.py
  - src/opencode_go_model_optimizer/formatters/table.py
  - src/opencode_go_model_optimizer/engine/diff.py
  - scripts/optimizer_issue/common.py
findings:
  critical: 0
  warning: 2
  info: 4
  total: 6
  necessity: 0
status: findings_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-12-19T00:02:03Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** findings_found

## Summary

Reviewed the twelve source files touched by Phase 2 (capabilities end-to-end) at
standard depth, tracing each changed hunk into its callers and consumers
(`_rank_paid_tiers`, `_allocate_tiers`, `render_run_settings_lines`, the issue-data
projection and the diff renderer). The core contract holds: capability fields are
`bool | None` with `None` as the only absence value; both ingest seams use strict
`type(value) is bool`; the per-field merge fills only `None` so a catalogue `False`
survives a models.dev `True`; vision is derived only from an `image*` token in input
modalities (never `attachment`); `max_output` is an alias of `limit.output` with no
stored twin; and the `--require-*` gates run in `_apply_filters` before
`--prefer` seeding and before the free pool, so neither can bypass them. `diff`
loads pre-capability v4 snapshots additively.

The full offline suite passes (447 passed, 13 skipped) and `ruff check` is clean;
`ruff format --check` fails only on the two pre-existing planning Markdown files
already recorded in `deferred-items.md`. The test suite does not cover the two
warnings below, both of which are integration gaps at the edges of the changed code.

Necessity was assessed per the standard-depth rubric: every new guard handles
external, unversioned upstream data or a reachable tri-state value, so no finding is
provable as guarding an impossible state (`necessity: 0`).

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Capability gates are silently omitted from the rendered Run Settings block

**File:** `src/opencode_go_model_optimizer/formatters/markdown.py:253-286` (settings produced by `src/opencode_go_model_optimizer/formatters/select.py:133-135`)
**Issue:** `settings_payload` now publishes `require_vision`, `require_tools` and
`require_reasoning`, but `render_run_settings_lines` still renders only
`require_zdr` on its Filters line. Every other effective filter is echoed there, so
the "Run Settings" section of the published issue and analysis pages omits three
active filters entirely. Reproduced by rendering a settings dict with all three
flags true: the output shows `ZDR required True` and no mention of vision, tools or
reasoning. A reader triaging why models disappeared from the tiers has no signal
that a capability gate was active.
**Fix:** extend the Filters line with `.get` defaults so older `select.json`
payloads that predate the keys keep rendering:
```python
f"- **Filters**: max retention `{settings['max_retention_days'] or 'none'}` "
f"| ZDR required `{settings['require_zdr']}` "
f"| vision required `{settings.get('require_vision', False)}` "
f"| tools required `{settings.get('require_tools', False)}` "
f"| reasoning required `{settings.get('require_reasoning', False)}` "
f"| min context `{settings['min_context']}` "
```

### WR-02: A capability gate that empties the pool is reported as an Artificial Analysis failure

**File:** `src/opencode_go_model_optimizer/engine/tiers.py:182-186` (reached through `_apply_filters` at `engine/tiers.py:67`)
**Issue:** `_rank_paid_tiers` raises `BenchmarksUnavailableError("Pareto ranking
requires Artificial Analysis benchmarks, ... AA data is missing or failed")` whenever
the post-filter pool has no benchmarked model, regardless of why it is empty. The new
gates make this trivially reachable with a perfectly healthy AA dataset: on the
pre-capability v4 fixture (whose compatibility this phase explicitly promises),
`select --snapshot tests/fixtures/live_snapshot.json --require-vision` exits 1 with
that AA message, and `--require-tools` / `--require-reasoning` do the same on a
snapshot that does contain AA scores for the gated models. When AA also had a
transient failure the same path reports exit 4 ("Pareto unavailable because of a
transient AA failure"), attributing the outcome to AA even when the gate is the
cause. The gate is correctly fail-closed; only the diagnosis is wrong.
**Fix:** name the active causes in the message (and consider a distinct error for a
capability-emptied pool so `--strict`-style empty handling can apply instead of a
runtime failure):
```python
if not benchmarked:
    active = [
        flag
        for flag in ("require_vision", "require_tools", "require_reasoning")
        if getattr(c, flag)
    ]
    hint = f" (active capability gates: {', '.join(active)})" if active else ""
    raise BenchmarksUnavailableError(
        "Pareto ranking requires Artificial Analysis benchmarks, but no eligible "
        f"models have benchmark data{hint}; AA data is missing or failed"
    )
```

## Info

### IN-01: Snapshot loading lax-coerces non-bool capability values into True/False

**File:** `src/opencode_go_model_optimizer/ingest/models.py:106-109` (validated at `ingest/snapshot.py:350`)
**Issue:** The ingest seams enforce `type(value) is bool`, but `NormalizedModel`
declares the capability fields as plain `bool | None`, so
`Snapshot.model_validate` accepts pydantic's lax coercions. Verified:
`{"vision": "yes"}`, `{"vision": 1}` and `{"vision": "on"}` all load as
`vision=True`, and `"no"`/`0` load as `False`. A hand-edited or corrupted snapshot
can therefore "prove" a capability that upstream never published, and
`--require-vision` trusts it.
**Fix:** declare the fields strict so a malformed snapshot fails validation instead
of inventing a value:
```python
from pydantic import StrictBool
...
vision: StrictBool | None = None
tool_calling: StrictBool | None = None
reasoning: StrictBool | None = None
structured_output: StrictBool | None = None
```

### IN-02: Capability name lists and bool readers are duplicated across four modules

**File:** `src/opencode_go_model_optimizer/ingest/snapshot.py:99`, `src/opencode_go_model_optimizer/engine/diff.py:28-38`, `scripts/optimizer_issue/common.py:517`
**Issue:** The same four capability names exist as four independent tuples
(`NormalizedModel` fields, `snapshot.CAPABILITY_FIELDS`, the superset
`diff.CAPABILITY_FIELDS`, and `common._CAPABILITY_KEYS`), and
`catalogue._supported` (`ingest/catalogue.py:114-118`) is byte-for-byte the same
logic as `models_dev._tri_state_bool` (`ingest/models_dev.py:16-20`). Adding a fifth
capability requires synchronized edits in four places; missing one silently drops
the value from a published surface (e.g. models.json or diff) while all tests that
use the old capability still pass.
**Fix:** import `CAPABILITY_FIELDS` from `ingest.snapshot` in
`scripts/optimizer_issue/common.py` (the script already imports the optimizer
package), and move the shared bool reader into one module (`ingest/models.py` or a
small `ingest/_values.py`) imported by both catalogue and models_dev. Consider
renaming `engine/diff.py`'s tuple (e.g. `DIFFED_MODEL_FIELDS`) so the two meanings
of `CAPABILITY_FIELDS` cannot be confused.

### IN-03: Stale comment above the snapshot validator's optional set

**File:** `src/opencode_go_model_optimizer/ingest/snapshot.py:336-338`
**Issue:** The comment says "Privacy and multipliers can be absent from live data;
every other model field is part of the current schema and must be present", but
`optional` now also contains the four capability fields. The comment now
contradicts the code and the phase's own compatibility rationale.
**Fix:** update it to name all optional fields, e.g. "Privacy, multipliers and the
additive tri-state capability fields can be absent from older v4 payloads; every
other model field must be present."

### IN-04: A malformed modality list becomes a published `false` instead of unknown

**File:** `src/opencode_go_model_optimizer/ingest/catalogue.py:121-128` (same predicate in `ingest/models_dev.py:42-47`)
**Issue:** Both vision predicates treat any `modalities.input` list as a published
statement. A list containing only non-string junk (`[1, None]`) yields
`vision=False`, i.e. "proven no image input", even though nothing valid was
published. This is the one path where a malformed upstream payload produces a
definite value rather than `None`; the existing test covers only a mixed list that
happens to contain `image/png` (which short-circuits to `True`).
**Fix:** decide the malformed-list contract explicitly and test it. If only valid
tokens constitute a statement:
```python
tokens = [t for t in inputs if isinstance(t, str)]
if not tokens:
    return None
return any(t.strip().lower().startswith("image") for t in tokens)
```
apply the same rule to the models.dev predicate, and add an all-junk-list case to
`test_catalogue_capabilities_malformed_values_ignored`.

---

_Reviewed: 2026-12-19T00:02:03Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
