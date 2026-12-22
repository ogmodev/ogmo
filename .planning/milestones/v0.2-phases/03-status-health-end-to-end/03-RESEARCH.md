# Phase 3: Status / Health End-to-End - Research

**Researched:** 2026-12-19
**Domain:** Best-effort public status-feed ingestion, snapshot-level health metadata, fail-open-but-labelled selection filters (Python CLI / pydantic / httpx)
**Confidence:** HIGH for the feed shape and in-repo seams; MEDIUM for the derived window-count semantics (see Assumptions)

**Provenance key:** `[VERIFIED: path:lines]` = source-of-truth file opened this session (quoted verbatim); `[VERIFIED: live probe 2026-12-19]` = upstream payload fetched and inspected this session; `[CITED: ...]` = prior planning artifact or project doc; `[ASSUMED]` = a design judgment that needs confirmation before being locked.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Health storage & status fetch
- Health is stored at snapshot level: `SnapshotMetadata.health` map keyed by bare model id, with status provenance (`status_source`, `fetched_at`, upstream `stale`); per-model health is a published projection resolved at selection/publication time. Stays additive on `SNAPSHOT_SCHEMA_VERSION=4`; `diff` capability fields untouched. — **Reversibility:** costly — persisted in every snapshot on disk/cache and in published artifacts; moving to per-model later would need a migration of stored snapshots.
- Fresh fetch of the status feed per run, no cross-run cache; record `fetched_at` and upstream `stale`, never block the snapshot. A labelled TTL cache is an optional later additive optimisation. — Reversibility: reversible.

#### Health UX
- Add a Health column to the `--explain` select table (consistent with the Phase 2 capability columns).

#### Decided autonomously
- [Status source] Q: "Which URL?" → Selected: "Canonical https://status.opencode.ai/api/status (research-verified; brief URL 404s)" — one constant.
- [Mapping] Q: "How is a model matched?" → Selected: "Exact NormalizedModel.id against the go component breakdown only; near-match or other component → unknown" — one resolver.
- [Vocabulary] Q: "How are upstream states handled?" → Selected: "Passed through verbatim; absent → unknown; never coerced to operational" — pure passthrough.
- [Health shape] Q: "Which fields?" → Selected: "state, degraded_windows_7d, outage_windows_7d, observed_ttft_s, observed_tps, fetched_at, scope" — additive object.
- [Gates] Q: "Filter semantics?" → Selected: "Fail-open-but-labelled on unknown; same reason helper in both filter paths, before the free-tier early return and before Pareto" — shared helper.
- [Non-scoring] Q: "Can health touch ranking?" → Selected: "No — never in BPE/Pareto/speed_tps; out of diff capability fields" — separate object.
- [Degradation] Q: "On fetch/parse error?" → Selected: "status_source unavailable, health unknown, snapshot still succeeds, exit codes 1/4 unchanged" — best-effort module.
- [Settings & reasons] Q: "Echo & wording?" → Selected: "Flat exclude_outage/exclude_degraded; reason 'health state {state} (--exclude-{flag})' following the Phase 2 convention" — additive keys.

### the agent's Discretion
- Exact internal key names/shape of the metadata health map and its provenance fields.
- Tolerant parser mapping details (upstream field names, epoch-ms sanity checks, scope label values).
- Health column layout in the `--explain` table (header, abbreviation, placement, transparency of unknown).
- Whether `models.json` health rows are emitted for every catalogue model or only those resolvable, as long as unmonitored models read `unknown` and are never penalized.

### Deferred Ideas (OUT OF SCOPE)
- Labelled local-CLI TTL cache for the status feed (only if ever needed; never in the published path).
- Settings-aware `diff` narrative for health-driven exclusions.

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REQ-004 | New `ingest/status.py` fetches `GET https://status.opencode.ai/api/status` (unauthenticated, strict content type, tolerant parsing, fresh fetch) and degrades to `status_source: "unavailable"` on any error; additive `health` metadata in `models.json` and `select.json` `explanations.<tier>`; unmonitored models are `unknown`; status `tps` never merges with AA `speed_tps` `[CITED: .planning/REQUIREMENTS.md:24]` | Live feed shape (verified), parser/resolver design (Patterns 1–4), projection sites (Pattern 6), degradation wiring (Pattern 1), validation (§ Validation Architecture) |
| REQ-005 | Opt-in `--exclude-outage` / `--exclude-degraded` with clear `excluded[].reasons`; unknown health passes (fail-open-but-labelled); BPE math unchanged `[CITED: .planning/REQUIREMENTS.md:25]` | Filter helper (Pattern 5), the two existing filter paths `[VERIFIED: engine/tiers.py:62-81]` `[VERIFIED: engine/criteria.py:109-124]`, Pareto-invariant test design |

</phase_requirements>

## Summary

Phase 3 threads one more orthogonal signal through the existing pipeline: the public OpenCode status feed becomes a best-effort ingest source, its per-model states are stored at snapshot level (never on `NormalizedModel`), and they are projected at selection/publication time into `explanations.<tier>` and `models.json`, with two opt-in filters that only ever exclude *known-bad* health. The phase is additive on `SNAPSHOT_SCHEMA_VERSION=4`: health lives inside `SnapshotMetadata`, whose fields all have defaults, so old snapshots validate unchanged and the `optional` frozenset in `_validate_snapshot_payload` needs no change `[VERIFIED: ingest/snapshot.py:338]` `[VERIFIED: ingest/models.py:256-269]`.

