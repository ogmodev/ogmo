# Phase 6: Frozen v1 Schemas - Context

**Gathered:** 2026-12-22
**Status:** Ready for planning

<domain>
## Phase Boundary

Publish immutable, versioned v1 JSON Schemas for `select.json`, `models.json` and `free-matrix.json`, validate real emitter output against them in CI before publish (drift test + payload validation), and link the schemas from the data page beside the artifacts they describe. Frozen last, after every additive v0.2 field has landed.

</domain>

<decisions>
## Implementation Decisions

### Seam & identity
- Pydantic-only seam: schemas generated from serialization-mode pydantic models (`model_json_schema(mode="serialization")`, `extra="allow"` schema-only models), payloads validated via `model_validate`/`TypeAdapter` — no `jsonschema` dependency at all. One seam only; never build both. (User accepted the research default.)
- `$id` base is the canonical published URL: `https://ogmo.dev/ogmo/schemas/v1/<name>.schema.json` (version inside the id; immutable). Draft 2020-12 `$schema` injected.
- Schemas are committed under `docs/schemas/v1/` and copied into `out/site/` atomically with the data by the existing `cp -a docs/.` publish path.

### Validation & CI
- Emitter-first: every schema is validated against real emitter output (`format_*` functions, the free-matrix builder, workflow artifacts) — never hand-written mocks.
- Drift test: regenerating the schemas from the emitter models produces zero diff.
- Payload validation runs in tests on fixtures AND inside `optimize` before artifact upload; a validation failure is a real failure (non-zero exit, no upload, last-good deploy preserved), never exit-4 semantics.
- Scheduled-live payload validation is transient-neutral: upstream status/AA weather never turns into a red run from schema validation.
- Open roots with `required[]` teeth: no root `additionalProperties: false`; `free-matrix.json` keeps a bare-array root.
- v1 is immutable once published; a breaking change means v2, never an in-place edit.

### Discoverability
- The data page links each schema beside the artifact it describes (user choice).

### Decided autonomously
- [Mode] Q: "Which pydantic mode?" → Selected: "serialization mode" (validation mode falsely types `unlimited` as number).
- [Roots] Q: "Closed or open roots?" → Selected: "open roots with required[] teeth".
- [Immutability] Q: "Can v1 be edited?" → Selected: "no — breaking change ⇒ v2".
- [Live] Q: "Can live validation fail the build?" → Selected: "transient-neutral classification".

### the agent's Discretion
- Schema-only model structure and how `$schema`/`$id` are injected.
- Exact file names/locations of the validation script and the CI step ordering inside `optimize`.
- How the data page links the schemas (table row vs inline list).
- Which fixtures feed the payload-validation tests.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- Pydantic models in `ingest/models.py` and formatter payload builders (`formatters/select.py`, `formatters/rank.py`) are the emitter shapes.
- `scripts/build_free_matrix.py` emits the free-matrix bare array.
- `scripts/optimizer_issue/data_page.py` builds the data page where schemas get linked.
- CI wiring lives in `.github/workflows/run-optimizer.yml` (`optimize` job, before artifact upload) and `ci.yml`.

### Established Patterns
- Additive published JSON under `schema_version: 1`; open roots preserve additivity.
- Publish-only-on-success via `optimizer_status` gates and `publish-pages.yml`.
- Real-failure vs neutral exit (4) classification.

### Integration Points
- Emitter models → schema generation script → `docs/schemas/v1/*.schema.json` → drift test + payload validation → workflow pre-publish gate → Pages.

</code_context>

<specifics>
## Specific Ideas

No specific requirements beyond the roadmap success criteria and REQ-007; open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>
