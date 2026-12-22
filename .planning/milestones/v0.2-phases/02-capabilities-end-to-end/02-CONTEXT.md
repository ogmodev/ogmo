# Phase 2: Capabilities End-to-End - Context

**Gathered:** 2026-12-18
**Status:** Ready for planning

<domain>
## Phase Boundary

Every model carries tri-state capability metadata (`vision`, `tool_calling`, `reasoning`, `structured_output`) with `max_output` single-sourced from `limit.output`, emitted additively in snapshots, `models.json` and `select.json` `explanations.<tier>`; fail-closed `--require-vision` / `--require-tools` / `--require-reasoning` gates apply to paid and free picks. The snapshot-version entry gate is decided below (stay on v4).

</domain>

<decisions>
## Implementation Decisions

### Snapshot & published contract
- Stay on `SNAPSHOT_SCHEMA_VERSION=4` for capability fields: additive, `null`-defaulted fields; old snapshots load unchanged; `diff` across the milestone boundary works without a version rejection; no v4→v5 migration and no health-shape co-design needed now. Phase 3 health metadata also lands additively under v4. If a future ruling overturns this, it needs a v4→v5 default-fill migration defined together with the health shape. — **Reversibility:** one-way — the version is persisted in every snapshot on disk/cache and in published artifacts; a later bump needs a migration for all stored snapshots.
- Flat capability keys `vision`, `tool_calling`, `reasoning`, `structured_output` on models, in `models.json` rows and in `select.json` `explanations.<tier>` (literal reading of SC1; matches existing flat fields such as `speed_tps`). No nested `capabilities` object in published JSON. `max_output` is a formatter alias over `limit.output` — no second stored copy.

### Capability gate UX
- Exclusion reason wording: `"{capability} capability not proven (--require-{flag})"` shape, e.g. `vision capability not proven (--require-vision)`.
- Add capability columns to the `--explain` select table (vision / tools / reasoning, plus structured output if it fits cleanly) so humans see the tri-state at a glance. JSON locations required by SC1 remain the contract; the table is additive UX.

### Decided autonomously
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

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `NormalizedModel` (`ingest/models.py`) already hosts flat optional fields (`speed_tps`, `aa_*`) and sub-models (`limit`, `cost`, `privacy`) — capability fields follow the flat pattern.
- `model_from_dict` / `_extract_metadata` (`ingest/catalogue.py`, `ingest/models_dev.py`) are the single ingestion seams for catalogue and models.dev data.
- `models_dev.parse_models_dev` already keys entries by normalized model id and name; capability extraction slots into `_extract_metadata`.
- `engine/criteria.py` holds the shared reason functions (`privacy_reason`, `exclusion_reasons`, `catalogue_eligibility_reason`); `engine/tiers.py::_apply_filters` is the other filter path.
- `formatters/select.py::explain_tiers` and `settings_payload` are where `explanations.<tier>` and `settings` are built.

### Established Patterns
- Tri-state upstream data is modelled as `bool | None` with `None` = not published (see `Privacy.zdr`, `trains_on_data`).
- Fail-closed gates follow `--require-zdr`: default `False`, a `null` upstream value fails when the flag is set.
- Published JSON is additive under `schema_version: 1`; snapshot versioning is a separate integer in `Snapshot.schema_version`.

### Integration Points
- `ingest/catalogue.py::model_from_dict` + `ingest/models_dev.py::_extract_metadata` → merge → `NormalizedModel` capability fields → snapshot.
- `SelectionCriteria` new flags → `cli_parser`/`cli.py` wiring → `_apply_filters` + `exclusion_reasons` → `excluded[].reasons`.
- `explain_tiers` / `settings_payload` / models.json builder → published JSON; `formatters/table.py` columns → `--explain` table.

</code_context>

<specifics>
## Specific Ideas

No specific requirements beyond the roadmap success criteria and REQ-002/REQ-003; open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>
