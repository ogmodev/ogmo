# Phase 2: Capabilities End-to-End - Research

**Researched:** 2026-12-18
**Domain:** Tri-state capability ingestion, fail-closed selection gates, additive JSON projections (Python CLI / pydantic)
**Confidence:** HIGH

**Provenance key:** `[VERIFIED: path:lines]` = source-of-truth file opened this session (quotes are verbatim); `[VERIFIED: <url> fetched 2026-12-18]` = live upstream payload inspected this session; `[CITED: ...]` = prior planning artifact or project doc; `[ASSUMED]` = needs confirmation.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Snapshot & published contract
- Stay on `SNAPSHOT_SCHEMA_VERSION=4` for capability fields: additive, `null`-defaulted fields; old snapshots load unchanged; `diff` across the milestone boundary works without a version rejection; no v4→v5 migration and no health-shape co-design needed now. Phase 3 health metadata also lands additively under v4. If a future ruling overturns this, it needs a v4→v5 default-fill migration defined together with the health shape. — **Reversibility:** one-way — the version is persisted in every snapshot on disk/cache and in published artifacts; a later bump needs a migration for all stored snapshots.
- Flat capability keys `vision`, `tool_calling`, `reasoning`, `structured_output` on models, in `models.json` rows and in `select.json` `explanations.<tier>` (literal reading of SC1; matches existing flat fields such as `speed_tps`). No nested `capabilities` object in published JSON. `max_output` is a formatter alias over `limit.output` — no second stored copy.

#### Capability gate UX
- Exclusion reason wording: `"{capability} capability not proven (--require-{flag})"` shape, e.g. `vision capability not proven (--require-vision)`.
- Add capability columns to the `--explain` select table (vision / tools / reasoning, plus structured output if it fits cleanly) so humans see the tri-state at a glance. JSON locations required by SC1 remain the contract; the table is additive UX.

#### Decided autonomously
- [Sourcing] Q: "How do catalogue and models.dev values merge?" → Selected: "Per field: catalogue wins; models.dev fills only unknown (null) fields" — one merge function, no persisted state.
- [max_output] Q: "Store max_output separately?" → Selected: "No — formatter alias over existing limit.output" — formatting only.
- [Vision] Q: "What proves vision?" → Selected: "image in input modalities; bare attachment does not" — single predicate.
- [structured_output] Q: "Source when absent upstream?" → Selected: "models.dev value if present, else null (never false)" — mapping only.
- [Gates] Q: "Separate logic for the free pool?" → Selected: "No — same reason function in both filter paths" — shared helper.
- [Settings] Q: "How are active flags echoed?" → Selected: "Flat require_vision / require_tools / require_reasoning, mirroring require_zdr" — additive key.
- [Compatibility] Q: "How does diff load pre-capability snapshots?" → Selected: "Defaulted null fields under v4 → additive load, no version rejection" — defaults only.

### the agent's Discretion
- Exact models.dev field mapping (which upstream keys feed each capability) and whether any come from the catalogue directly; plan-time discovery decides against recorded fixture shapes.
- Table column layout for the `--explain` capability columns (headers, abbreviation, placement) within the existing renderer.
- Whether `structured_output` gets a table column or stays JSON-only (Q4 named vision/tools/reasoning; structured output only "if it fits cleanly").

### Deferred Ideas (OUT OF SCOPE)
- None — discussion stayed within phase scope.

</user_constraints>

## Summary

Phase 2 threads four tri-state capability values (`vision`, `tool_calling`, `reasoning`, `structured_output`) from the two upstream sources through the snapshot into every published projection, and adds three fail-closed selection gates. The snapshot stays on `SNAPSHOT_SCHEMA_VERSION=4` per the recorded discuss gate, so the whole phase is additive: old v4 snapshots (including `tests/fixtures/live_snapshot.json`) must keep loading with `None` defaults, and `diff` across the milestone boundary must report `null → true/false` rather than reject a version. No new runtime dependency is needed; pydantic 2.14.3 and the stdlib already cover everything.

The upstream shapes are not the normalized vocabulary, so each source needs its own alias table. The Go catalogue publishes `capabilities.tools` and `capabilities.reasoning` as nested `{"supported": bool}` objects, a flat `capabilities.structured_output` bool that is often absent, and `modalities.input` as MIME tokens (`image/jpeg`). models.dev publishes flat `tool_call` / `reasoning` / optional `structured_output` booleans plus short modality tokens (`image`). Live inspection on 2026-12-18 confirms both shapes; the shared vision predicate must therefore accept `image*` tokens from either source, and must never read models.dev's `attachment` boolean. Catalogue values win per field; models.dev fills only `None` (the `_merge_privacy` discipline, not the `if not m.x` backfill idiom).

The gate is one reason helper consumed by both filter/report paths. `_apply_filters` already feeds both the paid Pareto pool and the free recency pool (`rank_free_models(evaluated, ...)` runs on the filtered list), so putting the gate there covers SC3's free-pool clause and prevents `--prefer` from bypassing it (`_seed_selection` only sees filtered models). `exclusion_reasons` supplies the named reasons for `excluded[]` and `models.json`. Projections must be explicit: `rank.json` serializes with `exclude_none=True`, so a `None` capability disappears there and cannot be the source for `models.json` rows that must contain the key with `null`.

**Primary recommendation:** add four flat `bool | None` fields to `NormalizedModel`; extract with one alias table per source; merge per-field `None`-fill with catalogue precedence; gate with a single `capability_reasons(m, c)` using `is not True`; project explicitly into `explanations`, `settings`, `models.json` and `diff`; alias `max_output` from `limit.output` only at format time.

## Phase Requirements

<phase_requirements>

