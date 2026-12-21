---
phase: 03-status-health-end-to-end
reviewed: 2026-12-21T02:02:06Z
depth: deep
files_reviewed: 12
files_reviewed_list:
  - src/opencode_go_model_optimizer/ingest/status.py
  - src/opencode_go_model_optimizer/ingest/models.py
  - src/opencode_go_model_optimizer/ingest/snapshot.py
  - src/opencode_go_model_optimizer/engine/criteria.py
  - src/opencode_go_model_optimizer/engine/tiers.py
  - src/opencode_go_model_optimizer/cli_parser.py
  - src/opencode_go_model_optimizer/cli.py
  - src/opencode_go_model_optimizer/formatters/select.py
  - src/opencode_go_model_optimizer/formatters/table.py
  - src/opencode_go_model_optimizer/formatters/markdown.py
  - scripts/optimizer_issue/common.py
  - tests/live/test_contract.py
findings:
  critical: 1
  warning: 1
  info: 5
  total: 7
  necessity: 1
status: findings_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-12-21T02:02:06Z
**Depth:** deep
**Files Reviewed:** 12
**Status:** findings_found

## Summary

Reviewed the Phase 3 status/health slice across ingest (`status.py`, `models.py`, `snapshot.py`), engine (`criteria.py`, `tiers.py`), CLI (`cli_parser.py`, `cli.py`), formatters (`select.py`, `table.py`, `markdown.py`), the issue script (`scripts/optimizer_issue/common.py`) and the live contract test. The offline suite is green (506 passed, 14 skipped) and `ruff check` / `ruff format --check .` are clean.

The core contracts hold: the status GET is unauthenticated and targets only `STATUS_URL`; resolution is exact-id over the `go` breakdown only (no `base`, near-match or other-service fallback); any *documented* failure mode (404/HTML, 5xx, wrong content type, invalid JSON, timeout) degrades to `status_source: "unavailable"` with a warning and unchanged exit codes; health gates are fail-open and shared by both filter paths; health never reaches `speed_tps`, BPE or `diff`; and pre-health v4 snapshots still load. The defects below are at the edges of the untrusted boundary and the published projection, not in the ranking logic.

## Narrative Findings (AI reviewer)

No structural pre-pass was provided; every finding below is from direct code review.

## Critical Issues

### CR-01: Unhandled parser exceptions crash the snapshot fetch instead of degrading

**File:** `src/opencode_go_model_optimizer/ingest/status.py:45-46,78,61` (consumed at `src/opencode_go_model_optimizer/ingest/snapshot.py:530-534`)

**Issue:** The "never block a snapshot" contract only holds for the exception types the parser happens to raise today. Three valid-JSON upstream shapes escape it:

- `_go_breakdown` iterates `payload.get("components") or []`, and `window_counts` iterates `payload.get("history") or []`, without checking the container is a list. `{"components": 5}` or `{"history": 5}` raises `TypeError: 'int' object is not iterable`.
- `_positive` calls `float(value)` on any numeric value. A JSON integer too large for a float (e.g. a 400-digit `ttft`) raises `OverflowError: int too large to convert to float`.

`fetch_status` catches only `(httpx.HTTPError, ValueError)` (`status.py:133`), and the consuming wrapper repeats exactly the same pair (`snapshot.py:532`), so these exceptions propagate out of `fetch_and_build_snapshot`. Reproduced end-to-end with a mock client returning `{"components": 5}`: `fetch_and_build_snapshot(plan="go", client=...)` raises `TypeError` instead of returning a snapshot with `status_source: "unavailable"`. Through the CLI this is an uncaught traceback (exit 1), not the documented degradation, and it is exactly the untrusted-input case threat T-03-02 is meant to cover.

**Fix:**
```python
# ingest/status.py
def _positive(value: Any) -> float | None:
    if not is_number(value) or value <= 0:
        return None
    try:
        result = float(value)
    except (OverflowError, ValueError):
        return None
    return result if math.isfinite(result) else None

def _go_breakdown(payload: dict[str, Any]) -> list[dict[str, Any]]:
    components = payload.get("components")
    if not isinstance(components, list):
        return []
    ...

def window_counts(payload: dict[str, Any], model_id: str) -> dict[str, int | None]:
    history = payload.get("history")
    if not isinstance(history, list):
        return {"degraded_windows_7d": None, "outage_windows_7d": None}
    ...
```
In addition, make the best-effort boundary unconditional (defense in depth for the next parser change): either `except Exception` in `fetch_status` (returning `None`) or `except Exception` around `fut_status.result()` in `_fetch_and_build`, so no future shape can turn status weather into a failed fetch.

## Warnings

### WR-01: Non-finite observed speeds serialize as `Infinity` into published select JSON

