# Phase 3: Status / Health End-to-End - Pattern Map

**Mapped:** 2026-12-19
**Files analyzed:** 16 (12 existing to modify, 4 new primary artifacts) + test/doc surfaces
**Analogs found:** 16 / 16 (all have at least a role-match; 4 are in-place extensions of the same file)

> One new module (`ingest/status.py`) and one new private-attr projection. Every other change is an additive clause inside a seam that already exists. Copy the excerpts below rather than inventing a new shape.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/opencode_go_model_optimizer/ingest/status.py` (NEW) | service (ingest) | request-response → transform | `ingest/models_dev.py` + `ingest/http.py` | role-match |
| `src/opencode_go_model_optimizer/ingest/models.py` (MOD) | model | transform / serialization | its own `SnapshotMetadata` + `NormalizedModel` private attrs | exact (in-place) |
| `src/opencode_go_model_optimizer/ingest/snapshot.py` (MOD) | service (orchestrator) | batch / fan-out + merge | its own `_fetch_and_build` ThreadPool block, `_SOURCE_LABELS`, `create_snapshot` | exact (in-place) |
| `src/opencode_go_model_optimizer/engine/criteria.py` (MOD) | engine (predicate) | request-response | `capability_reasons` + `_CAPABILITY_GATES` | exact (in-place) |
| `src/opencode_go_model_optimizer/engine/tiers.py` (MOD) | engine | batch filter | `_apply_filters` clause; `_rank_paid_tiers` gate error | exact (in-place) |
| `src/opencode_go_model_optimizer/formatters/select.py` (MOD) | formatter | transform | `explain_tiers` + `settings_payload` + `_select_table_headers/_row` | exact (in-place) |
| `src/opencode_go_model_optimizer/formatters/table.py` (MOD) | formatter utility | transform | `format_capability` | exact (in-place) |
| `src/opencode_go_model_optimizer/cli_parser.py` (MOD) | config (CLI) | request-response | `filt.add_argument("--require-zdr", action="store_true", ...)` | exact (in-place) |
| `src/opencode_go_model_optimizer/cli.py` (MOD) | controller | request-response orchestration | `_criteria_from_args`, `_preferred_issues`, `_snapshot_block`, `_prepare_selection_context` | exact (in-place) |
| `scripts/optimizer_issue/common.py` (MOD) | script (projection) | transform | `_capability_row` + `build_models_rows` | exact (in-place) |
| `scripts/refresh_test_fixtures.py` (MOD) | script (maintenance) | transform | `metadata["sources"] = {}` block | exact (in-place) |
| `tests/conftest.py` (MOD) | test infra | fan-out stub | `patched_sources` | exact (in-place) |
| `tests/factories.py` (MOD) | test infra | builder | `make_model` / `make_snapshot` | exact (in-place) |
| `tests/fixtures/status.json` (NEW) | test fixture | static data | `tests/fixtures/live_snapshot.json` (shape only) | partial |
| `tests/test_*.py`, `tests/live/test_contract.py` (NEW/EXTEND) | test | assertion | neighbouring tests in each file | exact (extend) |
| `docs/reference/cli.md`, `docs/reference/outputs.md` (MOD) | doc | narrative | existing reference pages | exact (extend) |

## Pattern Assignments

### `ingest/status.py` (service, request-response → transform)

**Analog:** `ingest/models_dev.py` (best-effort fetch + tolerant parse) and `ingest/http.py` (shared client).

**Imports pattern** (`ingest/models_dev.py:1-10`):
```python
from typing import Any

import httpx

from opencode_go_model_optimizer.ingest.http import get_json
from opencode_go_model_optimizer.numbers import positive_int
```
For status, import `client_scope` (not `get_json`) from `ingest.http`, `is_number` from `numbers`, `now_iso` from `timestamps`.

**Best-effort fetch pattern** (`ingest/models_dev.py:92-100`) — copy the shape, but return `None` (absence is meaningful) and append a short reason to `errors`:
```python
def fetch_models_dev(
    client: httpx.Client | None = None,
    url: str = MODELS_DEV_URL,
) -> dict[str, dict[str, Any]]:
    """Fetch models.dev metadata, returning {} on any network or payload error."""
    try:
        return parse_models_dev(get_json(client, url))
    except httpx.HTTPError, ValueError:
        return {}