| ID | Description | Research Support |
|----|-------------|------------------|
| REQ-002 | Normalized tri-state model capabilities (`vision`, `tool_calling`, `reasoning`, `structured_output`) sourced from catalogue (authoritative) and models.dev, merged without overwriting known values with unknowns; absent upstream ⇒ `null`, never `false`; vision = `image` in input modalities, not `attachment`; `max_output` single-sourced from `limit.output`; emitted additively in snapshots, `models.json`, `select.json` `explanations.<tier>`; snapshot remains v4 [CITED: .planning/REQUIREMENTS.md:19] | Upstream alias tables (§ Architecture Patterns 1–2), merge precedence (Pattern 3), additive v4 validation (Pattern 5), projection sites (Pattern 6), `max_output` alias (Pattern 7), recorded fixtures (§ Validation Architecture) |
| REQ-003 | Fail-closed CLI filters `--require-vision`, `--require-tools`, `--require-reasoning` in `engine/criteria.py` (default `False`; missing/`null` fails closed when set, mirroring `--require-zdr`), wired into both filter paths (`tiers._apply_filters` and `criteria.exclusion_reasons`) with rejections in `excluded[].reasons` [CITED: .planning/REQUIREMENTS.md:20] | Gate helper (Pattern 4), existing `--require-zdr` precedent `[VERIFIED: engine/criteria.py:67]`, filter-path analysis (§ Architecture Patterns), free-pool analysis (§ Common Pitfalls 8) |

</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Upstream capability extraction | Ingestion (`ingest/catalogue.py`, `ingest/models_dev.py`) | — | Both sources are parsed once at ingest; the alias tables belong beside the existing `model_from_dict` / `_extract_metadata` seams. |
| Merge precedence | Ingestion (`ingest/snapshot.py::merge_catalogue_metadata`) | — | Same seam that already merges docs privacy and models.dev metadata; catalogue-authoritative `None`-fill copies `_merge_privacy`. |
| Storage / contract | Data model (`ingest/models.py::NormalizedModel`) | Snapshot validation (`ingest/snapshot.py`) | Four flat tri-state fields; additive under v4 through the existing `optional` set. |
| Gate logic | Engine (`engine/criteria.py`) | Engine (`engine/tiers.py`) | One reason helper; `_apply_filters` enforces selection, `exclusion_reasons` reports. |
| CLI surface | CLI (`cli_parser.py`, `cli.py`) | Engine criteria | `store_true` flags on the shared filter parent; criteria constructed in `_criteria_from_args`. |
| JSON projections | Formatters (`formatters/select.py`) | Scripts (`scripts/optimizer_issue/common.py`) | `explanations.<tier>` + `settings` in select; `models.json` rows from `build_models_rows`. |
| Human table | Formatters (`formatters/select.py` + `formatters/table.py`) | — | `--explain` capability columns via the existing `render_table` padding. |
| Drift reporting | Engine (`engine/diff.py`) | Formatters (`formatters/diff.py`) | Extend `CAPABILITY_FIELDS` and `_capabilities()`; the diff renderer is generic. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.15.3 `[VERIFIED: uv run python --version]` | Runtime | Project requires `>=3.15` `[VERIFIED: pyproject.toml:16]`. |
| pydantic | 2.14.3 `[VERIFIED: uv run python -c "import pydantic" ]` | Data models + snapshot validation | Already the model layer for `NormalizedModel`/`Snapshot` `[VERIFIED: ingest/models.py:8,77,265]`; `bool \| None` fields serialize as JSON `true`/`false`/`null` with no custom codec. |
| httpx | 0.28.1 `[VERIFIED: uv run python -c "import httpx" ]` | Upstream fetches | Existing HTTP layer; unchanged by this phase. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 `[VERIFIED: uv run pytest --version]` | Test runner | All offline and live tests. |
| ruff | 0.17.4 `[VERIFIED: uv run ruff --version]` | Lint/format | CI gate `uv run ruff check` `[CITED: CONTRIBUTING.md:43-44]`. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Flat `bool \| None` fields on `NormalizedModel` | Nested `Capabilities` pydantic model | Rejected by CONTEXT Q2: published JSON stays flat and matches existing flat fields such as `speed_tps` `[VERIFIED: ingest/models.py:103]`; a nested internal model would add a projection layer for no contract benefit. |
| Stay on snapshot v4 | Bump to v5 | Rejected by CONTEXT Q1: forces a v4→v5 default-fill migration and health-shape co-design now; v4 additive fields give identical behavior with no migration. |
| models.dev `attachment` | `modalities.input` image predicate | `attachment` means any non-text modality; would pass a pdf-only model through `--require-vision` `[CITED: .planning/research/PITFALLS.md:122]`. |

**Installation:** none — zero new dependencies (project invariant) `[CITED: .planning/REQUIREMENTS.md:55]`.

**Version verification:** every package above is already pinned in `pyproject.toml`/`uv.lock`; this phase installs nothing.

## Package Legitimacy Audit

No external packages are installed by this phase. The phase uses only existing dependencies (`pydantic`, `httpx`) and the stdlib. The Package Legitimacy Gate is not applicable.

## Architecture Patterns

### System Architecture Diagram

```
opencode.ai/inference/go/v1/models ──► parse_catalogue_http/model_from_dict ──┐
   modalities.input (image/jpeg…)            _extract_capabilities             │
   capabilities.tools.supported                                                │
   capabilities.reasoning.supported                                           ├──► NormalizedModel
   capabilities.structured_output                                             │     vision/tool_calling/
                                                                              │     reasoning/structured_output
models.dev/api.json ──► parse_models_dev/_extract_metadata ───────────────────┘     (bool | None, flat)
   tool_call / reasoning / structured_output?                                       │
   modalities.input (image…)                                                        ▼
                                                                     merge_catalogue_metadata
                                                                     (catalogue wins per field; None-fill)
                                                                                    │
                                                                                    ▼
                                                                        Snapshot (v4, additive)
                                                                                    │
             ┌──────────────────────────────┬─────────────────────────────────────┤
             ▼                              ▼                                     ▼
   SelectionCriteria                explain_tiers / settings_payload       build_models_rows
   require_vision/tools/reasoning   (select.json explanations + settings)  (models.json rows)
             │
             ▼
   _apply_filters ──► paid Pareto pool (tiers)
             └──────► free recency pool (rank_free_models)
             │
             ▼
   exclusion_reasons ──► excluded[].reasons
```

Data enters once at ingest, is normalized once, and every consumer surface is a projection of the same stored values. Gates never mutate scores: `engine/pareto.py` is untouched `[CITED: .planning/research/ARCHITECTURE.md:29]`.

