# Phase 3: Status / Health End-to-End - Context

**Gathered:** 2026-12-19
**Status:** Ready for planning

<domain>
## Phase Boundary

Orthogonal, non-scoring `health` metadata for monitored models (honest `unknown` for everything else) from the canonical OpenCode status feed, plus opt-in `--exclude-outage` / `--exclude-degraded` filters that can never break selection, ranking, or exit codes. Health is published in `models.json` and `select.json` `explanations.<tier>`; it never touches BPE/Pareto or AA `speed_tps`.

</domain>

<decisions>
## Implementation Decisions

### Health storage & status fetch
- Health is stored at snapshot level: `SnapshotMetadata.health` map keyed by bare model id, with status provenance (`status_source`, `fetched_at`, upstream `stale`); per-model health is a published projection resolved at selection/publication time. Stays additive on `SNAPSHOT_SCHEMA_VERSION=4`; `diff` capability fields untouched. — **Reversibility:** costly — persisted in every snapshot on disk/cache and in published artifacts; moving to per-model later would need a migration of stored snapshots.
- Fresh fetch of the status feed per run, no cross-run cache; record `fetched_at` and upstream `stale`, never block the snapshot. A labelled TTL cache is an optional later additive optimisation. — Reversibility: reversible.

### Health UX
- Add a Health column to the `--explain` select table (consistent with the Phase 2 capability columns).

### Decided autonomously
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

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ingest/http.py` `client_scope`/`get_json` (project User-Agent, 10 s timeout) for the unauthenticated status GET.
- `SnapshotMetadata` (`ingest/models.py`) already carries `sources` provenance and `benchmark_source`; health metadata extends the same pattern.
- `merge_catalogue_metadata` / `create_snapshot` (`ingest/snapshot.py`) are the single merge/build seams.
- `engine/criteria.py` reason helpers + `engine/tiers.py::_apply_filters` are the two filter paths to extend (same helper, Phase 2 precedent).
- `formatters/select.py::explain_tiers`, `formatters/table.py` and `scripts/optimizer_issue/common.py` are the projection seams.

### Established Patterns
- Best-effort ingestion returning `{}`/`None` on any error (`fetch_models_dev`) with a warning, never raising.
- Tri-state upstream data as `bool | None` / `str` passthrough with `"unknown"` default.
- Fail-closed for safety gates, fail-open-but-labelled for health (deliberate asymmetry).
- Additive published JSON under `schema_version: 1`; snapshot stays v4.

### Integration Points
- `ingest/status.py` (new) → `SnapshotMetadata.health` → per-model projection → `explanations.health` + `models.json` rows.
- `SelectionCriteria` `exclude_outage`/`exclude_degraded` → CLI parser → `_apply_filters` + `exclusion_reasons` → `excluded[].reasons` and settings echo.
- `formatters/table.py` Health column.

</code_context>

<specifics>
## Specific Ideas

No specific requirements beyond the roadmap success criteria and REQ-004/REQ-005; open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

- Labelled local-CLI TTL cache for the status feed (only if ever needed; never in the published path).
- Settings-aware `diff` narrative for health-driven exclusions.

</deferred>