```
`fetch_status(client=None, errors=None) -> StatusSnapshot | None` must catch `httpx.HTTPError, ValueError` and return `None`. Never raise.

**HTTP access pattern** (`ingest/http.py:28-51`) — do NOT call `get_json` directly: it does not check content type. Reuse `client_scope` and add a local `_get_status_json`:
```python
@contextmanager
def client_scope(client: httpx.Client | None) -> Iterator[httpx.Client]:
    """Yield the given client, or a new default client that is closed on exit."""
    if client is not None:
        yield client
        return
    with httpx.Client(timeout=10.0, headers={"User-Agent": USER_AGENT}) as owned:
        yield owned
```
```python
with client_scope(client) as http:
    response = http.get(url)          # no headers= argument, ever
    response.raise_for_status()
    ctype = response.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype != "application/json":
        raise ValueError(f"unexpected content type {ctype or 'none'!r}")
    return response.json()
```

**Tolerant parse pattern** (`ingest/models_dev.py:65-89`): guard at the wire boundary, never a bare upstream `Literal`. First `isinstance(data, dict)`, then per-entry `isinstance(entry, dict)`, first id wins on duplicates (`_register` convention at `models_dev.py:58-62`):
```python
def _register(result: dict[str, dict[str, Any]], key: str, metadata: dict[str, Any]) -> None:
    """Register metadata under its normalized key without overwriting earlier entries."""
    normalized = norm_name(key)
    if normalized and normalized not in result:
        result[normalized] = metadata