### Recommended Project Structure

No new modules are required. All edits land in existing files:

```
src/opencode_go_model_optimizer/
├── ingest/
│   ├── models.py        # MOD: four flat tri-state fields + optional helper
│   ├── catalogue.py     # MOD: _extract_capabilities in model_from_dict
│   ├── models_dev.py    # MOD: capability keys in _extract_metadata
│   └── snapshot.py      # MOD: None-fill merge; optional frozenset in validation
├── engine/
│   ├── criteria.py      # MOD: three flags + capability_reasons; exclusion_reasons
│   ├── tiers.py         # MOD: _apply_filters gate
│   └── diff.py          # MOD: CAPABILITY_FIELDS + _capabilities
├── formatters/
│   └── select.py        # MOD: explanations, settings, --explain table
├── cli_parser.py        # MOD: three store_true flags
└── cli.py               # MOD: criteria wiring; --prefer reason
scripts/optimizer_issue/common.py  # MOD: build_models_rows projection
```

### Pattern 1: One alias table per source (never parse into the target vocabulary)

**What:** Each ingestor translates its own upstream keys into the four normalized names at its own seam.
**When to use:** Always for capability extraction.

Catalogue shape, live `[VERIFIED: https://opencode.ai/inference/go/v1/models fetched 2026-12-18]`:

```json
"modalities": {
  "input": ["text", "image/jpeg", "image/png", "image/gif", "image/webp"],
  "output": ["text"]
},
"capabilities": {
  "tools": {"supported": true},
  "reasoning": {"supported": true, "effort": ["low", "high", "max"]},
  "structured_output": true,
  "temperature": true
}
```

models.dev shape, live `[VERIFIED: https://models.dev/api.json fetched 2026-12-18]`:

```json
"attachment": true,
"reasoning": true,
"tool_call": true,
"structured_output": true,
"modalities": {"input": ["text", "image", "pdf"], "output": ["text"]}
```

Observed presence on the live payloads `[VERIFIED: live fetch 2026-12-18]`:
- Catalogue: 38 items; `capabilities.tools` and `capabilities.reasoning` present 38/38 (8 explicit `false`, all non-chat/embedding/decision models); `structured_output` present 23/38 (all `true`) and absent 15/38; image input 31/38.
- models.dev `opencode-go`: 51 models; `tool_call`, `reasoning`, `attachment` present 51/51; `structured_output` present 31/51 and absent 20/51; image input 39/51; `attachment == has image` on all 51 today (which is exactly why it must not be used as a proxy).
- No catalogue-`false` vs models.dev-`true` conflict exists in today's live data, so SC4's conflict must be exercised on the recorded-shape fixture, not live data.

### Pattern 2: Tri-state is `bool | None`, never a defaulted `bool`

**What:** `None` means "the source did not say"; `False` means "the source said no".
**When to use:** Every capability field, at every layer.

The project already models unpublished booleans this way: `trains_on_data: bool | None = None` and `zdr: bool | None = None` with the comment `# True only for "0 days"` `[VERIFIED: ingest/models.py:48-50]`. A default of `False` would publish 15/38 catalogue `structured_output` absences as "unsupported" `[VERIFIED: live fetch 2026-12-18]`.

Presence rules:
- `modalities.input` absent ⇒ `vision=None`; present with no image token ⇒ `vision=False`; image token ⇒ `True`.
- `capabilities.structured_output` absent ⇒ `None`.
- models.dev `structured_output` absent ⇒ `None` (never `False`).

### Pattern 3: Per-field `None`-fill merge with catalogue precedence

**What:** Catalogue values are authoritative; models.dev only fills fields that are still `None`.
**When to use:** In `merge_catalogue_metadata`, next to the existing metadata backfill.

The existing backfill idiom must NOT be copied for booleans:

```python
# ingest/snapshot.py:115-121 (existing, fine for strings/ints)
if metadata:
    if not m.release_date and metadata.get("release_date"):
        m.release_date = str(metadata["release_date"])
    if m.limit.context == 0 and metadata.get("context"):
        m.limit.context = int(metadata["context"])
    if m.limit.output == 0 and metadata.get("output"):
        m.limit.output = int(metadata["output"])
```
`[VERIFIED: ingest/snapshot.py:115-121]`

The boolean analogue `if not m.tool_calling: m.tool_calling = md_value` would overwrite an explicit catalogue `False` with models.dev's `True`, turning `--require-tools` into a no-op `[CITED: .planning/research/PITFALLS.md:123]`. Copy `_merge_privacy` instead:

```python
# ingest/snapshot.py:153-157 (the discipline to copy)
for field in ("trains_on_data", "retention_days", "zdr"):
    if getattr(existing, field) is None:
        value = getattr(docs, field)
        if value is not None:
            data[field] = value
```
`[VERIFIED: ingest/snapshot.py:153-157]`

### Pattern 4: One fail-closed reason helper, consumed by both paths

**What:** `capability_reasons(m, c)` returns a named reason for every required capability that is not proven `True`.
**When to use:** In `_apply_filters` (selection) and `exclusion_reasons` (reporting), plus the `--prefer` warning.

The fail-closed predicate is `is not True` (excludes `False`, `None` and missing), mirroring:

```python
# engine/criteria.py:67-71
if (c.require_zdr and p.zdr is not True) or (
    c.max_retention_days is not None
    and (p.retention_days is None or p.retention_days > c.max_retention_days)
):
    return "excluded by privacy criteria"
```
`[VERIFIED: engine/criteria.py:67-71]`

Both filter paths exist today:
- `_apply_filters` `[VERIFIED: engine/tiers.py:52-70]` gates the pool.
- `exclusion_reasons` `[VERIFIED: engine/criteria.py:85-97]` builds `excluded[].reasons`, which `models.json` consumes via `build_models_rows` `[VERIFIED: scripts/optimizer_issue/common.py:555-558]`.

