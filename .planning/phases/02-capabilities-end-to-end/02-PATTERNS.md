# Phase 2: Capabilities End-to-End - Pattern Map

**Mapped:** 2026-12-18
**Files analyzed:** 22 (12 source, 8 test, 2 docs)
**Analogs found:** 22 / 22 (every file is an extension of an existing tracked file; no greenfield module)

> Every path below is git-tracked source. No `.gsd/` install mirrors exist in this repo and none are referenced.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/opencode_go_model_optimizer/ingest/models.py` | model / data contract | transform (serialize) | itself — `Privacy` + flat AA fields | exact (same file) |
| `src/opencode_go_model_optimizer/ingest/catalogue.py` | ingestor | transform | itself — `_extract_go_privacy`, `model_from_dict` | exact (same file) |
| `src/opencode_go_model_optimizer/ingest/models_dev.py` | ingestor | transform | itself — `_extract_metadata`, `parse_models_dev` | exact (same file) |
| `src/opencode_go_model_optimizer/ingest/snapshot.py` | service (merge + validation) | CRUD (merge/validate persisted payload) | itself — `_merge_privacy`, `_validate_snapshot_payload` | exact (same file) |
| `src/opencode_go_model_optimizer/engine/criteria.py` | engine rule | request-response (evaluate model → reasons) | itself — `privacy_reason`, `exclusion_reasons` | exact (same file) |
| `src/opencode_go_model_optimizer/engine/tiers.py` | engine service | batch (filter pool) | itself — `_apply_filters` | exact (same file) |
| `src/opencode_go_model_optimizer/engine/diff.py` | engine service | transform (compare fields) | itself — `CAPABILITY_FIELDS` / `_capabilities` | exact (same file) |
| `src/opencode_go_model_optimizer/formatters/select.py` | formatter / projection | transform → JSON | itself — `settings_payload`, `explain_tiers`, table row builders | exact (same file) |
| `src/opencode_go_model_optimizer/formatters/table.py` | formatter utility | transform (cell text) | itself — `_privacy_cell`, `render_table` | exact (same file) |
| `src/opencode_go_model_optimizer/cli_parser.py` | CLI config | request-response (parse argv) | itself — `--require-zdr` on the `filt` parent | exact (same file) |
| `src/opencode_go_model_optimizer/cli.py` | CLI controller | request-response | itself — `_criteria_from_args`, `_preferred_issues` | exact (same file) |
| `scripts/optimizer_issue/common.py` | script / projection | batch → rows | itself — `build_models_rows` | exact (same file) |
| `tests/fixtures/catalogue_http.json` | test fixture | file-I/O | itself (existing payload) | exact (extend) |
| `tests/fixtures/models_dev.json` | test fixture | file-I/O | itself (existing payload) | exact (extend) |
| `tests/factories.py` | test utility | transform | itself — `make_model` | exact (extend) |
| `tests/test_ingest.py` | test | batch | itself — snapshot lifecycle tests | exact (extend) |
| `tests/test_engine.py` | test | batch | itself — criteria/tier tests | exact (extend) |
| `tests/test_formatters.py` | test | batch | itself — explain/table tests | exact (extend) |
| `tests/test_render_issue.py` | test | batch | itself — models.json tests | exact (extend) |
| `tests/test_diff.py` | test | batch | itself | exact (extend) |
| `tests/test_cli.py` | test | batch | itself | exact (extend) |
| `tests/test_baseline_golden.py` | test (regression) | batch | itself — `SETTINGS_KEYS` | exact (update) |
| `docs/reference/cli.md` | docs | — | itself | exact (extend) |
| `docs/reference/outputs.md` | docs | — | itself | exact (extend) |

## Pattern Assignments

### `ingest/models.py` (model, transform)

**Analog:** the same file's existing optional/flat fields.

**Tri-state field pattern** (lines 45-57) — copy the `bool | None` + comment discipline:
```python
class Privacy(BaseModel):
    """Data-handling and region requirements from the Go models API and docs Privacy section."""

    trains_on_data: bool | None = None
    retention_days: int | None = None  # None: "Not ZDR" or unknown
    zdr: bool | None = None  # True only for "0 days"