```

**Tri-state numeric guard** (`numbers.py:27-29`) for `speed.ttft` / `speed.tps` (reject bool, reject <= 0):
```python
def is_number(value: Any) -> TypeGuard[int | float]:
    """Return True when ``value`` is an int or float (excluding bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)
```

**Timestamp helper** (`timestamps.py:33-35`): `now_iso()` for `fetched_at`; for epoch-ms use `datetime.fromtimestamp(v / 1000, tz=UTC)` behind an int-type + range guard (never `dateutil`).

**Core pattern to write:** `STATUS_URL`, `StatusSnapshot`, `ModelHealth` (or import it from `ingest.models`), `_go_breakdown`, `_state`, `_positive`, `_epoch_ms_iso`, `window_counts`, `parse_status`, `fetch_status`. Match only `service == "go"` breakdown entries by exact id; absent → `"unknown"`; pass upstream state through verbatim. Never read `incidents[]` for current state.

**Error handling:** errors carry type + HTTP status only, never headers or bodies (`fetch-log.txt` is public).

---

### `ingest/models.py` (model, transform/serialization)

**Analog:** the same file's existing metadata and private-attr fields.

**Metadata pattern** (`ingest/models.py:256-269`) — extend `SnapshotMetadata` with defaulted fields only:
```python
class SnapshotMetadata(BaseModel):
    """Metadata describing a snapshot capture."""

    source_catalogue: str = ""
    source_docs: str = ""
    catalogue_count: int = 0
    benchmark_source: str = "none"  # "aa_live", "aa_cache", "aa_stale", or "none"
    benchmark_error: str | None = None
    # True when the benchmark failure was transient (rate limit/cooldown, 5xx, network).
    benchmark_error_transient: bool = False
    benchmark_stats: dict[str, Any] | None = None
    # Provenance per fetched source (catalogue, docs, models_dev): url, status, fetched_at,
    # sha256 and bytes of the raw body. Digests only; bodies are never stored.
    sources: dict[str, dict[str, Any]] = Field(default_factory=dict)
```
Add `health: dict[str, ModelHealth] = Field(default_factory=dict)`, `status_source: str = "unknown"`, `status_fetched_at: str | None = None`, `status_stale: bool | None = None`. `ModelHealth` is a plain `BaseModel` with all-default fields (`state="unknown"`, `scope="unknown"`, numeric `| None`).

**Run-scoped private attr pattern** (`ingest/models.py:126-148`) — copy exactly for `_health`:
```python
    # Active plan's request estimate, set by ``apply_plan`` (not serialized).
    _request_estimate: RequestEstimate | None = PrivateAttr(default=None)

    # Effective multiplier applied to ``cost`` for this run (not serialized).
    _price_multiplier: float | None = PrivateAttr(default=None)

    @property
    def request_estimate(self) -> RequestEstimate | None:
        """Request estimate for the plan last applied with ``apply_plan``, if available."""
        return self._request_estimate

    @request_estimate.setter
    def request_estimate(self, value: RequestEstimate | None) -> None:
        self._request_estimate = value
```
Add `_health: ModelHealth | None = PrivateAttr(default=None)` plus a `health` property/setter. Do NOT add health to serialized model fields (it would bloat every snapshot and violate the locked storage decision).

**Validation note:** `_validate_snapshot_payload` only enumerates `NormalizedModel.model_fields` (`ingest/snapshot.py:338-349`), so metadata additions need no `optional` set change.

---

### `ingest/snapshot.py` (service/orchestrator, batch fan-out + merge)

**Analog:** the same file.

**Source label registration** (`ingest/snapshot.py:406-411`) — add `STATUS_URL: "status"`:
```python
_SOURCE_LABELS: dict[str, str] = {
    DEFAULT_MODELS_HTTP_URL: "catalogue",
    DOCS_URL: "docs",
    MODELS_DEV_URL: "models_dev",
    CONSOLE_PAGE_URL: "console",
}
```

**ThreadPool fan-out block** (`ingest/snapshot.py:486-509`) — submit and consume in the same block:
```python
    with concurrent.futures.ThreadPoolExecutor() as executor:
        fut_cat = executor.submit(fetch_catalogue, client=active_client)
        fut_docs = executor.submit(fetch_docs_mdx, client=active_client)
        fut_models_dev = executor.submit(fetch_models_dev, client=active_client)
        fut_console = executor.submit(
            fetch_console_profiles, client=active_client, errors=console_errors
        )
        ...
        models = fut_cat.result()
        docs_text = fut_docs.result()
        models_dev_metadata = fut_models_dev.result()
        console_profiles = fut_console.result()
```
Add `status_errors: list[str] = []`, `fut_status = executor.submit(fetch_status, client=active_client, errors=status_errors)`, and `status = fut_status.result()` in the consume block. After the block, append a warning when `status is None`; never raise (contrast the console path at `snapshot.py:514-519`, which deliberately raises).

**Metadata build** (`ingest/snapshot.py:297-306`) — extend `SnapshotMetadata(...)` in `create_snapshot` with `health=dict(status.health) if status else {}`, `status_source=...`, `status_fetched_at=...`, `status_stale=...`; add `status` / `status_source` kwargs beside `sources` (`snapshot.py:258-273`).

---

### `engine/criteria.py` (engine predicate, request-response)

**Analog:** `capability_reasons` and `_CAPABILITY_GATES`.

**Criteria fields** (`engine/criteria.py:28-36`): add `exclude_outage: bool = False` / `exclude_degraded: bool = False` beside `require_zdr`/`require_vision`.

**Gate table + reason helper** (`engine/criteria.py:83-101`):
```python
_CAPABILITY_GATES: tuple[tuple[str, str, str], ...] = (
    ("vision", "require_vision", "vision capability not proven (--require-vision)"),
    ("tool_calling", "require_tools", "tool_calling capability not proven (--require-tools)"),
    ("reasoning", "require_reasoning", "reasoning capability not proven (--require-reasoning)"),
)


def capability_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Named reasons for each required capability this model does not prove."""
    return [
        reason
        for field, flag, reason in _CAPABILITY_GATES
        if getattr(c, flag) and getattr(m, field) is not True
    ]