Free pool coverage: `_allocate_tiers` calls `rank_free_models(evaluated, ...)` on the already-filtered/evaluated list `[VERIFIED: engine/tiers.py:244]`, and `_seed_selection` receives `filtered` from `select_tiers` `[VERIFIED: engine/tiers.py:265-267]`. Therefore a gate inside `_apply_filters` covers the free pick and prevents `--prefer` from bypassing it; `rank_free_models` itself `[VERIFIED: engine/free_tier.py:18-26]` needs no signature change.

### Pattern 5: Additive v4 fields via the validator's `optional` set

**What:** Add `NormalizedModel` fields with `None` defaults and add their names to the `optional` frozenset so pre-capability v4 payloads still validate.
**When to use:** This phase.

```python
# ingest/snapshot.py:326
optional = frozenset({"privacy", "multipliers"})
```
`[VERIFIED: ingest/snapshot.py:326]`

The validator checks version first, then requires every `NormalizedModel.model_fields` key except the optional set:

```python
# ingest/snapshot.py:313-317
version = payload.get("schema_version")
if version != SNAPSHOT_SCHEMA_VERSION:
    raise ValueError(
        f"snapshot schema v{version}, expected v{SNAPSHOT_SCHEMA_VERSION}; re-run fetch"
    )
```
`[VERIFIED: ingest/snapshot.py:313-317]`

Adding four fields without updating the set makes every old v4 file fail with `snapshot model N missing …; re-run fetch` `[VERIFIED: ingest/snapshot.py:328-337]`. The version integer itself does not change: `SNAPSHOT_SCHEMA_VERSION = 4` `[VERIFIED: ingest/models.py:19]`. Existing boundary coverage lives at `[VERIFIED: tests/test_ingest.py:1140-1190]` (old schema rejected, incomplete model rejected, old cache treated as no cache).

### Pattern 6: Project explicitly; never project from an `exclude_none` dump

**What:** Build `explanations.<tier>` and `models.json` rows with explicit keys so `null` survives.
**When to use:** Every published projection.

`rank.json` drops `None` fields:

```python
# formatters/rank.py:84
item = m.model_dump(mode="json", exclude_none=True)
```
`[VERIFIED: formatters/rank.py:84]`

If `models.json` capabilities are read only from rank rows, unknown capabilities become *absent keys* instead of `null`, violating SC1 `[CITED: .planning/research/PITFALLS.md:134]`. `build_models_rows` currently chooses one whole row (`aa = rank_row or snap_row or ex`) `[VERIFIED: scripts/optimizer_issue/common.py:576]`; capabilities need per-field fallback across all three sources, with the snapshot (which preserves nulls) first.

### Pattern 7: `max_output` is a format-time alias only

**What:** Read `m.limit.output` whenever `max_output` is published; never add a second stored field.
**When to use:** `explanations.<tier>` and `models.json` rows.

`ModelLimit` already stores it:

```python
# ingest/models.py:38-42
class ModelLimit(BaseModel):
    """Context and output token limits."""

    context: int = 0
    output: int = 0
```
`[VERIFIED: ingest/models.py:38-42]`

There is already precedent for an alias in `diff`: `CAPABILITY_FIELDS` names `max_output` while `_capabilities()` reads `"max_output": m.limit.output` `[VERIFIED: engine/diff.py:28]` `[VERIFIED: engine/diff.py:106-114]`. Do not add `max_output` to `NormalizedModel`.

### Anti-Patterns to Avoid

- **Nested `capabilities` object in published JSON:** CONTEXT Q2 locks flat keys; a nested object would need a later breaking reshape.
- **`attachment` as the vision signal:** semantically wrong (pdf/video/audio count as attachment); use `image*` in `modalities.input`.
- **Exact `== "image"` matching:** the catalogue uses `image/jpeg`; use `startswith("image")` on lowercased tokens.
- **Truthiness gates (`if caps.vision`):** `None` would pass; use `is not True`.
- **Default `False` capability fields:** absence becomes "unsupported" and the published contract asserts capabilities upstream never published.
- **Bumping the snapshot version "for cleanliness":** the discuss gate explicitly stayed on v4; a bump now needs a v4→v5 default-fill migration and health-shape co-design.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Tri-state serialization | Custom sentinel/enum or `"unknown"` strings | pydantic `bool \| None` | Native JSON `true`/`false`/`null`; matches existing `Privacy.zdr` / `trains_on_data` `[VERIFIED: ingest/models.py:48-50]`. |
| Snapshot compatibility | A new validator or version-migration layer | The existing `_validate_snapshot_payload` + `optional` set | Version check, required-key check and pydantic defaults already do exactly the additive case `[VERIFIED: ingest/snapshot.py:309-338]`. |
| Merge precedence | Per-source ad-hoc if-chains | One loop over the four fields with `is None` guards | Same rule for every field; mirrors `_merge_privacy` `[VERIFIED: ingest/snapshot.py:142-164]`. |
| Image modality detection | Per-source regexes | One shared predicate `token.lower().startswith("image")` | Handles `image/jpeg` (catalogue) and `image` (models.dev) identically. |
| CLI flag plumbing | New subcommand options per command | `store_true` on the shared `filt` parent parser | select and rank share it, exactly like `--require-zdr` `[VERIFIED: cli_parser.py:238-243]`. |
| Table cells | New table renderer | Existing `render_table` padding | Missing rows are padded with `-` automatically `[VERIFIED: formatters/table.py:79-105]`. |

**Key insight:** this phase is almost entirely a data-shape exercise. The only genuinely new logic is four alias mappings, one merge loop, one gate predicate, and explicit projections. Every other piece (validation, table, diff, CLI plumbing) already exists and should be extended, not replaced.

## Runtime State Inventory

> This phase is not a rename/refactor, but it changes a persisted payload contract, so the runtime-state question is answered explicitly.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Local snapshot cache (`$XDG_CACHE_HOME/opencode-go-model-optimizer/snapshot-<plan>.json`) and published `snapshot.json` artifacts contain v4 payloads without capability keys `[VERIFIED: ingest/snapshot.py:347-391]` | None — pydantic `None` defaults; no migration. Old cache validates because fields are in `optional`. |
| Live service config | None — no external service configuration embeds capability data | None |
| OS-registered state | None | None |
| Secrets/env vars | None | None |
| Build artifacts | `tests/fixtures/live_snapshot.json` is a pre-capability v4 payload `[VERIFIED: tests/fixtures/live_snapshot.json schema_version=4, 37 models, no capability keys]`; `.venv` unchanged | Keep it unchanged this phase: it is the boundary fixture proving SC5. A later `scripts/refresh_test_fixtures.py` run is a reviewed change `[CITED: CONTRIBUTING.md:17-20]`. |