```

**Flat optional field pattern** (lines 96-107) — new capability fields go beside these, not in a nested model:
```python
    # Artificial Analysis benchmark metrics used by Pareto ranking
    aa_iq: float | None = None
    aa_engineering: float | None = None
    aa_categories: dict[str, float] = Field(default_factory=dict)
    speed_tps: float | None = None
```

**`max_output` single-source** (lines 38-42) — never add a stored `max_output`; alias at format time:
```python
class ModelLimit(BaseModel):
    """Context and output token limits."""

    context: int = 0
    output: int = 0
```

**Do not change** `SNAPSHOT_SCHEMA_VERSION = 4` (line 19).

---

### `ingest/catalogue.py` (ingestor, transform)

**Analog:** `_extract_go_privacy` (lines 95-111) shows the strict bool guard already used upstream:
```python
def _extract_go_privacy(go_raw: Any) -> Privacy | None:
    ...
    training = go_raw.get("training")
    zdr = go_raw.get("zdr")
    limited = go_raw.get("limited_regions")
    return Privacy(
        trains_on_data=training if isinstance(training, bool) else None,
        zdr=zdr if isinstance(zdr, bool) else None,
        limited_regions=limited if isinstance(limited, bool) else False,
    )
```

**Wiring seam** (lines 172-202) — call the new `_extract_capabilities(d)` inside `model_from_dict` and splat the result into `NormalizedModel(...)`:
```python
def model_from_dict(d: dict[str, Any], profiles: RequestProfiles | None = None) -> NormalizedModel:
    """Convert raw catalog dictionary to a NormalizedModel."""
    ...
    return NormalizedModel(
        id=model_id,
        ...
        privacy=_extract_go_privacy(go_raw),
        request_estimates=estimate_requests(model_id, cost, plan_allowances, profiles),
    )
```

**New helpers to add** (from RESEARCH Code Examples): `_supported(raw)` (accepts `bool` or `{"supported": bool}`, returns `None` otherwise), `_image_input(modalities)` (`any(token.strip().lower().startswith("image"))`, `None` when `input` is not a list), `_extract_capabilities(d)` returning the four normalized keys. Use `type(raw) is bool`, not truthiness.

---

### `ingest/models_dev.py` (ingestor, transform)

**Analog:** `_extract_metadata` (lines 16-33) is the single metadata seam; extend it, keep the dict-shape guards:
```python
def _extract_metadata(entry: dict[str, Any]) -> dict[str, Any]:
    """Extract the metadata fields this optimizer can backfill from a models.dev entry."""
    metadata: dict[str, Any] = {}
    release_date = entry.get("release_date")
    if release_date:
        metadata["release_date"] = str(release_date)

    limit = entry.get("limit")
    if isinstance(limit, dict):
        ...
    return metadata
```

**Registration pattern** (lines 43-67) is unchanged: `parse_models_dev` keys by normalized id and name, and `_register` never overwrites. New capability keys ride in the same `metadata` dict. **Never read `entry["attachment"]`.**

---

### `ingest/snapshot.py` (service, merge + validation)

**Analogs:** `merge_catalogue_metadata` (lines 99-139), `_merge_privacy` (lines 142-164), `_validate_snapshot_payload` (lines 309-338).

**Existing backfill idiom to NOT copy for booleans** (lines 115-121):
```python
        if metadata:
            if not m.release_date and metadata.get("release_date"):
                m.release_date = str(metadata["release_date"])
            if m.limit.context == 0 and metadata.get("context"):
                m.limit.context = int(metadata["context"])
            if m.limit.output == 0 and metadata.get("output"):
                m.limit.output = int(metadata["output"])
```

**Merge discipline to copy** (lines 153-157) — `is None` guard, only fill unknown:
```python
    for field in ("trains_on_data", "retention_days", "zdr"):
        if getattr(existing, field) is None:
            value = getattr(docs, field)
            if value is not None:
                data[field] = value
```

**Additive-validation pattern** (lines 313-337) — add all four field names to `optional` in the same change that adds them to `NormalizedModel`:
```python
    version = payload.get("schema_version")
    if version != SNAPSHOT_SCHEMA_VERSION:
        raise ValueError(
            f"snapshot schema v{version}, expected v{SNAPSHOT_SCHEMA_VERSION}; re-run fetch"
        )
    ...
    optional = frozenset({"privacy", "multipliers"})
    model_fields = tuple(NormalizedModel.model_fields)
    for index, model in enumerate(models):
        ...
        missing_model_keys = [
            key for key in model_fields if key not in model and key not in optional
        ]