**File:** `src/opencode_go_model_optimizer/ingest/status.py:59-61,106-107` (surfaced at `src/opencode_go_model_optimizer/formatters/select.py:169`)

**Issue:** `_positive` accepts `inf` (`is_number(inf)` is true and `inf > 0`), so `observed_tps`/`observed_ttft_s` can be infinity. `_health_object` returns `m.health.model_dump(mode="json")`, and in JSON mode pydantic keeps `inf` as a Python float (only `model_dump_json` applies the default null coercion). The payload is then written with plain `json.dumps`, whose `allow_nan` defaults to `True`, so `select --explain` emits `"observed_tps": Infinity` - not valid RFC 8259 JSON, the same compliance concern the project already handles explicitly for unlimited allowances via `serialize_inf_float`. Reproduced: `ModelHealth(observed_tps=float("inf")).model_dump(mode="json")` keeps `inf`, and `json.dumps` renders `Infinity`. Upstream needs only to send a valid JSON number like `1e400` (which parses to `inf`) in `speed.tps` or `speed.ttft`.

**Fix:** Reject non-finite values in `_positive` (see CR-01), so a non-finite observed speed becomes `None` before it reaches `ModelHealth`.

## Info

### IN-01: `_HEALTH_GATES` carries a third element that nothing reads

**File:** `src/opencode_go_model_optimizer/engine/criteria.py:108-111`

**Issue:** The tuple is declared as `(flag, states, label)` with labels `"outage"`/`"degraded"`, but both consumers unpack the third element as `_` (`criteria.py:122,129`); the reason text is built from the state and flag instead. The label column is dead data that invites drift between it and the frozenset it describes.

**Fix:** Drop the third element (`tuple[tuple[str, frozenset[str]], ...]`) or use it as the reason label.

### IN-02: `StatusSnapshot.updated_at` is parsed and tested but never consumed

**File:** `src/opencode_go_model_optimizer/ingest/status.py:29,117`

**Category:** necessity

**Issue:** Generality without instantiation: `updated_at` is set from the upstream `updatedAt` and asserted in `test_status_epoch_ms_guard`, but no code reads it. `create_snapshot` copies only `health`, `fetched_at` and `stale` into the snapshot metadata (`ingest/snapshot.py:319-322`), so the value is dropped before persistence and never reaches any formatter or script (grep confirms only the definition, the assignment and the test reference it).

**Fix:** Remove it, or persist it with the other status provenance so the parse has a consumer.

### IN-03: `_health_row` assumes stored health entries are dicts and crashes on malformed metadata

**File:** `scripts/optimizer_issue/common.py:541-542`

**Issue:** `(metadata.get("health") or {}).get(bare_id)` raises `AttributeError` when `health` is a list/string, and `dict(stored_entry)` raises `ValueError` when an entry is a scalar. The script loads raw snapshot JSON (no `load_snapshot` validation), and the sibling `_capability_row` already guards with `isinstance`. Confirmed: `_health_row("m", {"health": ["x"]})` raises `AttributeError`, `_health_row("m", {"health": {"m": "oops"}})` raises `ValueError`.

**Fix:** `health_map = metadata.get("health"); stored = health_map.get(bare_id) if isinstance(health_map, dict) else None; stored = stored if isinstance(stored, dict) else {}`.

### IN-04: Bare-id normalization differs between the two health projections

**File:** `src/opencode_go_model_optimizer/ingest/snapshot.py:95` and `scripts/optimizer_issue/common.py:528-531`

**Issue:** `attach_health` looks up `metadata.health.get(m.id)` verbatim, while `_health_row` strips the first path segment (`_bare_id("opencode-go/x") == "x"`). They agree for today's slash-free catalogue ids, but any id containing `/` would attach health in `explanations` and not in `models.json` (or vice versa), and the first-segment strip also mis-handles a genuinely nested id. Define "bare id" once and share it.

**Fix:** Use one helper on both sides (e.g. normalize by the known `PROVIDER_ID` prefix rather than by partitioning on the first `/`).

### IN-05: `format_health` renders an empty-string state as a blank cell

**File:** `src/opencode_go_model_optimizer/formatters/table.py:36-41`

**Issue:** Only the exact string `"unknown"` maps to `"?"`; a `state` of `""` (possible from a hand-edited or legacy snapshot - `parse_status` maps empty to `"unknown"`, but stored health is not re-normalized) falls through to the verbatim return and renders as an empty table cell, which reads as "no data" rather than "unknown". The function's stated contract is that unknown is visibly distinct from healthy.

**Fix:** `if health is None or not health.state or health.state == "unknown": return "?"`.

---

_Reviewed: 2026-12-21T02:02:06Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