**Canonical question:** *After every file in the repo is updated, what runtime systems still have the old payload?* Answer: cached and previously published v4 snapshots. They load unchanged with `null` capabilities because the fields are additive and defaulted; nothing is migrated or rewritten.

## Common Pitfalls

### Pitfall 1: Copying the `if not m.x` backfill idiom
**What goes wrong:** models.dev's all-true values overwrite catalogue `supported: false`; `--require-tools` excludes nothing.
**Why it happens:** The nearby metadata merge uses falsy checks `[VERIFIED: ingest/snapshot.py:115-121]`.
**How to avoid:** `if getattr(m, field) is None and value is not None`.
**Warning signs:** `--require-tools` changes zero picks while a fixture model is `supported: false`; conflict test emits `true` instead of `false`.

### Pitfall 2: Truthiness in the gate
**What goes wrong:** `None` passes `if caps.vision`; unknown-capability models slip through a "fail-closed" flag.
**Why it happens:** Convenience; a missing attribute raises while `getattr(..., None)` is falsy.
**How to avoid:** `getattr(m, field) is not True`.
**Warning signs:** a model with all-`None` capabilities survives `--require-vision`.

### Pitfall 3: Forgetting the validator's `optional` set
**What goes wrong:** Every pre-capability snapshot (including the live fixture and user caches) fails with `missing …; re-run fetch`.
**Why it happens:** The validator requires every `NormalizedModel` field by default `[VERIFIED: ingest/snapshot.py:326-337]`.
**How to avoid:** Add all four names to the frozenset in the same change that adds the fields.
**Warning signs:** `tests/test_ingest.py` boundary test fails with a `missing vision` message; `diff --old` on the milestone fixture raises.

### Pitfall 4: Projecting capabilities from rank rows only
**What goes wrong:** `models.json` rows lose the keys when unknown instead of carrying `null`.
**Why it happens:** `exclude_none=True` `[VERIFIED: formatters/rank.py:84]`.
**How to avoid:** Per-field fallback `snapshot → rank → explanation`, always emitting the key.
**Warning signs:** a row has no `vision` key; `structured_output` absent instead of `null`.

### Pitfall 5: Gating one path but not the other
**What goes wrong:** Either picks bypass the flag (gate only in `exclusion_reasons`) or excluded reasons never name it (gate only in `_apply_filters`).
**Why it happens:** Two sites with duplicated logic `[VERIFIED: engine/criteria.py:85-97]` `[VERIFIED: engine/tiers.py:52-70]`.
**How to avoid:** One helper imported by both; unit-test each path separately and the CLI end-to-end.
**Warning signs:** `select --require-vision` picks a text-only model; `excluded[]` lacks the reason while the pick changes.

### Pitfall 6: Gating after `--prefer` seeding
**What goes wrong:** A pinned model that fails a capability still wins its tier.
**Why it happens:** `_seed_selection` applies preferences.
**How to avoid:** Keep the gate in `_apply_filters`; `_seed_selection` receives the filtered list `[VERIFIED: engine/tiers.py:246,265-267]`. Add a regression test.
**Warning signs:** `--prefer heavy=<text-only> --require-vision` returns the pinned model.

### Pitfall 4 (continued): `--prefer` warning says "not found"
**What goes wrong:** A capability-excluded pin warns `not found`, hiding the real cause.
**Why it happens:** `_preferred_issues` only checks privacy `[VERIFIED: cli.py:300-310]`.
**How to avoid:** Add a capability-excluded set with its own reason (small, recommended).
**Warning signs:** stderr says "not found" for a model that exists in the snapshot.

### Pitfall 7: `bool` vs `int` from upstream
**What goes wrong:** Upstream sends `1`/`"true"`; a truthiness check (or an int-typed field) accepts it and a gate flips.
**Why it happens:** JSON decoders yield ints/strings for sloppy payloads.
**How to avoid:** `type(value) is bool` for every upstream boolean (the existing `zdr`/`training` guard uses the equivalent `isinstance(value, bool)`) `[VERIFIED: ingest/catalogue.py:107-111]` `[CITED: .planning/research/PITFALLS.md:103]`.
**Warning signs:** capability is `1` instead of `true`; a malformed payload flips a gate.

### Pitfall 8: Assuming the free pool has a separate path
**What goes wrong:** Extra gate logic is added to `rank_free_models` or forgotten there.
**Why it happens:** It looks like a second filter path.
**How to avoid:** It receives the already-filtered `evaluated` list `[VERIFIED: engine/tiers.py:244]`; no change needed. Prove it with a free-pool regression test.
**Warning signs:** a free model lacking a capability is picked under a require flag.

### Pitfall 9: Breaking the baseline golden
**What goes wrong:** `settings` gains three keys and `tests/test_baseline_golden.py` fails on exact key equality.
**Why it happens:** `SETTINGS_KEYS` is an exact set `[VERIFIED: tests/test_baseline_golden.py:53-70]` asserted at `[VERIFIED: tests/test_baseline_golden.py:112]`.
**How to avoid:** Update the golden in the same commit; note this is a deliberate additive contract change.
**Warning signs:** `test_baseline_golden_tiers` fails on `set(payload["settings"])`.

## Code Examples

### Catalogue extraction