```

Note `save_snapshot`/cache writes use `model_dump_json(indent=2)` with **no** `exclude_none` (lines 303, 390), so `null` capabilities persist in snapshots.

---

### `engine/criteria.py` (engine rule, request-response)

**Analog:** `SelectionCriteria` (lines 13-38) and `privacy_reason` (lines 52-72).

**Flag field pattern** (line 28) — add `require_vision` / `require_tools` / `require_reasoning` next to:
```python
    require_zdr: bool = False
```

**Fail-closed predicate to mirror** (lines 67-71):
```python
    if (c.require_zdr and p.zdr is not True) or (
        c.max_retention_days is not None
        and (p.retention_days is None or p.retention_days > c.max_retention_days)
    ):
        return "excluded by privacy criteria"
```

**Reason aggregation point** (lines 85-97):
```python
def exclusion_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Why a model cannot take a paid or free tier slot, with the drop reason first."""
    kind, reason = classify_catalog_model(m, c.plan)
    if kind == "dropped":
        return [reason]
    privacy = privacy_reason(m, c)
    if privacy is not None:
        return [privacy]
    if kind == "free":
        return []
    return (
        [] if has_benchmark_data(m) else ["no Artificial Analysis benchmark for Pareto paid tiers"]
    )
```
Add `capability_reasons(m, c)` returning a list; extend `exclusion_reasons` so capability reasons are appended for both free and paid kinds (do not return early before them).

---

### `engine/tiers.py` (engine service, batch filter)

**Analog:** `_apply_filters` (lines 52-70) — one clause covers the paid pool and the free pool:
```python
    return [
        m
        for m in models
        if catalogue_eligibility_reason(m, plan=c.plan) is None
        and (not skips or not matches_any_id(m, skips))
        and passes_privacy(m, c)
        and (min_ctx <= 0 or m.limit.context >= min_ctx)
        and (min_out <= 0 or m.limit.output >= min_out)
        and (max_cost is None or m.is_zero_cost or m.cost.output <= max_cost)
        and (max_burn is None or compute_burn_pct(m) <= max_burn)
    ]
```
Add `and not capability_reasons(m, c)` here. **Why this covers the free pool and `--prefer`:** `_allocate_tiers` passes the already-filtered `evaluated` list to `rank_free_models` (line 244) and `_seed_selection(models, ...)` receives the filtered list via `select_tiers` → `_prepare_models` → `_allocate_tiers` (lines 259-267). Do not add gate logic to `engine/free_tier.py`.

---

### `engine/diff.py` (engine service, transform)

**Analog:** the same file's field-tuple + extractor pattern (lines 16-37, 106-114, 164-172):
```python
CAPABILITY_FIELDS = ("context", "max_output", "aa_iq", "aa_engineering", "speed_tps")
...
def _capabilities(m: NormalizedModel) -> dict[str, Any]:
    """Extract comparable context/output limits and benchmark fields from a model."""
    return {
        "context": m.limit.context,
        "max_output": m.limit.output,
        "aa_iq": m.aa_iq,
        "aa_engineering": m.aa_engineering,
        "speed_tps": m.speed_tps,
    }
```
Append the four capability names to `CAPABILITY_FIELDS` and the four `m.<cap>` values to `_capabilities`. `_diff_fields` (lines 79-87) and the loop (lines 164-172) need no change. `formatters/diff.py` is generic and should not need edits.

---

### `formatters/select.py` (formatter, transform → JSON)

**Analogs:** `settings_payload` (lines 121-140), `explain_tiers` (lines 159-201), table builders (lines 364-411).

**Settings echo** (lines 121-140) — add flat `require_vision` / `require_tools` / `require_reasoning` beside `require_zdr`:
```python
def settings_payload(criteria: SelectionCriteria) -> dict[str, Any]:
    """Serialize the effective selection criteria for provenance in outputs."""
    return {
        "top_n": criteria.top_n,
        ...
        "require_zdr": criteria.require_zdr,
        ...
    }
```

**`explanations.<tier>` projection** (lines 167-201) — keys are built explicitly (not from `exclude_none`), so `null` survives. Extend the selected-model dict and the empty-tier fallback (`else` branch, lines 196-200) with the same four keys plus `max_output: m.limit.output`:
```python
            explanations[tier] = {
                "model_id": full_id,
                "name": m.name,
                ...
                "context": m.limit.context,
            }
        else:
            explanations[tier] = {
                "model_id": full_id or "None",
                "name": "",
            }
```

**Table columns** (lines 364-411) — add `Vision`/`Tools`/`Reasoning` headers under `if explain:` and matching cells in `_select_table_row`; `render_table` pads short rows (see `table.py`).

---

### `formatters/table.py` (formatter utility, transform)

**Analogs:** `_privacy_cell` (lines 52-64) is the existing compact tri-state-ish cell; `render_table` (lines 79-105) handles padding:
```python
def _privacy_cell(m: NormalizedModel) -> str:
    """Compact privacy summary: ZDR / <N>d retention, plus train, global and limited flags."""
    p = m.privacy
    if p is None:
        return "-"
    parts = ["ZDR" if p.zdr else f"{p.retention_days}d" if p.retention_days is not None else "?"]
```
```python
    for row in rows:
        if len(row) < num_cols:
            norm_rows.append(list(row) + ["-"] * (num_cols - len(row)))
```
Add a `format_capability(value: bool | None) -> str` helper (`"yes"` / `"no"` / `"?"`). Keep unknown distinct from negative.

---

### `cli_parser.py` (CLI config, request-response)

**Analog:** `--require-zdr` on the shared `filt` parent parser (lines 238-243):
```python
    filt.add_argument(
        "--require-zdr",
        action="store_true",
        help="Only allow zero-data-retention models (unknown fails)",
    )
```
Add three `store_true` args (`--require-vision`, `--require-tools`, `--require-reasoning`) in the same block so `select` and `rank` inherit them through `filter_parent`.

---

### `cli.py` (CLI controller, request-response)

**Analog:** `_criteria_from_args` (lines 270-289) and `_preferred_issues` (lines 292-311):
```python
        max_retention_days=args.max_retention_days,
        require_zdr=args.require_zdr,
```
```python
    candidate_ids = {
        ref for m in selection.models if is_model_available(m) for ref in (m.id, m.full_id)
    }
    privacy_excluded = {
        ref for m in models if not passes_privacy(m, criteria) for ref in (m.id, m.full_id)
    }
    ...
        if model_id not in candidate_ids:
            reason = "excluded by privacy filters" if model_id in privacy_excluded else "not found"
            issues.append((tier, model_id, reason))
```
Wire the three flags into `SelectionCriteria` and add a capability-excluded set so a pinned-but-gated model reports the real cause instead of "not found".

---

### `scripts/optimizer_issue/common.py` (script projection, batch)

**Analog:** `build_models_rows` (lines 543-597). Note the current whole-row choice that is **not** sufficient for tri-state fields:
```python
        rank_row = rank_by_id.get(model_id) or {}
        chosen_tier = selected[model_id][0] if model_id in selected else None
        ex = explanations.get(chosen_tier) or {}
        snap_row = snapshot_by_id.get(model_id) or {}
        aa = rank_row or snap_row or ex
```
`rank.json` is produced with `exclude_none=True` (`formatters/rank.py:84`), so capabilities must be projected per field with `snapshot → rank → explanation` fallback, always emitting the key. Add a `_capability_row(*sources)` helper and `row.update(...)` in the rows dict (lines 586-596), plus `max_output` from the explanation's alias or `limit.output`.

---

## Shared Patterns

### Tri-state value
**Source:** `ingest/models.py:48-50`
**Apply to:** every capability field at every layer.
```python
    trains_on_data: bool | None = None
    retention_days: int | None = None  # None: "Not ZDR" or unknown
    zdr: bool | None = None  # True only for "0 days"
```
`None` = source did not say; `False` = source said no.

### Strict upstream type guard
**Source:** `ingest/catalogue.py:104-111`; `ingest/models_dev.py:23-32`
**Apply to:** every value read from catalogue/models.dev JSON.
```python
        trains_on_data=training if isinstance(training, bool) else None,
```
Use `type(value) is bool` (the RESEARCH recommendation) so `1` / `"true"` never flip a gate.

### `None`-fill merge, catalogue authoritative
**Source:** `ingest/snapshot.py:153-157`
**Apply to:** `merge_catalogue_metadata`.
```python
    for field in ("trains_on_data", "retention_days", "zdr"):
        if getattr(existing, field) is None:
            value = getattr(docs, field)
            if value is not None:
                data[field] = value
```

### Fail-closed predicate
**Source:** `engine/criteria.py:67`
**Apply to:** every gate; use `is not True`, never truthiness.
```python
    if (c.require_zdr and p.zdr is not True) or (
```

### Explicit projection (nulls survive)
**Source:** `formatters/select.py:167-201`; counter-example `formatters/rank.py:84`
**Apply to:** `explanations.<tier>`, `models.json` rows, `diff` fields.
```python
        item = m.model_dump(mode="json", exclude_none=True)   # rank.py:84 — do NOT source nulls here
```

### Additive persisted-schema field
**Source:** `ingest/snapshot.py:313-337`
**Apply to:** all four new `NormalizedModel` fields.
```python
    optional = frozenset({"privacy", "multipliers"})
```

### Settings echo + markdown
**Source:** `formatters/select.py:121-140`; `formatters/markdown.py:270-275`
**Apply to:** the three new require flags. `render_settings_section` reads settings keys directly, so adding keys to `settings_payload` is enough unless you also want them in the Markdown line.
```python
        f"- **Filters**: max retention `{settings['max_retention_days'] or 'none'}` "
        f"| ZDR required `{settings['require_zdr']}` "
```

## Test Patterns

| Test file | Analog to extend | Fixture/assertion excerpt |
|-----------|------------------|--------------------------|
| `tests/factories.py` | `make_model` (lines 21-50) | `return NormalizedModel(id=id, **overrides)` — pass `vision=True` etc. through `**overrides`; no factory change strictly required |
| `tests/fixtures/catalogue_http.json` | existing `data[].limit/cost/go` entries | add `modalities.input` MIME tokens, `capabilities.tools.supported`, `capabilities.reasoning.supported`, optional `capabilities.structured_output`, and one conflict model |
| `tests/fixtures/models_dev.json` | existing `opencode-go.models` entries | add `tool_call`, `reasoning`, optional `structured_output`, `attachment`, short `modalities.input` |
| `tests/test_ingest.py` | snapshot lifecycle tests (lines ~1140-1190) | boundary test for pre-capability v4 payloads |
| `tests/test_engine.py` | criteria/tier tests | gate matrix, capabilities-alone, free pool, `--prefer` bypass |
| `tests/test_formatters.py` | explain/table tests | four keys always present, empty tier included, `max_output == limit.output`, tri-state table cells |
| `tests/test_render_issue.py` | models.json tests | every row carries the four keys + `max_output` |
| `tests/test_diff.py` | diff tests | `(None, True)` across the milestone boundary without a version error |
| `tests/test_cli.py` | CLI tests | flags echo in `settings`; named reasons in `excluded` |
| `tests/test_baseline_golden.py` | `SETTINGS_KEYS` (lines 53-70), asserted line 112 | add `require_vision`, `require_tools`, `require_reasoning` in the same commit as the settings change |

## Docs

| File | Analog | What to add |
|------|--------|-------------|
| `docs/reference/cli.md` | existing filter-flag docs | the three `--require-*` flags, default off, unknown fails closed |
| `docs/reference/outputs.md` | existing settings/explanations/models.json/diff sections | flat capability keys, `null` semantics, `max_output` alias, diff field names |

## No Analog Found

No file is fully greenfield. The only partially-new piece is the per-field capability fallback in `build_models_rows`, whose closest analog is the whole-row choice `aa = rank_row or snap_row or ex` (`scripts/optimizer_issue/common.py:576`) — it must be replaced, not copied, because `rank_row` drops `None`.

## Metadata

**Analog search scope:** `src/opencode_go_model_optimizer/{ingest,engine,formatters}`, `scripts/optimizer_issue`, `tests`, `tests/fixtures`, `docs/reference`
**Files scanned:** every file named by RESEARCH's Recommended Project Structure plus their test/doc counterparts
**Pattern extraction date:** 2026-12-18
