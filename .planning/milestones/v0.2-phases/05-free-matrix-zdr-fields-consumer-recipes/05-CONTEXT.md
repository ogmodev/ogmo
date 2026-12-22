# Phase 5: Free-Matrix ZDR Fields & Consumer Recipes - Context

**Gathered:** 2026-12-21
**Status:** Ready for planning

<domain>
## Phase Boundary

Replace the workflow `jq` loop with a typed Python builder that emits a bare-array `free-matrix.json` whose rows carry clean per-model ZDR fields, and add verified copy-paste `jq` recipes that turn published `select.json` / `free-matrix.json` picks into OpenCode agent and fallback configurations.

</domain>

<decisions>
## Implementation Decisions

### ZDR semantics
- `zdr_eligible` is the tri-state passthrough of the model's published `privacy.zdr` (`true` only when proven zero-retention, `false` when published as not-ZDR, `null` when unknown). It is never coerced and never composite-inferred; `trains_on_data`, `retention_days` and `limited_regions` carry the rest of the picture so consumers can apply their own policy. The `select(.zdr_eligible == true)` recipe therefore returns exactly the proven-ZDR rows. (User resumed without overriding the recommendation → recorded as delegated.)
- A failed `select` for a flag combo keeps `label`/`flags` and exposes every ZDR field plus `model_id` as `null` — never the `"Error"`/`"None"` sentinels.

### Builder & shape
- Typed Python builder at `scripts/build_free_matrix.py` (new); the workflow invokes it instead of the inline `jq` loop and validates its output.
- `free-matrix.json` stays a bare JSON array; one row per flag combo as today (4 combos: default, allow free training, allow global region, both).
- ZDR data comes from the existing catalogue `privacy` per model — no new ingest.

### Recipes & docs
- Recipes live in `docs/how-to/consume-published-json.md` (extend the existing consumer doc).
- Implement exactly the required recipes plus the two config forms: agent `fallback_models` chain (primary first, fallbacks in order), ZDR-only filter, OpenCode v2 plugin-options form and v1 `agent` config form.
- Recipes are verified verbatim in tests with `jq` against fixture artifacts.

### Decided autonomously
- [Builder] Q: "Where does the typed builder live?" → Selected: "scripts/build_free_matrix.py replacing the inline jq loop" — one script.
- [Rows] Q: "What is one row?" → Selected: "one row per flag combo, preserving label/flags, plus ZDR fields" — row generator.
- [ZDR source] Q: "Where does ZDR data come from?" → Selected: "existing catalogue privacy per model" — existing fields.
- [Shape] Q: "Does free-matrix.json change envelope?" → Selected: "no — stays a bare JSON array" — no envelope.
- [Failure rows] Q: "What happens when select fails?" → Selected: "label/flags kept; ZDR fields and model_id null" — row builder.
- [Recipes] Q: "How are recipes verified?" → Selected: "copy-paste jq run verbatim in tests against fixture artifacts" — docs tests.

### the agent's Discretion
- Exact module structure inside `scripts/build_free_matrix.py` (functions, CLI flags) and how the workflow validates its output.
- Where the v2 and v1 config-form recipes are placed within the consumer doc.
- Whether any additional illustrative recipe is included beyond the required set.
- Test fixture shape for the free-matrix rows.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `scripts/optimizer_issue/common.py` already builds `models.json` rows and carries `_tier_parts` / `_short_model_id` helpers.
- `scripts/optimizer_issue/analysis.py::_render_free_matrix_section` renders the matrix table and Mermaid graph from `{label, flags, model_id}` rows.
- `NormalizedModel.privacy` (`Privacy.zdr` / `trains_on_data` / `retention_days` / `limited_regions`) is the ZDR source.
- `select --format json` (per flag combo) is the existing per-row data source; `engine/tiers.py` already handles free picks.

### Established Patterns
- Ingest and scripts tolerate unknown upstream shapes; sentinels are banned from published fields.
- Published artifacts are additive and validated (`jq -e` gates in the workflow).
- Docs recipes are plain Markdown code blocks in `docs/how-to/`.

### Integration Points
- `.github/workflows/run-optimizer.yml:354-370` jq loop → builder invocation → `out/free-matrix.json` → `render_optimizer_issue.py --free-matrix-json` → site copy.
- `docs/how-to/consume-published-json.md` → recipes.

</code_context>

<specifics>
## Specific Ideas

No specific requirements beyond the roadmap success criteria and REQ-008; open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>