```python
# ingest/catalogue.py (new helpers; call from model_from_dict)
def _supported(raw: Any) -> bool | None:
    """Read a capability flag that is a bool or a {"supported": bool} object."""
    if isinstance(raw, dict):
        raw = raw.get("supported")
    return raw if type(raw) is bool else None


def _image_input(modalities: Any) -> bool | None:
    """True/False when input modalities are published; None when they are not."""
    inputs = modalities.get("input") if isinstance(modalities, dict) else None
    if not isinstance(inputs, list):
        return None
    return any(
        isinstance(token, str) and token.strip().lower().startswith("image")
        for token in inputs
    )


def _extract_capabilities(d: dict[str, Any]) -> dict[str, bool | None]:
    caps = d.get("capabilities")
    caps = caps if isinstance(caps, dict) else {}
    return {
        "vision": _image_input(d.get("modalities")),
        "tool_calling": _supported(caps.get("tools")),
        "reasoning": _supported(caps.get("reasoning")),
        "structured_output": _supported(caps.get("structured_output")),
    }
```

### models.dev extraction

```python
# ingest/models_dev.py (inside _extract_metadata)
def _tri_state_bool(raw: Any) -> bool | None:
    if isinstance(raw, dict):
        raw = raw.get("supported")  # future-proof for {"supported": bool}
    return raw if type(raw) is bool else None


modalities = entry.get("modalities")
if isinstance(modalities, dict) and isinstance(modalities.get("input"), list):
    metadata["vision"] = any(
        isinstance(token, str) and token.strip().lower().startswith("image")
        for token in modalities["input"]
    )
for field, key in (
    ("tool_calling", "tool_call"),
    ("reasoning", "reasoning"),
    ("structured_output", "structured_output"),
):
    value = _tri_state_bool(entry.get(key))
    if value is not None:
        metadata[field] = value
# never read entry["attachment"]
```

### Merge

```python
# ingest/snapshot.py
CAPABILITY_FIELDS = ("vision", "tool_calling", "reasoning", "structured_output")

def _merge_capabilities(m: NormalizedModel, metadata: dict[str, Any]) -> None:
    """Fill only unknown capability fields; the catalogue is authoritative."""
    for field in CAPABILITY_FIELDS:
        value = metadata.get(field)
        if getattr(m, field) is None and value is not None:
            setattr(m, field, value)
```

### Gate helper and wiring

```python
# engine/criteria.py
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

```python
# engine/tiers.py::_apply_filters (add one clause)
and not capability_reasons(m, c)
```

```python
# engine/criteria.py::exclusion_reasons
reasons = [reason for reason in (privacy_reason(m, c),) if reason is not None]
reasons.extend(capability_reasons(m, c))
if reasons:
    return reasons
if kind == "free":
    return []
return [] if has_benchmark_data(m) else ["no Artificial Analysis benchmark for Pareto paid tiers"]
```

### Explicit projections

```python
# formatters/select.py::explain_tiers (selected model)
explanations[tier] = {
    ...,
    "vision": m.vision,
    "tool_calling": m.tool_calling,
    "reasoning": m.reasoning,
    "structured_output": m.structured_output,
    "max_output": m.limit.output,
}
# empty tier: emit the same keys with None so SC1 holds for every explanations.<tier>
```

```python
# scripts/optimizer_issue/common.py
_CAPABILITY_KEYS = ("vision", "tool_calling", "reasoning", "structured_output")

def _capability_row(*sources: dict[str, Any]) -> dict[str, Any]:
    """First non-null value per field across snapshot, rank and explanation rows."""
    row = {
        key: next((s[key] for s in sources if s.get(key) is not None), None)
        for key in _CAPABILITY_KEYS
    }
    row["max_output"] = next(
        (
            value
            for s in sources
            for value in (s.get("max_output"), (s.get("limit") or {}).get("output"))
            if value is not None
        ),
        None,
    )
    return row
# in build_models_rows: **{"capabilities"...} -> row.update(_capability_row(snap_row, rank_row, ex))
```

### Diff coverage

```python
# engine/diff.py
CAPABILITY_FIELDS = (
    "context", "max_output", "aa_iq", "aa_engineering", "speed_tps",
    "vision", "tool_calling", "reasoning", "structured_output",
)
# _capabilities(): add the four getattr(m, f) values
```

### Table cell

```python
def format_capability(value: bool | None) -> str:
    """Tri-state table cell: unknown is '?', never 'no'."""
    return "yes" if value is True else "no" if value is False else "?"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Nested `Capabilities` pydantic model in the snapshot (earlier research proposal) | Flat tri-state fields on `NormalizedModel` | Phase 2 discuss (CONTEXT Q2) | Published JSON matches existing flat fields; no nested projection. |
| Snapshot bump to v5 for new fields | Stay on v4 + `optional`-set defaults | Phase 2 discuss (CONTEXT Q1) | No migration; old snapshots and cross-boundary `diff` keep working. |
| `attachment` boolean as vision proxy | `image*` token in `modalities.input` | Phase 2 discuss (autonomous decision) | Correct gate semantics for pdf/video/audio-only models. |
| Separate stored `capabilities.max_output` | Formatter alias over `limit.output` | Phase 2 discuss (autonomous decision) | Single source of truth; no drift possible. |
| Truthiness / default-`False` capability checks | Tri-state `bool \| None` + `is not True` gate | This phase | Absence is published as unknown and fails closed only when required. |

**Deprecated/outdated:**
- `attachment` as a vision signal.
- Defaulting absent upstream booleans to `False`.
- Duplicating filter logic between `_apply_filters` and `exclusion_reasons`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The exact reason wording for tools/reasoning is not fixed by CONTEXT beyond the vision example; recommended strings mirror the SC1 field names `[ASSUMED]`. | Architecture Patterns 4 / Open Questions | Cosmetic only; tests must use whatever wording is chosen. |
| A2 | models.dev could later express `reasoning` as `{"supported": bool}`; accepting both shapes is defensive `[ASSUMED]` (current live value is a bool `[VERIFIED: live fetch 2026-12-18]`). | Code Examples | If upstream never changes, the guard is harmless; if it changes, values degrade to known instead of silently wrong. |
| A3 | `structured_output` stays JSON-only in the `--explain` table (Q4 named only vision/tools/reasoning) `[ASSUMED]`. | Open Questions | Purely presentational; adding a column later is additive. |
| A4 | Synthetic fixture capability values shaped like the live payloads are acceptable test data (no raw catalogue committed) `[ASSUMED]`. | Validation Architecture | If reviewers require recorded counts, fixtures can be regenerated from the live payload shape without committing it. |
| A5 | `max_output` is published in `models.json` rows and `explanations.<tier>` but not added to `rank.json` or stored on the snapshot model `[ASSUMED]`. | Open Questions | If a consumer wants it in rank, add a formatter alias later; no contract break. |