The upstream feed was probed live this session: `GET https://status.opencode.ai/api/status` returns 200 `application/json; charset=utf-8`, ~91 KB, `cache-control: public, max-age=15, stale-while-revalidate=30` `[VERIFIED: live probe 2026-12-19]`. The only fields we need are `components[]` (the `go` component's `breakdown[]`) and `history[]` (for 7-day window counts); `incidents[]` is a 200-entry history that must never be read as current state, and per-model `speed{ttft,tps}` is observational metadata that must never reach `speed_tps`. The parser must be two-layer: tolerant dict access at the wire boundary (never a bare upstream `Literal`), then a strict normalized pydantic model.

The biggest plan-time risk is not the parser, it is the test-suite blast radius: `_fetch_and_build` will now issue a status request, so `tests/conftest.py::patched_sources` must stub `fetch_status` (otherwise the whole offline suite starts hitting the network), and `test_matching_provenance.py` asserts the exact source-provenance key set `{"catalogue", "docs", "models_dev"}` `[VERIFIED: tests/test_matching_provenance.py:158]` which gains `"status"`. The second risk is silent: health data sneaking into Pareto inputs or service-level status being interpolated into per-model state. Both are structurally preventable by keeping health out of `NormalizedModel`'s serialized fields and by mapping only exact `go`-breakdown ids.

**Primary recommendation:** add a best-effort `ingest/status.py` returning a `StatusSnapshot | None`; store a sparse `SnapshotMetadata.health` map plus `status_source`/`status_fetched_at`/`status_stale`; attach per-model health as a run-scoped private attribute at CLI prep (the existing `_request_estimate`/`_price_multiplier` precedent); gate with one `health_reasons(m, c)` used by both filter paths; project explicitly into explanations, the table, settings and `models.json`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Status fetch / parse | Ingestion (`ingest/status.py`, new) | HTTP helper (`ingest/http.py::client_scope`) | One more best-effort source beside `fetch_models_dev`; the HTTP layer already owns UA/timeout `[VERIFIED: ingest/http.py:28-51]`. |
| Snapshot storage | Data model (`ingest/models.py::SnapshotMetadata`) | Snapshot build (`ingest/snapshot.py::create_snapshot`) | Locked: snapshot-level map + provenance, not per-model `[CITED: 03-CONTEXT.md:17]`. |
| Per-run resolution | CLI controller (`cli.py` prep helpers) | Data model (private attr + property) | Mirrors `apply_plan` setting `_request_estimate` and `apply_price_basis` setting `_price_multiplier` `[VERIFIED: ingest/snapshot.py:74-80]` `[VERIFIED: engine/pricing.py:207-236]`. |
| Filter logic | Engine (`engine/criteria.py`) | Engine (`engine/tiers.py`) | One reason helper consumed by `_apply_filters` and `exclusion_reasons`, the Phase 2 precedent `[VERIFIED: engine/criteria.py:83-101]`. |
| CLI surface | CLI (`cli_parser.py`, `cli.py`) | Engine criteria | `store_true` flags on the shared `filt` parent `[VERIFIED: cli_parser.py:176-257]`. |
| JSON projections | Formatters (`formatters/select.py`) | Scripts (`scripts/optimizer_issue/common.py`) | `explanations`/`settings`/snapshot block in select; `models.json` rows in `build_models_rows` `[VERIFIED: scripts/optimizer_issue/common.py:571-625]`. |
| Human table | Formatters (`formatters/select.py` + `formatters/table.py`) | — | Health column through `_select_table_headers`/`_select_table_row` and `render_table` padding `[VERIFIED: formatters/select.py:378-428]`. |
| Drift reporting | Engine (`engine/diff.py`) | — | **Out of scope:** health is not a diff capability field; a health-only change must produce no diff. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.15.3 `[VERIFIED: uv run python --version]` | Runtime | Project requires `>=3.15`; stdlib `datetime.fromtimestamp(ms/1000, tz=UTC)` handles epoch-ms with no `dateutil`. |
| pydantic | 2.14.3 (pinned by `uv.lock`) | `ModelHealth`/`StatusSnapshot` normalized models + snapshot validation | Already the model layer for `SnapshotMetadata` `[VERIFIED: ingest/models.py:256-281]`; plain `str`/`int | None`/`float | None` fields need no custom codec. |
| httpx | 0.28.1 (pinned by `uv.lock`) | Status GET | Existing HTTP layer; `MockTransport` covers every failure mode in tests `[VERIFIED: tests/conftest.py:143-145]`. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 `[VERIFIED: uv run pytest --version]` | Test runner | Offline matrix + live opt-in contract test. |
| ruff | 0.17.4 `[VERIFIED: uv run ruff --version]` | Lint/format | CI gate. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `httpx` via `client_scope` | `urllib.request` | Research probes showed a bare urllib UA got 403 from the status host; the project UA through `client_scope` is the verified path `[CITED: .planning/research/SUMMARY.md:102]`. |
| stdlib `datetime.fromtimestamp` | `dateutil` | Zero-new-deps invariant; stdlib is exact for epoch-ms. |
| pydantic model for normalized health | plain dataclass | Snapshot metadata is pydantic already; `model_dump(mode="json")` gives the published shape for free. |
| Fresh fetch | TTL cache | Locked by CONTEXT: no cross-run cache in v0.2 `[CITED: 03-CONTEXT.md:18]`. |

**Installation:** none — zero new dependencies `[CITED: .planning/REQUIREMENTS.md:55]`.

**Version verification:** every package above is already pinned; this phase installs nothing.

## Package Legitimacy Audit

No external packages are installed by this phase. It uses only existing dependencies (`pydantic`, `httpx`) and the stdlib, so the Package Legitimacy Gate is not applicable.

## Architecture Patterns

### System Architecture Diagram

```
https://status.opencode.ai/api/status  (unauth GET, UA only, 10s timeout)
        │  200 application/json only         404/HTML · 5xx · timeout · bad JSON
        ▼                                          │
 ingest/status.py::fetch_status                     ▼
   strict content-type → parse_status          returns None + short error
        │                                          │
        ▼                                          ▼
 components[service=="go"].breakdown[]      SnapshotMetadata.status_source = "unavailable"
   exact id == NormalizedModel.id           health = {}  → every model unknown
   + history[] window counts                       │
        │                                          │
        └──────────────┬───────────────────────────┘
                       ▼
        SnapshotMetadata.health (sparse map, bare id)
        + status_source / status_fetched_at / status_stale
                       │  persisted in snapshot v4 (additive)
                       ▼
   cli prep: plan_models → attach_health(models, metadata)   (private attr _health)
                       │
      ┌────────────────┼──────────────────────────┐
      ▼                ▼                          ▼
 _apply_filters   exclusion_reasons        explain_tiers / table / settings /
 (health_reasons) (health_reasons)          _snapshot_block / build_models_rows
      │                │                          │
      ▼                ▼                          ▼
  Pareto pool      excluded[].reasons        select.json explanations.health,
  (UNCHANGED math)                           models.json rows, --explain Health col
```

Health data enters once at ingest, is normalized once, and every consumer surface is a projection of the same stored values. `engine/pareto.py` is untouched: it reads only `aa_iq`/`aa_engineering`/`aa_categories`/`speed_tps`/`cost`/`request_estimate` `[VERIFIED: engine/pareto.py:74-120,151-225]`.

### Recommended Project Structure

One new module; everything else is an existing file:

```
src/opencode_go_model_optimizer/
├── ingest/
│   ├── status.py        # NEW: STATUS_URL, StatusSnapshot, parse_status, fetch_status
│   ├── models.py        # MOD: ModelHealth; SnapshotMetadata health/status_* fields
│   └── snapshot.py      # MOD: status future, _SOURCE_LABELS, create_snapshot kwargs
├── engine/
│   ├── criteria.py      # MOD: exclude_outage/exclude_degraded + health_reasons
│   └── tiers.py         # MOD: _apply_filters clause
├── formatters/
│   ├── select.py        # MOD: explanations health, settings keys, Health column
│   └── table.py         # MOD: format_health cell
├── cli_parser.py        # MOD: two store_true flags on `filt`
├── cli.py               # MOD: criteria wiring, attach_health, snapshot block, prefer reason
scripts/optimizer_issue/common.py  # MOD: health projection per models.json row
scripts/refresh_test_fixtures.py   # MOD: clear/rename health when regenerating the fixture
tests/conftest.py                  # MOD: stub fetch_status in patched_sources
```

### Pattern 1: Best-effort source, never a snapshot-breaking future

**What:** `fetch_status(client=None, errors=None) -> StatusSnapshot | None` mirrors `fetch_models_dev` `[VERIFIED: ingest/models_dev.py:92-100]`:
```python
def fetch_models_dev(client=None, url=MODELS_DEV_URL):
    """Fetch models.dev metadata, returning {} on any network or payload error."""
    try:
        return parse_models_dev(get_json(client, url))
    except httpx.HTTPError, ValueError:
        return {}
```
but returns `None` (absence is meaningful) and appends a short reason to `errors`.

**When to use:** Every failure path. Contrast the console scrape, which *raises* and aborts the snapshot `[VERIFIED: ingest/snapshot.py:516-519]`; status has no such right `[CITED: .planning/research/SUMMARY.md:109]`.

**Wiring in `_fetch_and_build` (existing ThreadPool block `[VERIFIED: ingest/snapshot.py:486-509]`):**
- submit `fut_status = executor.submit(fetch_status, client=active_client, errors=status_errors)` beside the other futures;
- consume `status = fut_status.result()` inside the same block;
- after the block: `if status is None: warnings.append("OpenCode status feed unavailable (<detail>); model health is unknown")`;
- pass `status=status` and `status_source="live" if status is not None else "unavailable"` to `create_snapshot`.

**Content-type strictness (REQ-004):** `get_json` does not check content type `[VERIFIED: ingest/http.py:46-51]`. Implement a local `_get_status_json` in `status.py` using `client_scope`:
```python
with client_scope(client) as http:
    response = http.get(url)
    response.raise_for_status()
    ctype = response.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype != "application/json":
        raise ValueError(f"unexpected content type {ctype or 'none'!r}")
    return response.json()
```
The live feed returns `application/json; charset=utf-8` `[VERIFIED: live probe 2026-12-19]`, so the `split(";")[0]` comparison accepts it and rejects `text/html` even when the body happens to be JSON-parseable.

**Credential hygiene:** the shared client carries only `User-Agent` `[VERIFIED: ingest/http.py:34]`; AA sets `headers={"x-api-key": api_key}` per request `[VERIFIED: ingest/artificial_analysis.py:415-427]`. `fetch_status` must pass no `headers=` and must never echo request/response headers or bodies into `errors` (public Pages publish `fetch-log.txt`).

**Source provenance:** register `STATUS_URL: "status"` in `_SOURCE_LABELS` `[VERIFIED: ingest/snapshot.py:406-411]`; the response hook records url/status/fetched_at/sha256/bytes only.

### Pattern 2: Two-layer tolerant parser (wire guards first, strict model second)

**What:** Read the untrusted payload with plain dict/list/type guards into normalized values, then hand only normalized values to pydantic. Never put a bare upstream enum on the wire boundary `[CITED: .planning/research/PITFALLS.md:96-105]`.

Live payload shape, probed this session `[VERIFIED: live probe 2026-12-19]`:
- top level keys: `"components","history","incidents","notes","since","stale","status","updatedAt"`; types `updatedAt: number`, `since: number`, `stale: boolean`, `status: string`, `components: array`, `incidents: array`, `notes: array`, `history: array`.
- component keys: `"breakdown","models","reason","service","since","speed","status"`.
- breakdown entry keys: `"id","reason","speed","status"`, plus `"base"` on variant entries (e.g. `id=deepseek-v4.1-flash-fast base=deepseek-v4.1-flash`).
- `speed` keys: `"tps","ttft"` (ttft is milliseconds: e.g. `1788` → 1.788 s).
- `history` is 56 buckets × 3 h = 7 days; each bucket `{start, services{service:status}, models{go:{id:status}}}`. Status vocabulary observed across history: `degraded`, `operational`, `outage` (no `outage` in the current breakdown).
- service set today: `console, logs, inference, go, payg, free`; `go` breakdown has 7 entries today (it had 6 on 2026-12-14) — rotation is normal.

**Mapping rules (locked + researched):**
- Select the component with `service == "go"` only; ignore `payg`, `free`, and everything else.
- Match `NormalizedModel.id` exactly to `breakdown[].id`. Never `norm_name`, never strip `-free`, never follow `base`, never use a different component.
- `state` = the entry's `status` string verbatim when it is a non-empty string; otherwise `"unknown"`. No `Literal`, no coercion to `operational`.
- `observed_ttft_s` = `ttft / 1000` rounded to 3 decimals when `ttft` is a positive number (reject bool); else `None`. `observed_tps` = `tps` when positive number (reject bool); else `None`.
- `degraded_windows_7d` / `outage_windows_7d` = count of `history[].models.go[id]` buckets equal to `degraded` / `outage`; `None` when the id never appears in history (see Assumptions A2).
- `fetched_at` = `now_iso()` at successful fetch; `scope` = `"model"` for a breakdown hit (see A3).
- `stale` = top-level `stale` only when `type(value) is bool`, else `None`.

**Epoch-ms sanity:** `updatedAt`/`since`/`history[].start` are numbers. Convert only when `type(v) is int` (bool is an int subclass) and `946684800000 <= v <= 4102444800000` (2000-01-01 … 2100-01-01), then `datetime.fromtimestamp(v / 1000, tz=UTC)`; else drop the timestamp. This is provenance-only and never load-bearing.

**Defensive bounds:** iterate lists linearly (56 history buckets × ≤ ~10 ids); skip non-dict entries; skip non-str ids; first id wins on duplicates (the `_register` convention `[VERIFIED: ingest/models_dev.py:58-62]`). No recursion, no payload retention.

### Pattern 3: One resolver, exact id, `go` only

```python
def _go_breakdown(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Breakdown entries of the go component only (the Go catalogue is what we publish)."""
    for component in payload.get("components") or []:
        if isinstance(component, dict) and component.get("service") == "go":
            breakdown = component.get("breakdown")
            return [e for e in breakdown if isinstance(e, dict)] if isinstance(breakdown, list) else []
    return []
```

The mapping tests must prove the negative cases explicitly: an id that appears only under `payg`/`free` resolves to `unknown`; a near-match name (`glm-5.3` vs `glm-5.3-flash`) resolves to `unknown`; a catalogue id equal to another entry's `base` resolves to `unknown`; a `go` component that is `degraded` with no breakdown entry leaves that model `unknown` (no service interpolation).

### Pattern 4: Snapshot-level storage, run-scoped projection

**Storage (locked):** `SnapshotMetadata` gains fields with defaults so old payloads validate:
```python
class ModelHealth(BaseModel):
    state: str = "unknown"                 # upstream status verbatim; "unknown" when absent
    degraded_windows_7d: int | None = None
    outage_windows_7d: int | None = None
    observed_ttft_s: float | None = None
    observed_tps: float | None = None
    fetched_at: str | None = None
    scope: str = "unknown"                 # "model" = exact go-breakdown hit

class SnapshotMetadata(BaseModel):
    ...
    health: dict[str, ModelHealth] = Field(default_factory=dict)
    status_source: str = "unknown"         # "live" | "unavailable" | "unknown" (pre-health payload)
    status_fetched_at: str | None = None
    status_stale: bool | None = None
```
`SnapshotMetadata` already carries per-source provenance in exactly this style `[VERIFIED: ingest/models.py:256-269]`. No `optional` set change: the validator only enumerates `NormalizedModel` fields `[VERIFIED: ingest/snapshot.py:338-349]`, and `Snapshot.model_validate` fills metadata defaults.

**Projection (locked): per-model health is resolved at selection/publication time.** Recommended mechanism: a private attribute with a property, copying the two existing run-scoped fields `[VERIFIED: ingest/models.py:126-148]`:
```python
_health: ModelHealth | None = PrivateAttr(default=None)

@property
def health(self) -> ModelHealth | None: ...
@health.setter
def health(self, value: ModelHealth | None) -> None: ...
```
Verified this session on the installed pydantic: private attrs survive `model_copy()`, `model_copy(update=...)` and `deepcopy` (needed because `plan_models` deep-copies `[VERIFIED: ingest/snapshot.py:83-85]`, `evaluate_pareto` copies `[VERIFIED: engine/pareto.py:152]`, and `apply_price_basis` copies `[VERIFIED: engine/pricing.py:233]`).

`attach_health(models, metadata)` sets `m.health = metadata.health.get(m.id)` after `plan_models` in `_prepare_selection_context` and `_prepare_selections` `[VERIFIED: cli.py:554-605]`. Missing entry ⇒ `None` ⇒ unknown ⇒ filters inert.

*Alternative if the planner prefers no hidden state:* thread `health: Mapping[str, ModelHealth] | None = None` through `select_tiers`/`rank_catalog`/`_apply_filters`/`exclusion_reasons` and into `explain_tiers`. It is more explicit but touches more signatures and more tests; the private-attr route matches existing precedent.

### Pattern 5: One fail-open reason helper, both filter paths

```python
_HEALTH_GATES: tuple[tuple[str, frozenset[str], str], ...] = (
    ("exclude_outage", frozenset({"outage"}), "outage"),
    ("exclude_degraded", frozenset({"degraded", "outage"}), "degraded"),
)

def health_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Named reasons for active health filters matching a KNOWN state; unknown passes."""
    health = m.health
    state = health.state if health is not None else None
    if state is None:
        return []
    return [
        f"health state {state} (--{flag.replace('_', '-')})"
        for flag, states, _ in _HEALTH_GATES
        if getattr(c, flag) and state in states
    ]
```
- Add `exclude_outage: bool = False` / `exclude_degraded: bool = False` beside `require_zdr` `[VERIFIED: engine/criteria.py:13-41]`.
- `_apply_filters`: add `and not health_reasons(m, c)` after the capability clause `[VERIFIED: engine/tiers.py:70-81]`. This covers the paid Pareto pool, the free recency pool and `--prefer` seeding because all receive the already-filtered list `[VERIFIED: engine/tiers.py:258-270]`.
- `exclusion_reasons`: append after capability reasons and **before** the `kind == "free"` early return `[VERIFIED: engine/criteria.py:109-124]`; ordering catalogue → privacy → capability → health → free/no-benchmark.
- Reason wording is locked: `health state {state} (--exclude-{flag})` `[CITED: 03-CONTEXT.md:31]`. With both flags on an outage model, emit both reasons (one per matching flag) in `_HEALTH_GATES` order unless the planner deliberately picks one; lock whichever in tests.
- `--prefer`: extend `_preferred_issues` with a health-excluded set after privacy → capability (Phase 2 precedence) so a pin excluded by a health filter does not warn "not found" `[VERIFIED: cli.py:299-326]`. Recommended, not required by SC3.

**Gate error honesty:** `_rank_paid_tiers` raises `CapabilityGateError` only when capability gates are active and the pool is empty, else `BenchmarksUnavailableError` `[VERIFIED: engine/tiers.py:190-202]`. If health filters empty the pool, the current code would blame AA. Recommended: generalize the message/condition to name any active filter flag (capability or health) when `not evaluated`.

### Pattern 6: Project explicitly; never from an `exclude_none` dump

`rank.json` drops `None` fields `[VERIFIED: formatters/rank.py:84]`, so health keys must be built explicitly, exactly as Phase 2 did for capabilities.

- `explain_tiers` `[VERIFIED: formatters/select.py:163-215]`: add `"health": <object>` to the selected-model dict and the empty-tier `else` branch. The object is `m.health.model_dump(mode="json")` when present, else a synthesized unknown object. Add a keyword `health_fetched_at: str | None = None` so unknown entries can still carry the snapshot's fetch time; `_plan_payload` already holds `snapshot_info` and can pass `snapshot_info.get("status_fetched_at")` `[VERIFIED: cli.py:363-392]`.
- `_snapshot_block` `[VERIFIED: cli.py:348-360]`: add `status_source`, `status_fetched_at`, `status_stale` to `snapshot_info` (inside `snapshot{}`, not a fourth provenance key).
- `settings_payload` `[VERIFIED: formatters/select.py:122-144]`: add flat `"exclude_outage"` / `"exclude_degraded"`.
- `_select_table_headers`/`_select_table_row` `[VERIFIED: formatters/select.py:378-428]`: add a `Health` header after `Reasoning` (before `Price x`) and a cell via a new `format_health(m)` in `table.py`. Recommended cell: `?` when no health or state unknown, else the verbatim state (optionally abbreviated `ok`/`deg`/`out`; the JSON is the contract, the table is UX). Keep unknown visibly distinct from `operational`, mirroring `format_capability` `[VERIFIED: formatters/table.py:29-33]`.
- `models.json` (`build_models_rows` `[VERIFIED: scripts/optimizer_issue/common.py:571-625]`): read `snapshot_payload["metadata"]["health"]` and `["metadata"]["status_fetched_at"]`; derive the bare id from the row's `id` (snapshot/rank rows) or by stripping the `opencode-go/` prefix from `model_id` (select-only rows). Emit a `health` object for **every** row, unknown when absent. Do not source it from `rank_row or snap_row or ex` (the whole-row choice at line 604 drops nulls).
- `scripts/refresh_test_fixtures.py`: it clears `metadata["sources"]` because provenance is live-specific `[VERIFIED: scripts/refresh_test_fixtures.py:148-150]`; the health map is keyed by real ids and would dangle after renaming. Clear `metadata["health"]` and reset/rename `status_*` in the same block (or rename keys through `RENAMES` and drop unknown keys).

### Anti-Patterns to Avoid

- **Per-model health on `NormalizedModel` as a serialized field:** violates the locked storage decision and bloats every snapshot; use metadata + a non-serialized run-scoped projection.
- **Service-level fallback for state:** "go component is degraded" ≠ "this model is degraded"; explicitly rejected as false precision `[CITED: .planning/research/FEATURES.md:55]` and superseded by the locked exact-id mapping.
- **Fuzzy matching (`norm_name`, `-free` stripping, `base`-following):** conflates plan variants and resurrects stale ids `[CITED: .planning/research/PITFALLS.md:62-79]`.
- **Reading current state from `incidents[]`:** 200 entries of resolved history; use breakdowns only.
- **Bare `Literal` on the wire boundary:** a new upstream enum raises `ValidationError` and kills the snapshot `[CITED: .planning/research/PITFALLS.md:96]`.
- **Absence coerced to `operational` (or to `outage`):** absence is `unknown`, and unknown passes the filters.
- **Excluding unknown health:** inverts the deliberate fail-open asymmetry and lets a status outage empty every tier.
- **Merging `observed_tps` into `speed_tps`:** rewrites every paid tier through the `fast` profile.
- **Filtering after Pareto:** changes frontier denominators; gates belong in `_apply_filters` pre-Pareto.
- **Gating only one of the two paths:** picks change without reasons, or reasons without picks.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP fetch/timeout/UA | Raw `urllib` or a new client | `ingest/http.py::client_scope` `[VERIFIED: ingest/http.py:28-36]` | Verified UA acceptance; 10 s timeout already set. |
| Epoch-ms conversion | Custom date math | `datetime.fromtimestamp(v / 1000, tz=UTC)` + range guard | stdlib-exact; avoids seconds/ms mixups via the guard. |
| JSON decode | Custom parser | `response.json()` after a content-type check | httpx already decodes. |
| Normalized health model | Dict juggling everywhere | pydantic `ModelHealth`/`StatusSnapshot` | Same layer as the snapshot; free JSON-mode dump. |
| Tri-state numeric guards | Ad-hoc `if v:` | `numbers.is_number` (rejects bool) `[VERIFIED: numbers.py:26-29]` | Bool is an int subclass; the repo already paid for this lesson. |
| Table padding | New renderer | `render_table` pads short rows `[VERIFIED: formatters/table.py:86-94]` | Already handles the extra column. |
| Status cache | Any cache layer | Nothing (locked: fresh fetch) | A cache mislabels staleness as live. |
| Snapshot version bump | v5 + migration | Additive metadata defaults on v4 | Locked; metadata fields need no validator change. |

**Key insight:** this phase is one small fetch/parse module plus projections through seams that already exist. The genuinely new logic is the resolver, the window-count derivation and the fail-open reason helper; everything else is wiring.

## Runtime State Inventory

> This phase changes a persisted payload contract (snapshot metadata) even though it is not a rename.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Local snapshot cache and published `snapshot.json` artifacts carry v4 payloads without health `[VERIFIED: ingest/snapshot.py:359-403]` | None — `SnapshotMetadata` defaults fill in; no migration. Health in a cached snapshot is labelled by `status_fetched_at`. |
| Live service config | None — no external service embeds health data | None |
| OS-registered state | None | None |
| Secrets/env vars | None new. `AA_API_KEY` exists in the shared job env; the status request must not carry it | Assert header absence in a test |
| Build artifacts | `tests/fixtures/live_snapshot.json` is a pre-health v4 payload `[VERIFIED: tests/fixtures/live_snapshot.json metadata keys]`; `scripts/refresh_test_fixtures.py` regenerates it | Keep the fixture unchanged this phase (it proves backward compatibility); update the refresh script so a future refresh clears/renames health |

**Canonical question:** *After every file is updated, what runtime systems still have the old payload?* Cached and previously published v4 snapshots. They load unchanged with empty health because metadata fields are defaulted; nothing is migrated or rewritten.

## Common Pitfalls

### Pitfall 1: Status fetch aborts or fails the snapshot
**What goes wrong:** A raising status future (or an unhandled `MockTransport` 500) turns status weather into optimizer weather.
**Why it happens:** `_fetch_and_build` awaits `.result()` and console profiles already prove the raise path `[VERIFIED: ingest/snapshot.py:505-519]`.
**How to avoid:** `fetch_status` catches `httpx.HTTPError, ValueError` and returns `None`; additionally wrap `.result()` in the same catch and append a warning; never append the status error to `warnings` in a way that blocks.
**Warning signs:** `fetch` exits 1 while the status host is down; a test without a status stub makes a real request.

### Pitfall 2: Credential leakage to the public status host
**What goes wrong:** `x-api-key`/`authorization` sent to `status.opencode.ai`, or echoed into warnings that are published on Pages (`fetch-log.txt` is public).
**Why it happens:** `AA_API_KEY` sits in the shared job env; a client-wide header or a verbose error string leaks it.
**How to avoid:** status request passes no headers; errors carry type + HTTP status code only; mock-transport header-absence test.
**Warning signs:** captured status request headers contain `x-api-key`; a warning contains a header value or body.

### Pitfall 3: `observed_tps` contaminating `speed_tps`
**What goes wrong:** Every paid tier re-ranks through the `fast` profile because health throughput was written into the AA field.
**Why it happens:** Both are "tokens per second" and the health object is nearby.
**How to avoid:** Health lives only in `ModelHealth` (metadata/private attr); `pareto.effective_quality` reads only `m.speed_tps` `[VERIFIED: engine/pareto.py:118-120]`; add a test asserting `speed_tps` is unchanged with health present/permuted.
**Warning signs:** tiers move when health is added with no filter flags.

### Pitfall 4: Service-level or near-match mapping
**What goes wrong:** A model absent from the `go` breakdown inherits the `go` component state, or `glm-5.3` matches `glm-5.3-flash`.
**Why it happens:** It looks more useful than honest `unknown`.
**How to avoid:** Exact `id` equality against `go` breakdown entries only; tests for payg-only, free-only, `base`, and near-match ids.
**Warning signs:** `--exclude-degraded` excludes a model with no breakdown row; a `-free` id resolves.

### Pitfall 5: Bare upstream enum / lax bool on the wire boundary
**What goes wrong:** A new upstream state string raises and kills the snapshot, or `"false"`/`1` coerces to True.
**Why it happens:** pydantic's default `Literal`/`bool` behavior.
**How to avoid:** normalize with `isinstance(v, str)` / `type(v) is bool` / `is_number` before constructing the model; `state: str` only.
**Warning signs:** `ValidationError` attributable to status; a truthy non-bool accepts a value.

### Pitfall 6: Epoch-ms treated as seconds
**What goes wrong:** `fetched_at` becomes 1970 or year 57000 and poisons provenance.
**How to avoid:** int-type guard + sane range before conversion `[CITED: .planning/research/PITFALLS.md:104]`.
**Warning signs:** absurd timestamps in snapshot metadata.

### Pitfall 7: Unstubbed status fetch in the offline suite
**What goes wrong:** `patched_sources`-based tests make real network calls (flaky, slow, CI-hostile), or fail on an unexpected request.
**Why it happens:** `_fetch_and_build` gains a new future that no existing fixture patches `[VERIFIED: tests/conftest.py:72-118]`.
**How to avoid:** add a `status` parameter to `patched_sources` and patch `snapshot.fetch_status`; update the exact-source-set assertion `[VERIFIED: tests/test_matching_provenance.py:158]`.
**Warning signs:** tests hang ~10 s; sources include `status` unexpectedly.

### Pitfall 8: Broken golden key sets
**What goes wrong:** `tests/test_baseline_golden.py` fails on `set(payload["settings"])` after two settings keys are added `[VERIFIED: tests/test_baseline_golden.py:53-73,115]`.
**How to avoid:** update `SETTINGS_KEYS` in the same commit; it is a deliberate additive contract change.
**Warning signs:** golden fails only on the settings key set.

### Pitfall 9: Health-only change leaking into `diff`
**What goes wrong:** A health change appears as a model modification, violating "diff capability fields untouched".
**Why it happens:** Health entries are tempting to add to `CAPABILITY_FIELDS`.
**How to avoid:** do not touch `engine/diff.py`; add a test that two snapshots differing only in health produce `has_changes() == False`.

### Pitfall 10: Misattributing an all-filtered pool to AA
**What goes wrong:** Health filters empty the pool and the error says AA data is missing; exit code 1 with a misleading message (or exit 4 if AA was transient).
**How to avoid:** extend the gate-error branch in `_rank_paid_tiers` to name active health filters `[VERIFIED: engine/tiers.py:190-202]`.

## Code Examples

### Status model + parser skeleton
```python
# ingest/status.py
STATUS_URL = "https://status.opencode.ai/api/status"

def _state(value: Any) -> str:
    """Upstream status verbatim; anything that is not a non-empty string is unknown."""
    return value.strip() if isinstance(value, str) and value.strip() else "unknown"

def _positive(value: Any) -> float | None:
    return float(value) if is_number(value) and value > 0 else None

def parse_status(payload: Any) -> StatusSnapshot:
    if not isinstance(payload, dict):
        return StatusSnapshot()
    stale = payload.get("stale")
    health: dict[str, ModelHealth] = {}
    for entry in _go_breakdown(payload):
        model_id = entry.get("id")
        if not isinstance(model_id, str) or not model_id or model_id in health:
            continue
        speed = entry.get("speed") if isinstance(entry.get("speed"), dict) else {}
        ttft = _positive(speed.get("ttft"))
        health[model_id] = ModelHealth(
            state=_state(entry.get("status")),
            observed_ttft_s=round(ttft / 1000, 3) if ttft is not None else None,
            observed_tps=_positive(speed.get("tps")),
            fetched_at=now_iso(),
            scope="model",
            **window_counts(payload, model_id),
        )
    return StatusSnapshot(
        health=health,
        fetched_at=now_iso(),
        stale=stale if type(stale) is bool else None,
        updated_at=_epoch_ms_iso(payload.get("updatedAt")),
    )
```

### Window counts from history
```python
def window_counts(payload: dict[str, Any], model_id: str) -> dict[str, int | None]:
    """7-day degraded/outage window counts for one model, or None when never observed."""
    seen = degraded = outage = 0
    for bucket in payload.get("history") or []:
        models = bucket.get("models") if isinstance(bucket, dict) else None
        go_models = models.get("go") if isinstance(models, dict) else None
        if not isinstance(go_models, dict) or model_id not in go_models:
            continue
        seen += 1
        state = go_models[model_id]
        degraded += state == "degraded"
        outage += state == "outage"
    if not seen:
        return {"degraded_windows_7d": None, "outage_windows_7d": None}
    return {"degraded_windows_7d": degraded, "outage_windows_7d": outage}
```

### Snapshot wiring
```python
# ingest/snapshot.py::_fetch_and_build
fut_status = executor.submit(fetch_status, client=active_client, errors=status_errors)
...
status = fut_status.result()
if status is None:
    warnings.append(
        f"OpenCode status feed unavailable ({'; '.join(status_errors) or 'unknown error'}); "
        "model health is unknown"
    )
...
return create_snapshot(..., status=status,
    status_source="live" if status is not None else "unavailable")

# ingest/snapshot.py::create_snapshot
metadata=SnapshotMetadata(
    ...,
    health=dict(status.health) if status else {},
    status_source=status_source,
    status_fetched_at=status.fetched_at if status else None,
    status_stale=status.stale if status else None,
    sources=dict(sources or {}),
)
```

### Attaching health at CLI prep
```python
# cli.py after plan_models
models = plan_models(snap.models, plan)
attach_health(models, snap.metadata)   # sets the run-scoped private attr
```

### Explanation projection
```python
# formatters/select.py::explain_tiers
def _health_object(m: NormalizedModel | None, fetched_at: str | None) -> dict[str, Any]:
    if m is not None and m.health is not None:
        return m.health.model_dump(mode="json")
    return {
        "state": "unknown", "degraded_windows_7d": None, "outage_windows_7d": None,
        "observed_ttft_s": None, "observed_tps": None,
        "fetched_at": fetched_at, "scope": "unknown",
    }
# selected branch: "health": _health_object(m, health_fetched_at)
# empty branch:    "health": _health_object(None, health_fetched_at)
```

### models.json row projection
```python
# scripts/optimizer_issue/common.py
def _health_row(bare_id: str, metadata: dict[str, Any]) -> dict[str, Any]:
    entry = (metadata.get("health") or {}).get(bare_id)
    if entry is not None:
        return entry
    return {"state": "unknown", "degraded_windows_7d": None, "outage_windows_7d": None,
            "observed_ttft_s": None, "observed_tps": None,
            "fetched_at": metadata.get("status_fetched_at"), "scope": "unknown"}
# row["health"] = _health_row(bare_id, snapshot_payload.get("metadata") or {})
```

### Degradation test matrix
```python
def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("timed out", request=request)


@pytest.mark.parametrize("handler", [
    lambda r: httpx.Response(404, text="<html>not found</html>"),
    lambda r: httpx.Response(500),
    lambda r: httpx.Response(200, text='{"components": []}', headers={"content-type": "text/html"}),
    _timeout,
])
def test_fetch_status_degrades(handler):
    errors: list[str] = []
    client = mock_http_client(handler)
    with patch.dict(os.environ, isolated_env(), clear=True):
        assert fetch_status(client=client, errors=errors) is None
    assert errors
    assert "x-api-key" not in errors[0] and "<html>" not in errors[0]  # no headers or bodies
```

### Live structural probe
```python
# tests/live/test_contract.py
def test_status_feed_is_json():
    with client_scope(None) as http:
        response = http.get(STATUS_URL)
    if response.status_code >= 500:
        pytest.skip("status feed temporarily failing")
    assert response.status_code == 200, "status host/path moved"
    assert response.headers["content-type"].split(";")[0] == "application/json"
    assert isinstance(response.json().get("components"), list)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Per-model `ModelHealth` on `NormalizedModel` (earlier research) | Snapshot-level `SnapshotMetadata.health` + run-scoped projection | Phase 3 discuss `[CITED: 03-CONTEXT.md:17]` | No stale per-model persistence; snapshot stays v4; diff untouched. |
| Service fallback (model → service → unknown) | Exact `go`-breakdown id only, else unknown | Phase 3 discuss `[CITED: 03-CONTEXT.md:25]` | No false precision; unmonitored models are honest unknown. |
| AA-style TTL status cache | Fresh fetch per run, no cross-run cache | Phase 3 discuss `[CITED: 03-CONTEXT.md:18]` | A cache can never masquerade as live health. |
| Current state from `incidents[]` | Current state from `components[].breakdown[]`; history only for 7-day counts | Prior research `[CITED: .planning/research/PITFALLS.md:79]` | No resurrected resolved incidents. |
| Fuzzy name matching | Exact id equality | Prior research + locked | No `-free`/version-drift conflation. |

**Deprecated/outdated:**
- `attachment`-style/stem matching for health ids.
- Treating absence from a breakdown as `operational` or `outage`.
- Fail-closed health gates (only safety signals fail closed).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `observed_ttft_s` is seconds, derived as upstream `ttft`/1000; `ttft` is milliseconds (observed 1788 for a ~1.8 s first token) | Patterns 2/6 | Published unit off by 1000; cosmetic but misleading. Confirm against the status page docs or keep the raw ms field name if uncertain. |
| A2 | `degraded_windows_7d`/`outage_windows_7d` are counts of 3 h history buckets; `None` when the model is never in history | Patterns 2 | If the intended semantics is a percentage or includes absent buckets as operational, published numbers mislead. Fields remain present either way. |
| A3 | `scope` values are `"model"` for exact breakdown hits and `"unknown"` otherwise (no `"service"` under the locked mapping) | Pattern 2 | Purely descriptive; consumers keying on `"service"` would find none. |
| A4 | Health reason with both flags on an outage model emits two reasons (one per flag) | Pattern 5 | `excluded[].reasons` wording; lock in tests. |
| A5 | `status_source` positive value is `"live"` (only `"unavailable"` is fixed by SC2) | Pattern 1 | Cosmetic token; tests should use the constant. |
| A6 | Unmatched models still get a health object with `fetched_at` from snapshot provenance | Pattern 6 | If omitted, `fetched_at` is null for most rows; still schema-valid. |
| A7 | Live coverage test warns (not fails) when `go` breakdown ∩ catalogue is empty (rotation/new model skew) | Validation | A hard assertion would go red on upstream churn. |

**If this table is non-empty:** A1–A4 need a planner/discuss confirmation before becoming locked contract details; A5–A7 are low-risk defaults.

## Open Questions (RESOLVED)

Every question below is resolved; the resolution is the one the phase plans implement.

1. **Should window counts come from `history` at all?** (RESOLVED: yes — 03-01 T2 derives `degraded_windows_7d`/`outage_windows_7d` from the 56 × 3 h `history` buckets for breakdown-matched models and returns None when the id is never observed; absent buckets are never counted as operational.)
   - What we know: no other upstream field carries 7-day counts; `history` is 56 × 3 h buckets keyed by model; counts are cheap and do not persist the payload.
   - What's unclear: whether the milestone intended real counts or null placeholders.
   - Recommendation: derive counts from `history` for breakdown-matched models (A2) and document the denominator ("observed 3 h windows"), or add an explicit `observed_windows_7d` if consumers need the rate. Do not count absent buckets as operational.

2. **Sparse vs complete health map?** (RESOLVED: sparse map plus the `health_fetched_at` fallback parameter in `explain_tiers` and `status_fetched_at` in the models.json projection — 03-01 T1.)
   - What we know: projections synthesize unknown either way; a complete map carries `fetched_at` to every row without plumbing but adds ~4 KB to every snapshot.
   - Recommendation: sparse map + `health_fetched_at` fallback parameter (Pattern 6); the snapshot stays lean and the provenance is still exact.

3. **Private attribute vs explicit parameter for filters?** (RESOLVED: private attribute with property on `NormalizedModel`, the `_request_estimate` precedent — 03-01 T1.)
   - What we know: private attrs survive every copy path in this codebase (verified); explicit params touch `select_tiers`, `rank_catalog`, `_apply_filters`, `_excluded_models`, `exclusion_reasons`, `explain_tiers` and their tests.
   - Recommendation: private attr with property (existing `_request_estimate` precedent), unless the planner prefers no hidden state.

4. **Should `--prefer` warnings name health exclusions?** (RESOLVED: yes — the `_preferred_issues` health branch reports "excluded by health filters" after privacy → capability and before not-found, 03-02 T3.)
   - Recommendation: yes, after privacy → capability → health → not found; small and consistent with Phase 2.

5. **Does the go component's own state get published anywhere?** (RESOLVED: no in v0.2 — no plan projects service-level state; only exact breakdown entries become model health.)
   - Recommendation: no in v0.2 (the component status is not model status). If wanted later, it is additive provenance, not per-model health.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | Build/test | ✓ | 0.13.13 `[VERIFIED: uv --version]` | — |
| Python | Runtime | ✓ | 3.15.3 `[VERIFIED: uv run python --version]` | — |
| pytest | Tests | ✓ | 9.2.0 `[VERIFIED: uv run pytest --version]` | — |
| ruff | Lint/format | ✓ | 0.17.4 `[VERIFIED: uv run ruff --version]` | — |
| Network to `status.opencode.ai` | Live fetch / live test | ✓ (probed 2026-12-19) | — | Offline fixture tests cover the default suite |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** network is not required for the offline suite; live tests stay opt-in (`OCGO_LIVE=1`).

## Validation Architecture

> `workflow.nyquist_validation` is not set in `.planning/config.json` `[VERIFIED: .planning/config.json:1-6]`, so treat validation as enabled.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 `[VERIFIED: uv run pytest --version]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_ingest.py tests/test_engine.py -x -q` |
| Full suite command | `uv run pytest` + `uv run ruff check` + `uv run ruff format --check` (current baseline: 452 passed, 13 skipped `[VERIFIED: uv run pytest -q]`) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REQ-004 | `parse_status`: go-only, exact id, state passthrough, unknown on absence/junk, `base` ignored, speed guarded, window counts | unit | `uv run pytest tests/test_ingest.py -k status -x` | ❌ Wave 0 |
| REQ-004 | Degradation matrix: 404/HTML, 5xx, timeout, wrong content-type, invalid JSON → `status_source == "unavailable"`, snapshot succeeds, exit 0/1/4 unchanged | integration | `uv run pytest tests/test_ingest.py -k status_unavailable -x` | ❌ Wave 0 |
| REQ-004 | No AA credential header on the status request | unit | `uv run pytest tests/test_ingest.py -k status_no_credentials -x` | ❌ Wave 0 |
| REQ-004 | Snapshot metadata roundtrip: health/status provenance persists through save/load/cache; old v4 payload loads | integration | `uv run pytest tests/test_ingest.py -k snapshot_lifecycle -x` | ✅ (extend) |
| REQ-004 | `explanations.<tier>.health` has all seven keys for every tier; `schema_version` stays 1; empty tier included | unit | `uv run pytest tests/test_formatters.py -k health -x` | ❌ Wave 0 |
| REQ-004 | `models.json` rows carry `health` for every row, unknown when unmatched | integration | `uv run pytest tests/test_render_issue.py -k health -x` | ❌ Wave 0 |
| REQ-004 | `--explain` table has a Health column; unknown renders distinct from operational | integration | `uv run pytest tests/test_formatters.py -k health_table -x` | ❌ Wave 0 |
| REQ-005 | Reason matrix: outage/degraded/unknown × each flag; unknown passes both | unit | `uv run pytest tests/test_engine.py -k health_gate -x` | ❌ Wave 0 |
| REQ-005 | Both filter paths agree: pick changes and `excluded[].reasons` name the flag | integration | `uv run pytest tests/test_cli.py -k exclude_health -x` | ❌ Wave 0 |
| REQ-005 | Free pool shares the gate; `--prefer` cannot bypass (and warns with the health reason) | unit | `uv run pytest tests/test_engine.py -k health_free -x` | ❌ Wave 0 |
| REQ-005 | Status unavailable + both flags ⇒ selection identical to no flags (never empty) | integration | `uv run pytest tests/test_cli.py -k status_unavailable_selection -x` | ❌ Wave 0 |
| Both | Pareto invariant: health permuted/removed ⇒ identical tiers, BPE, rank, paid picks; `speed_tps` unchanged | regression | `uv run pytest tests/test_engine.py -k health_non_scoring -x` | ❌ Wave 0 |
| Both | `diff` ignores health-only changes | integration | `uv run pytest tests/test_diff.py -k health -x` | ❌ Wave 0 |
| Both | Baseline golden `SETTINGS_KEYS` updated | regression | `uv run pytest tests/test_baseline_golden.py -x` | ✅ (update) |
| Both | Live: status feed reachable, JSON content type, structural keys only | live | `OCGO_LIVE=1 uv run pytest tests/live -m live -k status` | ❌ Wave 0 (opt-in) |

### Sampling Rate
- **Per task commit:** the targeted file(s) for that task (`-x -q`).
- **Per wave merge:** `uv run pytest -q` and `uv run ruff check`.
- **Phase gate:** full suite green plus `uv run ruff format --check` before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/fixtures/status.json` (synthetic, trimmed): go/payg/free components, a `base` variant, degraded + outage entries, malformed speed, unknown enum, 56-bucket history with per-model states.
- [ ] `tests/conftest.py::patched_sources` status stub (default unavailable) so no offline test hits the network.
- [ ] `tests/factories.py` helper(s) for a `StatusSnapshot`/health entry.
- [ ] All ❌ test files above (`test_ingest`, `test_engine`, `test_formatters`, `test_render_issue`, `test_cli`, `test_diff`, `test_baseline_golden`, `tests/live/test_contract`).
- [ ] Docs: `docs/reference/cli.md`, `docs/reference/outputs.md`.

## Security Domain

> `security_enforcement` is not disabled in `.planning/config.json`, so this section applies.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Status endpoint is unauthenticated; no credentials sent. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | no | No access-control decisions. |
| V5 Input Validation | yes | Two-layer tolerant parsing, strict content type, type guards (`isinstance(str)`, `type is bool`, `is_number`), bounded loops, pydantic on normalized values only. |
| V6 Cryptography | no | No crypto; never hand-roll. |

### Known Threat Patterns for this stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Malformed/hostile upstream JSON (wrong types, huge lists, nested junk) | Tampering / DoS | dict/list guards, linear bounded iteration, ignore history/incidents bodies, 10 s timeout |
| Credential leakage to the public status host | Information Disclosure | No headers on the request; error strings carry type + status code only; header-absence test |
| HTML error page parsed as data | Spoofing | Strict `application/json` content type + `raise_for_status` + `isinstance(dict)` |
| Unknown enum coerced to operational | Repudiation | Verbatim passthrough; unknown string never equals `operational` |
| Health data influencing ranking | Tampering | Separate object; Pareto reads only AA fields; invariant test |
| Stale health presented as live | Repudiation | `fetched_at` + upstream `stale` + `status_source` published; snapshot-baked provenance documented |

## Project Constraints (from CONTRIBUTING.md)

No `AGENTS.md` exists at the repo root or under `.opencode/`/`.agents/` (checked); the applicable project directives come from `CONTRIBUTING.md`:

- Run `uv run pytest`, `uv run ruff check` and `uv run ruff format --check` before a PR `[CITED: CONTRIBUTING.md:42-44]`.
- Live data enters tests only as a renamed fixture; other fixtures are synthetic and no raw catalogues/docs/benchmark snapshots are committed `[CITED: CONTRIBUTING.md:17-20]` — the status fixture must be synthetic/trimmed, never the raw 91 KB payload.
- Live tests assert structural invariants only and are skipped unless `OCGO_LIVE=1` `[CITED: CONTRIBUTING.md:52-59]`.
- JSON output is a public contract; additive fields are safe, removals need sign-off `[CITED: CONTRIBUTING.md:13-16]`.
- Conventional commit types `[CITED: CONTRIBUTING.md:233-235]`.

## Sources

### Primary (HIGH confidence)
- Live probe 2026-12-19: `GET https://status.opencode.ai/api/status` → 200 `application/json; charset=utf-8`, 91,374 bytes, `cache-control: public, max-age=15, stale-while-revalidate=30`; top-level/component/breakdown/history shapes as quoted in Pattern 2; `GET https://opencode.ai/inference/go/v1/models` → 38 catalogue models, all 7 current `go` breakdown ids present by exact id.
- Repository source files opened this session: `ingest/models.py`, `ingest/http.py`, `ingest/snapshot.py`, `ingest/models_dev.py`, `engine/criteria.py`, `engine/tiers.py`, `engine/pareto.py`, `engine/pricing.py`, `engine/diff.py`, `formatters/select.py`, `formatters/table.py`, `formatters/rank.py`, `formatters/markdown.py`, `numbers.py`, `timestamps.py`, `cli.py`, `cli_parser.py`, `scripts/optimizer_issue/common.py`, `scripts/refresh_test_fixtures.py`, `tests/conftest.py`, `tests/factories.py`, `tests/test_baseline_golden.py`, `tests/test_matching_provenance.py`, `tests/live/test_contract.py`, `tests/fixtures/live_snapshot.json`.
- Local execution: pydantic private-attr survival across `model_copy`/`model_copy(update)`/`deepcopy`; `uv run pytest -q` baseline (452 passed, 13 skipped).

### Secondary (MEDIUM confidence)
- `.planning/research/SUMMARY.md`, `STACK.md`, `FEATURES.md`, `ARCHITECTURE.md`, `PITFALLS.md` — prior live-verified research (2026-12-14), re-confirmed where re-probed today.
- `.planning/phases/02-capabilities-end-to-end/02-RESEARCH.md`, `02-PATTERNS.md`, `02-03-SUMMARY.md`, `02-04-SUMMARY.md` — Phase 2 precedent for tri-state projection, both filter paths, table columns, golden updates.
- `.planning/phases/03-status-health-end-to-end/03-CONTEXT.md` / `03-DISCUSSION-LOG.md`; `.planning/ROADMAP.md:76-86`; `.planning/REQUIREMENTS.md:22-25`.

### Tertiary (LOW confidence)
- Window-count semantics and scope-label values (A2/A3) — inferred from the field names and the available upstream data; no upstream documentation states them.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new deps, all layers already in the repo.
- Architecture: HIGH — every seam read in source; storage and fetch policy locked by CONTEXT.
- Pitfalls: HIGH for the in-repo/test-suite traps; MEDIUM for the derived window counts (A2) and ttft unit inference (A1).

**Research date:** 2026-12-19
**Valid until:** ~2027-01-18 (30 days) for the parser design; the upstream feed shape should be re-probed each phase (rotation is weekly).