```
Mirror it as `_HEALTH_GATES` + `health_reasons(m, c)` returning `f"health state {state} (--{flag.replace('_', '-')})"`. Unknown (no health / `state == "unknown"`) returns `[]` (fail-open).

**Exclusion ordering** (`engine/criteria.py:109-124`) — append health after capabilities and before the free early return:
```python
def exclusion_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Why a model cannot take a paid or free tier slot, with the drop reason first."""
    kind, reason = classify_catalog_model(m, c.plan)
    if kind == "dropped":
        return [reason]
    privacy = privacy_reason(m, c)
    if privacy is not None:
        return [privacy]
    capabilities = capability_reasons(m, c)
    if capabilities:
        return capabilities
    if kind == "free":
        return []
    return (
        [] if has_benchmark_data(m) else ["no Artificial Analysis benchmark for Pareto paid tiers"]
    )
```
Insert `health = health_reasons(m, c); if health: return health` after capabilities and before `if kind == "free":`.

---

### `engine/tiers.py` (engine, batch filter)

**Analog:** `_apply_filters` and the `_rank_paid_tiers` gate error.

**Filter clause** (`engine/tiers.py:62-81`) — add `and not health_reasons(m, c)` after the capability clause (pre-Pareto):
```python
    return [
        m
        for m in models
        if catalogue_eligibility_reason(m, plan=c.plan) is None
        and (not skips or not matches_any_id(m, skips))
        and passes_privacy(m, c)
        and not capability_reasons(m, c)
        and (min_ctx <= 0 or m.limit.context >= min_ctx)
        and (min_out <= 0 or m.limit.output >= min_out)
        and (max_cost is None or m.is_zero_cost or m.cost.output <= max_cost)
        and (max_burn is None or compute_burn_pct(m) <= max_burn)
    ]
```

**Gate-error honesty** (`engine/tiers.py:186-202`) — generalize the `CapabilityGateError` message/condition to name active health flags too when `not evaluated`:
```python
    benchmarked = filter_benchmarked_models(evaluated, c.skip_models)
    if not benchmarked:
        gates = active_capability_gates(c)
        if gates and not evaluated:
            # Every model was filtered out (a capability gate cannot be blamed on AA).
            raise CapabilityGateError(
                "no models remain after filtering "
                f"(active capability gates: {', '.join(gates)}); no tier can be ranked"
            )
        raise BenchmarksUnavailableError(...)
```
Do not change Pareto math; `_apply_filters` is the only place health may gate.

---

### `formatters/select.py` (formatter, transform)

**Analog:** `explain_tiers`, `settings_payload`, `_select_table_headers/_row`.

**Explanation projection** (`formatters/select.py:163-215`) — add `"health": <object>` to both the selected branch (after capabilities) and the empty-tier `else` branch. Build explicitly, never from an `exclude_none` dump:
```python
            explanations[tier] = {
                "model_id": full_id,
                ...
                "vision": m.vision,
                "tool_calling": m.tool_calling,
                "reasoning": m.reasoning,
                "structured_output": m.structured_output,
            }
            ...
        else:
            explanations[tier] = {
                "model_id": full_id or "None",
                "name": "",
                "max_output": None,
                "vision": None,
                "tool_calling": None,
                "reasoning": None,
                "structured_output": None,
            }
```
Add a keyword `health_fetched_at: str | None = None` so unknown entries still carry snapshot provenance.

**Settings projection** (`formatters/select.py:122-144`) — add flat `"exclude_outage"` / `"exclude_degraded"` beside the existing booleans:
```python
        "require_zdr": criteria.require_zdr,
        "require_vision": criteria.require_vision,
        "require_tools": criteria.require_tools,
        "require_reasoning": criteria.require_reasoning,
```

**Table headers/row** (`formatters/select.py:378-428`) — add `"Health"` after `"Reasoning"` (before `"Price x"`) and a cell via `format_health(m)`:
```python
    if explain:
        headers.extend(["IQ", "BPE", "Burn %", "Turn Cost", "Vision", "Tools", "Reasoning"])
        if show_mult:
            headers.append("Price x")
```
```python
                format_capability(m.vision),
                format_capability(m.tool_calling),
                format_capability(m.reasoning),
```

---

### `formatters/table.py` (formatter utility, transform)

**Analog:** `format_capability` (`formatters/table.py:29-33`):
```python
def format_capability(value: bool | None) -> str:
    """Render a tri-state capability as yes / no / ? (unknown is never 'no')."""
    if value is None:
        return "?"
    return "yes" if value else "no"
```
Add `format_health(m: NormalizedModel) -> str`: `?` when `m.health is None` or `state == "unknown"`, otherwise the verbatim state (optionally abbreviated). Unknown must render visibly distinct from `operational`. `render_table` (`table.py:86-112`) already pads short rows, so no renderer change is needed.

---

### `cli_parser.py` (config, request-response)

**Analog:** the shared `filt` parent (`cli_parser.py:176-257`), used by both `select` and `rank` (`cli_parser.py:285,328`).

Add two `store_true` arguments near `--require-reasoning`:
```python
    filt.add_argument(
        "--require-zdr",
        action="store_true",
        help="Only allow zero-data-retention models (unknown fails)",
    )
```
```python
    filt.add_argument(
        "--exclude-outage",
        action="store_true",
        help="Exclude models whose health state is outage (unknown health passes)",
    )
    filt.add_argument(
        "--exclude-degraded",
        action="store_true",
        help="Exclude models whose health state is degraded or outage (unknown health passes)",
    )
```

---

### `cli.py` (controller, request-response orchestration)

**Analog:** `_criteria_from_args`, `_preferred_issues`, `_snapshot_block`, `_prepare_selection_context`.

**Criteria wiring** (`cli.py:274-296`) — add `exclude_outage=args.exclude_outage` / `exclude_degraded=args.exclude_degraded` beside the capability flags:
```python
        require_zdr=args.require_zdr,
        require_vision=args.require_vision,
        require_tools=args.require_tools,
        require_reasoning=args.require_reasoning,
```

**Prefer reason precedence** (`cli.py:299-326`) — extend after capability:
```python
    privacy_excluded = {
        ref for m in models if not passes_privacy(m, criteria) for ref in (m.id, m.full_id)
    }
    capability_excluded = {
        ref for m in models if capability_reasons(m, criteria) for ref in (m.id, m.full_id)
    }
    issues: list[tuple[str, str, str]] = []
    for tier, model_id in criteria.preferred_tiers.items():
        if model_id not in candidate_ids:
            if model_id in privacy_excluded:
                reason = "excluded by privacy filters"
            elif model_id in capability_excluded:
                reason = "excluded by capability filters"
            else:
                reason = "not found"
            issues.append((tier, model_id, reason))
```
Add a `health_excluded` set after capability, with reason `"excluded by health filters"`.

**Snapshot block** (`cli.py:348-360`) — add `status_source`, `status_fetched_at`, `status_stale` to `snapshot_info` (inside `snapshot{}`, not a fourth provenance key):
```python
    snapshot_info: dict[str, Any] = {
        "source": loaded.source,
        "benchmark_source": snap.metadata.benchmark_source,
    }
```

**Run-scoped attach** (`cli.py:554-563`, `566-605`) — after `models = plan_models(snap.models, plan)` call `attach_health(models, snap.metadata)`. This mirrors `apply_plan` setting `_request_estimate` (`ingest/snapshot.py:74-80`) and `apply_price_basis` setting `_price_multiplier`.
```python
    models = plan_models(snap.models, plan)
    criteria = replace(_criteria_from_args(args), plan=plan)
    return loaded, models, plan, criteria
```

---

### `scripts/optimizer_issue/common.py` (script projection, transform)

**Analog:** `_capability_row` + `build_models_rows`.

**Per-row projection** (`common.py:517-542`) — copy the "always emit every key, first non-None wins" idea:
```python
_CAPABILITY_KEYS = ("vision", "tool_calling", "reasoning", "structured_output")


def _capability_row(*sources: dict[str, Any]) -> dict[str, Any]:
    """Project capability keys across ordered sources, always emitting every key.
    ...
    """
    row: dict[str, Any] = {
        key: next((s.get(key) for s in sources if s.get(key) is not None), None)
        for key in _CAPABILITY_KEYS
    }
    ...
```

**Row assembly** (`common.py:571-625`) — health must come from snapshot metadata, not the whole-row choice (`aa = rank_row or snap_row or ex`, line 604, drops nulls):
```python
        snap_row = snapshot_by_id.get(model_id) or {}
        aa = rank_row or snap_row or ex
```
Add `row["health"] = _health_row(bare_id, snapshot_payload.get("metadata") or {})` for every row, unknown when absent. Derive `bare_id` from the row id or by stripping the `opencode-go/` prefix (`_model_id`, `common.py:503-508`).

---

### `scripts/refresh_test_fixtures.py` (script maintenance, transform)

**Analog:** (`refresh_test_fixtures.py:148-150`) clears live-specific provenance when regenerating the fixture:
```python
    metadata = renamed.get("metadata") or {}
    metadata["sources"] = {}
    renamed["metadata"] = metadata
    return renamed
```
In the same block, clear `metadata["health"]` and reset/rename `status_*` (or rename map keys through `RENAMES` and drop unknown ids) so health keys cannot dangle after id renaming.

---

### `tests/conftest.py` (test infra)

**Analog:** `patched_sources` (`tests/conftest.py:72-118`).

Add a `status` parameter and patch `opencode_go_model_optimizer.ingest.snapshot.fetch_status` (default `None` ⇒ unavailable) beside the existing patches:
```python
    with (
        patch(
            "opencode_go_model_optimizer.ingest.snapshot.fetch_catalogue",
            return_value=models,
        ),
        patch("opencode_go_model_optimizer.ingest.snapshot.fetch_docs_mdx", return_value=docs),
        patch(
            "opencode_go_model_optimizer.ingest.snapshot.fetch_models_dev",
            return_value={} if models_dev is None else models_dev,
        ),
        aa_patch,
        env_patch,
    ):
        yield
```
Without this stub, every offline test that calls `fetch_and_build_snapshot` makes a real network request (Pitfall 7).

---

### `tests/factories.py` (test infra)

**Analog:** `make_model` / `make_snapshot` (`tests/factories.py:21-70`).

Add a `make_health(**overrides)` (and optionally `make_status_snapshot(...)`) builder with all-default fields, matching the existing keyword-override style:
```python
def make_snapshot(
    models: Iterable[NormalizedModel] = (),
    *,
    plan: str = "go",
    fetched_at: str = "2026-01-01T00:00:00Z",
    metadata: SnapshotMetadata | None = None,
    **overrides: Any,
) -> Snapshot:
    """Build a Snapshot; any field (including ``schema_version``) can be overridden."""
```

---

### `tests/fixtures/status.json` (test fixture, static data)

**Analog:** `tests/fixtures/live_snapshot.json` for shape only (partial match). The research requires a **synthetic, trimmed** payload (never the raw 91 KB body): go/payg/free components, one `base` variant, degraded + outage entries, malformed speed, an unknown enum, and a 56-bucket history with per-model states. Per CONTRIBUTING, committed fixtures are synthetic/renamed only.

---

### Test suites (NEW/EXTEND)

Extend the nearest existing file; do not create a new suite per requirement.

| Surface | Analog | What to assert |
|---------|--------|----------------|
| `tests/test_ingest.py -k status` | existing ingest tests | go-only, exact id, state passthrough, unknown on absence/junk, `base` ignored, speed guarded, window counts |
| `tests/test_ingest.py -k status_unavailable` | `mock_http_client` degradation tests | 404/HTML, 5xx, timeout, wrong content type, invalid JSON ⇒ `status_source == "unavailable"`, snapshot succeeds |
| `tests/test_ingest.py -k status_no_credentials` | header-inspection tests | no `x-api-key`/`authorization` on the status request |
| `tests/test_engine.py -k health_gate` / `health_free` / `health_non_scoring` | engine gate tests | reason matrix × flags; free pool shares gate; prefer cannot bypass; Pareto/BPE/tiers/`speed_tps` unchanged under permutation |
| `tests/test_formatters.py -k health` / `health_table` | select/table formatter tests | all seven keys per tier incl. empty tier; Health column; unknown distinct from operational |
| `tests/test_render_issue.py -k health` | models.json tests | `health` on every row, unknown when unmatched |
| `tests/test_cli.py -k exclude_health` / `status_unavailable_selection` | CLI integration | both paths agree; unavailable status + flags ⇒ identical selection |
| `tests/test_diff.py -k health` | diff tests | health-only change ⇒ `has_changes() == False` |
| `tests/test_baseline_golden.py` | `SETTINGS_KEYS` (`test_baseline_golden.py:53-73`) | add `exclude_degraded`, `exclude_outage` |
| `tests/test_matching_provenance.py` | exact source set (`test_matching_provenance.py:157-158`) | `{"catalogue", "docs", "models_dev"}` becomes `{..., "status"}` |
| `tests/live/test_contract.py` | live structural probes | `OCGO_LIVE=1`; status feed 200, JSON content type, `components` is a list; warn (not fail) on empty go ∩ catalogue |

**Golden key-set excerpt** (`tests/test_baseline_golden.py:53-73`):
```python
SETTINGS_KEYS = {
    "allow_free_training",
    "allow_global_region",
    "allow_paid_training",
    "at",
    ...
    "require_zdr",
    "skip",
    "top_n",
    "weights",
}
```
**Provenance assertion** (`tests/test_matching_provenance.py:157-158`):
```python
    sources = snap.metadata.sources
    assert set(sources) == {"catalogue", "docs", "models_dev"}
```

## Shared Patterns

### Fail-open-but-labelled health gate
**Source:** `engine/criteria.py` (`_CAPABILITY_GATES` / `capability_reasons`, lines 83-101)
**Apply to:** `engine/criteria.py`, `engine/tiers.py`, `cli.py`
- Unknown (`m.health is None` or `state == "unknown"`) ⇒ no reason ⇒ passes both filters.
- Only known-bad states (`outage`; `degraded`+`outage`) are excluded.
- One helper (`health_reasons`) is consumed by **both** paths: `_apply_filters` and `exclusion_reasons`. Never gate only one.
- Gate before the free-tier early return and before Pareto.

### Additive metadata with defaults
**Source:** `ingest/models.py:256-269`
**Apply to:** `ingest/models.py`, `ingest/snapshot.py`
- Every new `SnapshotMetadata` field has a default; `SNAPSHOT_SCHEMA_VERSION` stays 4; no `optional` set change; no migration.

### Run-scoped private attribute
**Source:** `ingest/models.py:126-148`
**Apply to:** `ingest/models.py` (`_health`), `cli.py` (`attach_health`)
- Set after `plan_models`; survives `model_copy`/`deepcopy` (verified by research).

### Best-effort ingest, never snapshot-breaking
**Source:** `ingest/models_dev.py:92-100`
**Apply to:** `ingest/status.py`, `ingest/snapshot.py`
- Catch `httpx.HTTPError, ValueError`; return `None`; append a short warning; exit codes 1/4 unchanged. Contrast the console scrape, which raises on purpose (`ingest/snapshot.py:514-519`).

### Explicit projection (never a null-dropping dump)
**Source:** `formatters/rank.py:84` drops `None`; `scripts/optimizer_issue/common.py:604` whole-row choice drops nulls.
**Apply to:** `formatters/select.py`, `scripts/optimizer_issue/common.py`
- Build health objects key-by-key, always emitting all seven keys.

### Wire-boundary guards
**Source:** `numbers.py:27-29` (`is_number`), `ingest/models_dev.py:16-20` (`_tri_state_bool`).
**Apply to:** `ingest/status.py`
- `isinstance(v, str)` for state, `type(v) is bool` for `stale`, `is_number(v)` for speed, int-type + range guard for epoch-ms. Never a bare upstream `Literal` or pydantic `bool`.

## No Analog Found

Files/behaviours with no close match (planner should use 03-RESEARCH.md code examples instead):

| Item | Role | Data Flow | Reason |
|------|------|-----------|--------|
| 7-day window-count derivation (`window_counts`) | pure function | batch | No existing history-aggregation code; the `history[].models.go[id]` semantics are new (research Assumption A2) |
| Exact-id `go`-breakdown resolver (`_go_breakdown`) | pure function | transform | No existing status/component resolver; the closest is `_register`'s first-wins convention |
| Content-type-strict JSON GET (`_get_status_json`) | utility | request-response | `get_json` does not check content type; no existing strict-content-type helper |

## Metadata

**Analog search scope:** `src/opencode_go_model_optimizer/{ingest,engine,formatters}`, `src/opencode_go_model_optimizer/{cli.py,cli_parser.py,numbers.py,timestamps.py}`, `scripts/`, `tests/`.
**Files scanned:** 12 primary source files read this session (models_dev, http, models, snapshot, criteria, tiers, select, table, cli_parser, cli, common, refresh_test_fixtures) + conftest, factories, test_matching_provenance, test_baseline_golden.
**Tracked-source gate:** every analog path listed is git-tracked repository source; no `.gsd/` mirror paths were used.
**Pattern extraction date:** 2026-12-19