## Open Questions (RESOLVED)

1. **Exact reason strings for tools/reasoning.** (RESOLVED)
   - What we know: CONTEXT fixes the shape `"{capability} capability not proven (--require-{flag})"` and the vision example.
   - What's unclear: whether `{capability}` is the field name (`tool_calling`) or the flag stem (`tools`).
   - Recommendation: use the SC1 field names for greppability: `tool_calling capability not proven (--require-tools)` and `reasoning capability not proven (--require-reasoning)`; lock them in tests and docs.
   - Resolution: the SC1 field names are used verbatim in `_CAPABILITY_GATES` and locked by 02-02's tests.

2. **Does `structured_output` get a `--explain` table column?** (RESOLVED)
   - What we know: Q4 selected vision/tools/reasoning and allowed structured output "if it fits cleanly".
   - What's unclear: table width.
   - Recommendation: add only `Vision`, `Tools`, `Reasoning`; keep `structured_output` JSON-only. The table is already wide, and the JSON is the contract.
   - Resolution: JSON-only; no table column and no CLI gate (02-02 task 2, 02-03 task 2).

3. **Where exactly is `max_output` published?** (RESOLVED)
   - What we know: SC1 requires any published value to equal `limit.output`; no second stored copy.
   - Recommendation: publish it in `explanations.<tier>` and `models.json` rows; leave the snapshot and `rank.json` with the existing nested `limit.output` only.
   - Resolution: published as a formatter alias in `explanations.<tier>` and `models.json` rows only (02-03 task 1).

4. **Extend the `--prefer` warning beyond privacy?** (RESOLVED)
   - What we know: `_preferred_issues` reports "not found" for capability-excluded pins `[VERIFIED: cli.py:300-310]`.
   - Recommendation: add a capability-excluded reason ("excluded by capability filters" or the named gate reason). Small, improves the exact UX SC3 protects.
   - Resolution: `excluded by capability filters` is emitted with privacy precedence (02-03 task 2).

5. **Should `rank.json` gain flat capability aliases?** (RESOLVED)
   - What we know: it uses `exclude_none=True` `[VERIFIED: formatters/rank.py:84]`, so `null` vanishes; SC1 does not name `rank.json`.
   - Recommendation: no. Consumers who need tri-state read `models.json`/snapshot/`select --explain`; changing rank's serialization would be a separate contract decision.
   - Resolution: no change to `rank.json` serialization; `models.json` uses per-field fallback instead (02-03 task 1).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| uv | Build/test | ✓ | 0.13.13 `[VERIFIED: uv --version]` | — |
| Python | Runtime | ✓ | 3.15.3 `[VERIFIED: uv run python --version]` | — |
| pytest | Tests | ✓ | 9.2.0 `[VERIFIED: uv run pytest --version]` | — |
| ruff | Lint/format | ✓ | 0.17.4 `[VERIFIED: uv run ruff --version]` | — |
| Network (models.dev + catalogue) | Live contract tests only | ✓ (reachable 2026-12-18) | — | Offline fixture tests cover the default run |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** network is not required for the default offline suite; live tests are opt-in via `OCGO_LIVE=1` `[CITED: CONTRIBUTING.md:52-56]`.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` `[VERIFIED: pyproject.toml:47-52]` |
| Quick run command | `uv run pytest tests/test_ingest.py tests/test_engine.py -x -q` |
| Full suite command | `uv run pytest` (plus `uv run ruff check` and `uv run ruff format --check`) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REQ-002 | Catalogue extraction: nested `supported`, MIME image, absent `structured_output` ⇒ None | unit | `uv run pytest tests/test_ingest.py -k catalogue_capabilities -x` | ❌ Wave 0 |
| REQ-002 | models.dev extraction: flat bools, `{supported}` reasoning, absent `structured_output`, `attachment` ignored | unit | `uv run pytest tests/test_ingest.py -k models_dev_capabilities -x` | ❌ Wave 0 |
| REQ-002 | Merge precedence: catalogue `false` preserved over models.dev `true`; models.dev fills None | unit | `uv run pytest tests/test_ingest.py -k merge_capabilities -x` | ❌ Wave 0 |
| REQ-002 | Pre-capability v4 snapshot loads; roundtrip keeps fields | integration | `uv run pytest tests/test_ingest.py -k snapshot_lifecycle -x` | ✅ (extend) |
| REQ-002 | `explanations.<tier>` always has four keys, `null` preserved, empty tier included; `max_output == limit.output` | unit | `uv run pytest tests/test_formatters.py -k explain_tiers -x` | ✅ (extend) |
| REQ-002 | `models.json` rows always carry the keys + `max_output` | integration | `uv run pytest tests/test_render_issue.py -k models -x` | ✅ (extend) |
| REQ-002 | `diff` across boundary reports `(None, True/False)` without version rejection | integration | `uv run pytest tests/test_diff.py -x` | ✅ (extend) |
| REQ-003 | Gate matrix: `false`/`null`/missing × each flag excludes; `true` passes | unit | `uv run pytest tests/test_engine.py -k capability_gate -x` | ❌ Wave 0 |
| REQ-003 | No flag ⇒ capability data alone excludes nothing | unit | `uv run pytest tests/test_engine.py -k capabilities_alone -x` | ❌ Wave 0 |
| REQ-003 | Free pool shares the gate | unit | `uv run pytest tests/test_engine.py -k free_pool_capability -x` | ❌ Wave 0 |
| REQ-003 | `--prefer` cannot bypass | unit | `uv run pytest tests/test_engine.py -k prefer_capability -x` | ❌ Wave 0 |
| REQ-003 | CLI flags echo in `settings`, named reasons in `excluded` | integration | `uv run pytest tests/test_cli.py -k require_vision -x` | ❌ Wave 0 |
| REQ-003 | `--explain` table shows tri-state columns | integration | `uv run pytest tests/test_formatters.py -k capability_table -x` | ❌ Wave 0 |
| Both | Baseline golden updated for settings keys | regression | `uv run pytest tests/test_baseline_golden.py -x` | ✅ (update SETTINGS_KEYS) |

### Sampling Rate
- **Per task commit:** the targeted test file(s) for that task (`-x -q`).
- **Per wave merge:** `uv run pytest -q` and `uv run ruff check`.
- **Phase gate:** Full suite green plus `uv run ruff format --check` before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] Capability fixture shapes in `tests/fixtures/catalogue_http.json` (nested `supported`, MIME modalities, absent `structured_output`) and `tests/fixtures/models_dev.json` (`tool_call`, `reasoning`, optional `structured_output`, `attachment`, short modalities) — including the SC4 conflict model.
- [ ] `tests/test_ingest.py` extraction/merge/absence tests.
- [ ] `tests/test_engine.py` gate matrix, free-pool and `--prefer` tests.
- [ ] `tests/test_formatters.py` explanation/table/settings tests.
- [ ] `tests/test_render_issue.py` `models.json` projection test.
- [ ] `tests/test_diff.py` boundary capability-change test.
- [ ] `tests/test_cli.py` end-to-end flag/settings/excluded test.
- [ ] `tests/test_baseline_golden.py` `SETTINGS_KEYS` update.
- [ ] Docs: `docs/reference/cli.md`, `docs/reference/outputs.md` (settings, explanations, models.json, diff fields).

## Security Domain

`security_enforcement` is not disabled in `.planning/config.json` `[VERIFIED: .planning/config.json has only workflow._auto_chain_active]`, so this section applies.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth surface in this phase. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | no | No access-control decisions. |
| V5 Input Validation | yes | Strict type guards on untrusted upstream JSON (`type(v) is bool`, dict-shape checks, list checks); pydantic validates the snapshot payload. |
| V6 Cryptography | no | No crypto; never hand-roll. |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Malformed upstream capability payload (`"true"`, `1`, wrong nested shape) | Tampering | `type(value) is bool`; tolerate dict `{"supported": …}`; ignore everything else. |
| Merge overwrite turns a fail-closed gate into fail-open | Tampering / Elevation of Privilege | Catalogue-authoritative per-field `None`-fill; regression test with conflicting sources. |
| Truthiness gate lets `None` through | Spoofing (claimed capability not proven) | `is not True` predicate, mirroring `p.zdr is not True` `[VERIFIED: engine/criteria.py:67]`. |
| Unbounded/odd modality list | Denial of Service (minor) | `any()` short-circuits; only `str` tokens inspected. |
| Publishing absence as `false` | Repudiation (misstated provenance) | Tri-state `None` preserved end-to-end; explicit projection keys. |

## Project Constraints (from CONTRIBUTING.md)

No `AGENTS.md` exists in the repository `[VERIFIED: AGENTS.md not found at repo root]`. The applicable project directives from `CONTRIBUTING.md`:

- Run `uv run pytest`, `uv run ruff check` and `uv run ruff format --check` before a PR `[CITED: CONTRIBUTING.md:42-44]`.
- Live data enters tests only as a renamed fixture; other fixtures are synthetic and no raw catalogues/docs/benchmark snapshots are committed `[CITED: CONTRIBUTING.md:17-20]`.
- Live tests assert structural invariants only and are skipped unless `OCGO_LIVE=1` `[CITED: CONTRIBUTING.md:52-59]`.
- Conventional commit types (`feat`, `fix`, `docs`, `chore`, …) `[CITED: CONTRIBUTING.md:233-235]`.

## Sources

### Primary (HIGH confidence)
- `[VERIFIED: https://opencode.ai/inference/go/v1/models fetched 2026-12-18]` — 38 items; nested `capabilities.tools.supported` / `capabilities.reasoning.supported`, flat optional `structured_output`, MIME `modalities.input`.
- `[VERIFIED: https://models.dev/api.json fetched 2026-12-18]` — 51 `opencode-go` models; flat `tool_call` / `reasoning` / optional `structured_output` / `attachment`, short `modalities.input`.
- Repository source files read this session: `ingest/models.py`, `ingest/catalogue.py`, `ingest/models_dev.py`, `ingest/snapshot.py`, `engine/criteria.py`, `engine/tiers.py`, `engine/free_tier.py`, `engine/diff.py`, `formatters/select.py`, `formatters/rank.py`, `formatters/table.py`, `formatters/diff.py`, `formatters/markdown.py`, `cli.py`, `cli_parser.py`, `scripts/optimizer_issue/common.py`, `scripts/render_optimizer_issue.py`, `tests/conftest.py`, `tests/factories.py`, `tests/test_baseline_golden.py`, `tests/test_ingest.py`, `tests/test_engine.py`, `tests/test_cli.py`, `tests/test_privacy.py`, `tests/test_render_issue.py`, `tests/test_matching_provenance.py`, `tests/live/test_contract.py`.

### Secondary (MEDIUM confidence)
- `.planning/research/SUMMARY.md`, `STACK.md`, `FEATURES.md`, `ARCHITECTURE.md`, `PITFALLS.md` — prior live-verified research (2026-12-14) that this phase's live checks re-confirmed.
- `.planning/phases/02-capabilities-end-to-end/02-CONTEXT.md` / `02-DISCUSSION-LOG.md` — locked decisions.
- `docs/reference/outputs.md`, `docs/reference/cli.md`, `CONTRIBUTING.md` — contract and process docs.

### Tertiary (LOW confidence)
- None. Every claim was checked in-repo or against the live payloads this session.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; all versions verified in the existing environment.
- Architecture: HIGH — every integration seam was read in-repo, and upstream shapes were fetched live.
- Pitfalls: HIGH — each pitfall maps to a concrete line in this repo and a testable warning sign.

**Research date:** 2026-12-18
**Valid until:** ~2027-01-17 for the repo-side design; upstream capability shapes should be re-checked at plan execution if more than a few days pass (models.dev/opencode evolve without versioned contracts).
