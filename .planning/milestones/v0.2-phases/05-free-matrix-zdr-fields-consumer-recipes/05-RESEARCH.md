# Phase 5: Free-Matrix ZDR Fields & Consumer Recipes - Research

**Researched:** 2026-12-21
**Domain:** Typed build-script emitter for a published bare-array JSON artifact + copy-paste `jq` consumer recipes for OpenCode configs (Python 3.15 stdlib, existing selection engine, `jq`)
**Confidence:** HIGH for the builder seam, in-repo integration and row semantics; MEDIUM for the consumer-config recipe shapes (plugin-defined options, verified from plugin READMEs rather than the OpenCode core schema)

**Provenance key:** `[VERIFIED: path:lines]` = source-of-truth file opened this session (discrete values quoted verbatim); `[VERIFIED: prototype 2026-12-21]` = code executed against this repo's installed environment this session; `[CITED: url]` = official documentation or a prior planning artifact; `[ASSUMED]` = design judgment needing confirmation before it is locked.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions

#### ZDR semantics
- `zdr_eligible` is the tri-state passthrough of the model's published `privacy.zdr` (`true` only when proven zero-retention, `false` when published as not-ZDR, `null` when unknown). It is never coerced and never composite-inferred; `trains_on_data`, `retention_days` and `limited_regions` carry the rest of the picture so consumers can apply their own policy. The `select(.zdr_eligible == true)` recipe therefore returns exactly the proven-ZDR rows. (User resumed without overriding the recommendation → recorded as delegated.)
- A failed `select` for a flag combo keeps `label`/`flags` and exposes every ZDR field plus `model_id` as `null` — never the `"Error"`/`"None"` sentinels.

#### Builder & shape
- Typed Python builder at `scripts/build_free_matrix.py` (new); the workflow invokes it instead of the inline `jq` loop and validates its output.
- `free-matrix.json` stays a bare JSON array; one row per flag combo as today (4 combos: default, allow free training, allow global region, both).
- ZDR data comes from the existing catalogue `privacy` per model — no new ingest.

#### Recipes & docs
- Recipes live in `docs/how-to/consume-published-json.md` (extend the existing consumer doc).
- Implement exactly the required recipes plus the two config forms: agent `fallback_models` chain (primary first, fallbacks in order), ZDR-only filter, OpenCode v2 plugin-options form and v1 `agent` config form.
- Recipes are verified verbatim in tests with `jq` against fixture artifacts.

#### Decided autonomously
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

### Deferred Ideas (OUT OF SCOPE)
None.

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REQ-008 | `free-matrix.json` exposes clean per-model ZDR eligibility fields (`zdr_eligible`, `trains_on_data`, `retention_days`, `limited_regions`) via a typed Python builder replacing the `jq` loop in `run-optimizer.yml`; verified copy-paste `jq` recipes in `docs/` mapping `select.json` tiers/fallbacks to OpenCode v2 `agent` configs and `opencode-fallback` chains `[CITED: .planning/REQUIREMENTS.md:30]` | Builder seam and verified skeleton (§ Code Examples), tri-state projection (§ Architecture Patterns 1–2), workflow replacement + `jq -e` gate (§ Pattern 3), recipe set and verbatim-test harness (§ Patterns 4–5), failure/sentinel elimination (§ Pitfalls 1–3), validation map (§ Validation Architecture) |

</phase_requirements>

## Summary

Phase 5 replaces a four-iteration bash/`jq` loop in `run-optimizer.yml` with one typed Python script that reuses the product's own selection engine. Today the loop shells out to `select` per flag combo, reads `.tiers.free`, and stuffs `"Error"`/`"None"` strings into `model_id` `[VERIFIED: .github/workflows/run-optimizer.yml:354-370]`. The replacement is a thin composition that already exists in the CLI: `load_snapshot` → `effective_plan` → `plan_models`/`attach_health` → `select_tiers` `[VERIFIED: src/opencode_go_model_optimizer/cli.py:575-584]`. I executed that composition against `tests/fixtures/live_snapshot.json` this session and got four well-formed rows `[VERIFIED: prototype 2026-12-21]`, so the builder is a wiring job, not an engine change.

The second half of the phase is documentation-as-contract: four `jq` recipes (ordered fallback chain, ZDR-only free pick, OpenCode v2 plugin-options form, v1 `agent` config form) that must run verbatim in tests. The critical enabler is that `select.json`'s `fallbacks.<tier>` array is already primary-first `[VERIFIED: docs/reference/outputs.md:21]`, so the chain recipe is a projection of an existing field, not new engine output. The v2 form is `plugins[{package, options}]` `[CITED: https://opencode.ai/docs/config]`; the v1 form is the singular `agent` map `[CITED: https://opencode.ai/v1/docs/config]`; the named plugin for the v2 recipe is `opencode-runtime-fallback`, whose per-agent option is `agents.<name>.fallback_models` `[CITED: npmjs.com/package/opencode-runtime-fallback]`.

The main risk is not complexity but silent shape drift: a builder that drops `null` keys, coerces `zdr` with `//`, or reads ZDR out of `--explain` text would pass a naive test while re-introducing exactly the sentinel class SC2 bans. The design below removes that class structurally by projecting from the typed `Privacy` model and validating the published artifact with a type-aware `jq -e` gate.

**Primary recommendation:** implement `scripts/build_free_matrix.py` as a thin composition of the existing pipeline (`load_snapshot` → per-combo `plan_models`/`attach_health` → `select_tiers` → project `Privacy` onto a typed row), keep only a `jq -e` shape/type gate in the workflow, and make every docs recipe a marked `jq` block executed verbatim by pytest against checked-in fixture artifacts.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Free-matrix row generation | Build script (`scripts/build_free_matrix.py`, new) | Engine (`engine/tiers.py::select_tiers`, reused unchanged) | Consumer-facing build artifact lives in `scripts/` beside `render_optimizer_issue.py`; selection logic must not be reimplemented `[CITED: .planning/research/ARCHITECTURE.md:59]`. |
| ZDR projection | Build script (read `NormalizedModel.privacy`) | Data model (`ingest/models.py::Privacy`) | `Privacy` already carries `zdr`/`trains_on_data`/`retention_days`/`limited_regions` `[VERIFIED: src/opencode_go_model_optimizer/ingest/models.py:45-55]`; no new ingest. |
| Snapshot reading / plan resolution | Existing ingest helpers (`load_snapshot`, `plan_models`, `attach_health`, `effective_plan`) | — | Mirrors the CLI's own prep path exactly `[VERIFIED: src/opencode_go_model_optimizer/cli.py:579-583]`. |
| Artifact contract check | CI workflow (`run-optimizer.yml`) | `jq` | CONTEXT: the workflow validates the builder's output; `jq` is already a workflow dependency `[VERIFIED: .github/workflows/run-optimizer.yml:331]`. |
| Downstream rendering | Scripts (`scripts/optimizer_issue/analysis.py`) | — | The matrix table/Mermaid reads `{label, flags, model_id}` and ignores extra keys `[VERIFIED: scripts/optimizer_issue/analysis.py:42-63]`. |
| Consumer recipes | Docs (`docs/how-to/consume-published-json.md`) | Tests (verbatim `jq` execution) | Published JSON + recipes is the supported integration surface; no config mutation in this repo `[CITED: .planning/REQUIREMENTS.md:47]`. |
| Recipe verification | Tests (`pytest` + `bash` + `jq`) | Fixtures (`select.json`, `free-matrix.json`) | CONTEXT locked "copy-paste jq run verbatim in tests against fixture artifacts". |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.15 (`requires-python = ">=3.15"` `[VERIFIED: pyproject.toml:16]`; local 3.15.3) | Builder, tests | Project language; stdlib `argparse`/`json`/`dataclasses`/`pathlib` cover the whole builder. |
| Existing engine — `engine.tiers.select_tiers` | in-repo | Per-combo tier selection | Reusing it keeps the matrix honest with the CLI's picks; reimplementing free-tier ranking is the anti-pattern `[VERIFIED: src/opencode_go_model_optimizer/engine/tiers.py:284-289]`. |
| Existing ingest — `load_snapshot`, `plan_models`, `attach_health`, `effective_plan` | in-repo | Snapshot load + per-plan model prep | Exactly what the CLI does before selecting `[VERIFIED: src/opencode_go_model_optimizer/cli.py:579-583]` `[VERIFIED: src/opencode_go_model_optimizer/ingest/snapshot.py:86-97]`. |
| `Privacy` model | in-repo (pydantic 2.14.3) | Typed source of the four ZDR fields | The fields already exist with tri-state types; reading attributes (not text) structurally eliminates the `"Error"`/`"None"` sentinel class `[VERIFIED: src/opencode_go_model_optimizer/ingest/models.py:45-55]`. |
| `jq` | 1.8.2 local `[VERIFIED: jq --version 2026-12-21]`; preinstalled on `ubuntu-latest` (already used by the workflow `[VERIFIED: .github/workflows/run-optimizer.yml:331]`) | Docs recipes + workflow artifact gate | Already the consumer language; recipes must be runnable by consumers with stock `jq`. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 `[VERIFIED: uv run python -c ... 2026-12-21]` | Unit + recipe tests | Existing dev dependency; no new test framework. |
| pydantic | 2.14.3 `[VERIFIED: uv run python -c ... 2026-12-21]` | `Privacy`/`Snapshot` models | Already a runtime dependency; no new models required beyond an optional typed row. |
| `bash` + `subprocess` | system | Execute docs recipe blocks verbatim | The recipe blocks are shell snippets; running them through `bash -c` in a fixture directory is the only way to prove "verbatim". |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Importing `select_tiers` | Shelling out to `opencode-go-model-optimizer select` per combo (today's loop) | Subprocess round-trips, JSON text parsing, and re-introduces string sentinels; importing is typed, faster and testable in-process. |
| Reading `SelectionCriteria` directly | Re-parsing CLI args with `cli_parser.parse_args` | Arg-parser reuse guarantees flag parity but imports CLI plumbing into a script; explicit combo tuples are simpler. A test can assert the flags string equals the parsed booleans. |
| Typed row dataclass | Plain `dict` literals | A dataclass makes the required key set un-droppable; `dataclasses.asdict` preserves `None` values (never `exclude_none`). |
| Checked-in `.jq` gate file | Inline `jq -e` expression in YAML | An inline expression can only be tested through the workflow string; a `scripts/free_matrix_contract.jq` file can be executed by both CI and pytest. |

**Installation:** none — zero new runtime or dev dependencies (`pyproject.toml` unchanged).

**Version verification:** `jq --version` → 1.8.2; `python 3.15.3`; `pydantic 2.14.3`; `httpx 0.28.1`; `pytest 9.2.0` (all executed 2026-12-21). No npm package is installed by this repo in this phase.

## Package Legitimacy Audit

This phase **installs no external packages**. It adds one script using the Python standard library and existing in-repo modules, and documents one consumer-installed OpenCode plugin.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| `opencode-runtime-fallback` | npm | not checked (consumer-installed; not a repo dependency) | not checked | github.com/youngbinkim0/opencode-fallback (+ moonslayers fork) | `[ASSUMED]` provenance | Named in docs only; the recipe must pin a version and say it is third-party. |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none installed; the docs-only plugin recommendation is `[CITED: npmjs.com/package/opencode-runtime-fallback]` but not registry-audited by the legitimacy seam this session.

*No package is added to `pyproject.toml`; the Package Legitimacy Gate is not triggered for the repo.*

## Architecture Patterns

### System Architecture Diagram

```text
out/snapshot.json  (produced by the fetch step, validated by load_snapshot)
        │
        │ load_snapshot → effective_plan(plan) → plan_models + attach_health
        ▼
scripts/build_free_matrix.py
        │  for each of 4 combos: (label, flags, allow_global_region, allow_free_training)
        │    SelectionCriteria(plan, flags…)
        │    select_tiers(models, criteria)          ← existing engine, unchanged
        │    free_pick = selection.primary["free"]
        │    privacy  = snapshot model by full_id → .privacy
        ▼
out/free-matrix.json   (bare JSON array, 4 typed rows, None never dropped)
        │
        ├── jq -e type/shape gate in run-optimizer.yml
        ├──► render_optimizer_issue.py --free-matrix-json → analysis.md table + Mermaid
        └──► cp out/free-matrix.json out/site/free-matrix.json (published)
                     │
                     ▼
        docs/how-to/consume-published-json.md recipes
        select.json ──► ordered chain ──► OpenCode v1 agent form
                     └► plugin-options form
        free-matrix.json ──► select(.zdr_eligible == true) ──► ZDR-only model ids
                     │
                     ▼
            pytest extracts marked blocks and runs them verbatim with jq
```

### Recommended Project Structure

```text
scripts/
├── build_free_matrix.py          # NEW: typed row builder (replaces the jq loop)
└── free_matrix_contract.jq       # NEW (optional): shape/type gate shared by CI + tests
docs/how-to/
└── consume-published-json.md     # MOD: four marked, verbatim-tested recipes
tests/
├── test_build_free_matrix.py     # NEW: row shape, tri-state, failure rows, combos
├── test_consumer_recipes.py      # NEW: extracts marked doc blocks, runs them with jq
└── fixtures/recipe/
    ├── select.json               # NEW: plans.go tiers + fallbacks (3-element, 1-element, absent)
    └── free-matrix.json          # NEW: zdr true/false/null + failure row + null model_id
```

### Pattern 1: Typed row projection from the `Privacy` model

**What:** Every row is a typed object whose four ZDR fields are assigned from `NormalizedModel.privacy` attributes, not from CLI text.
**When to use:** Always, for every row.
**Example:**
```python
# Source: src/opencode_go_model_optimizer/ingest/models.py:45-55 (field names/types)
@dataclass(frozen=True)
class FreeMatrixRow:
    label: str
    flags: str
    model_id: str | None
    zdr_eligible: bool | None
    trains_on_data: bool | None
    retention_days: int | None
    limited_regions: bool | None

def _zdr_fields(privacy: Privacy | None) -> dict[str, Any]:
    """Tri-state passthrough; a missing privacy record is unknown, never False."""
    if privacy is None:
        return {
            "zdr_eligible": None,
            "trains_on_data": None,
            "retention_days": None,
            "limited_regions": None,
        }
    return {
        "zdr_eligible": privacy.zdr,            # never `or False`
        "trains_on_data": privacy.trains_on_data,
        "retention_days": privacy.retention_days,
        "limited_regions": privacy.limited_regions,
    }
```
`Privacy`'s declared fields are `trains_on_data: bool | None = None`, `retention_days: int | None = None  # None: "Not ZDR" or unknown`, `zdr: bool | None = None  # True only for "0 days"`, and `limited_regions: bool = False` `[VERIFIED: src/opencode_go_model_optimizer/ingest/models.py:45-55]`. Note the asymmetry: `limited_regions` is non-optional on the model, so when `privacy is None` the honest row value is `null`, not the model's `False` default (see Assumption A1).

### Pattern 2: Per-combo selection from one loaded snapshot

**What:** Load and resolve the snapshot once; rebuild the per-combo model list inside the loop so each combo is behaviourally identical to an independent CLI call.
**When to use:** For each of the four combos.
**Example:**
```python
# Source: src/opencode_go_model_optimizer/cli.py:575-584 (same prep sequence)
snap = load_snapshot(snapshot_path)
resolved_plan = effective_plan(snap.plan, plan, snap.models)
by_full_id = {m.full_id: m for m in snap.models}   # privacy is plan-independent
rows: list[FreeMatrixRow] = []
for label, flags, overrides in COMBOS:
    models = attach_health(plan_models(snap.models, resolved_plan), snap.metadata)
    criteria = SelectionCriteria(plan=resolved_plan, at=at or datetime.now(UTC), **overrides)
    try:
        selection = select_tiers(models, criteria)
    except (BenchmarksUnavailableError, CapabilityGateError):
        rows.append(_failure_row(label, flags))
        continue
    pick = selection.primary.get("free") or None
    picked = by_full_id.get(pick) if pick else None
    rows.append(FreeMatrixRow(label, flags, pick, **_zdr_fields(picked.privacy if picked else None)))
```
`select_tiers` returns `TierSelection` whose `primary` maps tier → `full_id` `[VERIFIED: src/opencode_go_model_optimizer/engine/tiers.py:284-289]`. `plan_models` deep-copies before applying the plan, and `attach_health` sets health by bare id, so looping over combos cannot leak state between rows `[VERIFIED: src/opencode_go_model_optimizer/ingest/snapshot.py:86-97]`.

### Pattern 3: Workflow replacement + type-aware `jq` gate

**What:** Delete the loop; invoke the builder; gate the artifact on keys *and* types.
**When to use:** In `run-optimizer.yml` where the loop lives today.
**Example:**
```yaml
          uv run python scripts/build_free_matrix.py \
            --snapshot out/snapshot.json \
            --plan "$OPTIMIZER_PLAN" \
            --output out/free-matrix.json
          jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null
```
```jq
# Source: authored + executed 2026-12-21 (jq 1.8.2); accepts valid rows, rejects sentinels
type == "array"
and length == 4
and all(.[];
  has("label") and has("flags") and has("model_id")
  and has("zdr_eligible") and has("trains_on_data")
  and has("retention_days") and has("limited_regions")
  and (.model_id | . == null or type == "string")
  and (.zdr_eligible | . == null or type == "boolean")
  and (.trains_on_data | . == null or type == "boolean")
  and (.retention_days | . == null or type == "number")
  and (.limited_regions | . == null or type == "boolean")
)
```
Executed against a mixed fixture: valid file → pass; `zdr_eligible: "Error"` → reject; dropped `limited_regions` → reject; `zdr_eligible: false` → pass; `retention_days: "None"` → reject `[VERIFIED: prototype 2026-12-21]`.

### Pattern 4: Marked docs blocks as executable contract

**What:** Recipes in the consumer doc are ordinary fenced `bash` blocks preceded by an HTML-comment marker; the test extracts and executes them verbatim.
**When to use:** For every recipe that must be verified.
**Example:**
````markdown
Download the artifacts first (they keep their published names):

```bash
curl -O https://ogmo.dev/ogmo/select.json
```

<!-- recipe: fallback-chain -->
```bash
jq -c '.plans.go.fallbacks.heavy // []' select.json
```
````
```python
# Source: authored for this research
_RECIPE = re.compile(
    r"<!-- recipe: (?P<name>[a-z0-9-]+) -->\n```bash\n(?P<code>.*?)```",
    re.DOTALL,
)
```
Keeping the `curl` line outside the marked block is what lets the recipe run verbatim offline; the fixture directory provides `select.json` and `free-matrix.json` under those exact names.

### Pattern 5: The four recipes (verified shapes)

**What:** The required recipe set, each a complete pipeline.
**When to use:** In `docs/how-to/consume-published-json.md`.

```bash
# 1. Ordered fallback chain for one tier (primary first, then successors)
jq -c '.plans.go.fallbacks.heavy // []' select.json

# 2. v1 agent config form (singular `agent`; read by the fallback plugin)
jq '{agent: {build: {model: .plans.go.tiers.heavy,
                    fallback_models: (.plans.go.fallbacks.heavy // [])}}}' select.json

# 3. OpenCode v2 plugin-options form (named plugin: opencode-runtime-fallback)
jq '{plugins: [{package: "opencode-runtime-fallback",
                options: {agents: {build: {
                  fallback_models: (.plans.go.fallbacks.heavy // [])}}}}]}' select.json

# 4. ZDR-only free picks (tri-state-safe: never `select(.zdr_eligible)`)
jq -r '.[] | select(.zdr_eligible == true) | .model_id' free-matrix.json
```
All four were executed against fixture artifacts this session: the chain printed `["opencode-go/alpha","opencode-go/delta","opencode-go/epsilon"]`, both config forms parsed as JSON with the same primary/chain, and the ZDR filter returned exactly the two `true` rows while excluding `false` and `null` rows `[VERIFIED: prototype 2026-12-21]`.

OpenCode V2 config uses the plural `agents` map and a `plugins` array whose entries may be `{ "package": …, "options": { … } }` `[CITED: https://opencode.ai/docs/config]`. OpenCode V1 config uses the singular `agent` map and a `plugin` array of strings `[CITED: https://opencode.ai/v1/docs/config]`. The fallback plugin named for recipe 3 publishes exactly `options.agents.<name>.fallback_models` (and a global `options.fallback_models`) `[CITED: npmjs.com/package/opencode-runtime-fallback]`, and still reads legacy `agent.<name>.fallback_models` on v2 hosts `[CITED: github.com/youngbinkim0/opencode-fallback]`.

### Anti-Patterns to Avoid
- **Shelling out to the CLI and parsing text:** re-creates the sentinel class the phase exists to delete.
- **Reading ZDR from `explanations`:** requires `--explain`, duplicates snapshot data, and pulls the row through formatter text.
- **`jq //` or truthiness on tri-state fields:** `false // x` yields `x`; `select(.zdr_eligible != false)` includes `null`, and `select(.zdr_eligible // true)` includes everything. Bare `select(.zdr_eligible)` happens to work only because jq has exactly two falsy values (`false`, `null`) — it silently accepts any non-empty string if a bug ever writes one. Always `== true`.
- **`exclude_none=True` anywhere in the row dump:** drops the keys SC1/SC2 require on failure rows.
- **Coercing unknown to `false`/`true`:** `zdr_eligible: null` means unknown; a boolean claims knowledge the upstream did not publish.
- **Blending plugins in one recipe:** name the one plugin the options shape belongs to.
- **Wrapping the bare array in an envelope:** explicitly forbidden by CONTEXT and prior research.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Tier selection per flag combo | A second copy of free-tier ranking / filters | `engine.tiers.select_tiers` | Divergence between matrix and CLI picks would be silent; the engine is already tested. |
| Privacy parsing | Regex/string parsing of `privacy` notes | `NormalizedModel.privacy` (`Privacy`) | Typed tri-state fields already exist; parsing text re-introduces sentinels. |
| Plan resolution | Custom allowance lookup | `effective_plan` + `plan_models` | Mirrors the CLI exactly `[VERIFIED: src/opencode_go_model_optimizer/ingest/models.py:256-260]`. |
| JSON escaping in recipes | Python string interpolation into shell | `jq` itself | Model ids are upstream data; keeping them inside `jq` avoids shell injection. |
| Schema validation | A JSON-Schema validator here | Phase 6 (REQ-007) / the `jq` type gate | Schemas freeze last, after this emitter shape; building a validator now duplicates Phase 6. |
| Docs test harness | A custom Markdown runner | `pytest` + `re` + `subprocess(["bash","-c",…])` | The stdlib is enough; one regex marker convention is the whole harness. |

**Key insight:** every piece of this phase already has a typed owner in the repo or a stock tool (`jq`); the only genuinely new code is the row projection and the docs marker convention.

## Runtime State Inventory

> This is a data-shape migration of a published artifact (not a rename), so the same five categories are answered explicitly.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Published `out/site/free-matrix.json` on Pages and inside the 1-day `docs-site` artifact carries `{"label","flags","model_id"}` rows, where `model_id` may be the strings `"Error"`/`"None"` `[VERIFIED: .github/workflows/run-optimizer.yml:354-370]`. It is regenerated on every run; no database or migration. External consumers may have cached it: new keys are additive, but `model_id` changes from sentinel string to `null` on failure rows. | Code edit only; document the `model_id: null` change in `docs/reference/outputs.md`. |
| Live service config | None — Pages serves the uploaded static artifact; no external service embeds the row shape. | None. |
| OS-registered state | None. | None. |
| Secrets/env vars | None. No new secrets; recipes contain no credentials. | None. |
| Build artifacts | `out/free-matrix.json` is per-run and ephemeral; no checked-in free-matrix fixture exists to migrate (tests will add new fixtures). `analysis.md` renders rows but ignores the new keys. | None beyond the renderer null-handling fix (Pitfall 4). |

**Canonical question:** after every file is updated, what runtime systems still have the old shape? Only externally cached copies of the published JSON; the repo's own artifact is rebuilt every run.

## Common Pitfalls

### Pitfall 1: Sentinel re-entry through text parsing
**What goes wrong:** The builder reads `select --format json` output and a missing/erroring pick becomes `"None"`/`"Error"` again, or an unknown ZDR value is stringified.
**Why it happens:** The current loop's `jq -r '.tiers.free // "None"'` uses `//`, which treats `""` as absent and substitutes a string `[VERIFIED: .github/workflows/run-optimizer.yml:360]`.
**How to avoid:** Call `select_tiers` in-process; map `selection.primary.get("free") or None`; project from `Privacy` attributes; dump with `json.dump` (no `exclude_none`).
**Warning signs:** Any string type in a ZDR field; `jq -e` gate rejecting types.

### Pitfall 2: `jq //` and truthiness on tri-state values
**What goes wrong:** `select(.zdr_eligible // true)` includes every row; `select(.zdr_eligible != false)` includes `null`.
**Why it happens:** `//` treats both `false` and `null` as absent.
**How to avoid:** Always `== true` for ZDR eligibility; only use `// []` where the left side is an array.
**Warning signs:** The ZDR-only recipe returns a row whose `zdr_eligible` is `null`. Executed proof on jq 1.8.2: for `[true,false,null]`, `select(.z == true)` → `[true]`; `select(.z != false)` → `[true,null]`; `select(.z // true)` → `[true,false,null]` `[VERIFIED: jq probe 2026-12-21]`.

### Pitfall 3: Dropping `null` keys on serialization
**What goes wrong:** Failure rows lose `zdr_eligible`/`model_id` entirely, breaking SC1/SC2.
**Why it happens:** Habitual `exclude_none=True` from the published-JSON codebase — `rank.json` dumps with `exclude_none`, which is why `models.json` capabilities project per field across snapshot → rank → explanation `[CITED: .planning/STATE.md:93]`.
**How to avoid:** A frozen dataclass + `dataclasses.asdict`, or explicit dict literals with every key; a test asserts the exact key set on a failure row.
**Warning signs:** `jq '.[] | keys'` differing between success and failure rows.

### Pitfall 4: Downstream renderer printing the literal `None`
**What goes wrong:** `analysis.md` renders `row.get("model_id", "None")`; with the key present and `null`, it prints `` `None` `` in the table `[VERIFIED: scripts/optimizer_issue/analysis.py:47]`.
**Why it happens:** `.get(key, default)` returns the stored `None`, not the default.
**How to avoid:** Change the renderer to `row.get("model_id") or "-"` (and keep `_short_model_id(r.get("model_id") or "None")` for the graph) with a test row carrying `model_id: null`.
**Warning signs:** A literal `None` in the rendered analysis page.

### Pitfall 5: Criteria drift between the flags string and the criteria object
**What goes wrong:** A row labelled `--allow-global-region` is built with the wrong booleans.
**Why it happens:** Two representations of the same combo (display string + overrides dict).
**How to avoid:** One `COMBOS` tuple with both, plus a test that `cli_parser.parse_args(["select", *shlex.split(flags)])` yields exactly the override booleans.
**Warning signs:** Two rows with identical picks where the flags differ.

### Pitfall 6: Reusing mutated models across combos
**What goes wrong:** Price-basis or health mutation from combo 1 leaks into combo 2's selection.
**Why it happens:** `apply_price_basis` copies only models with multipliers; some paths return the original objects `[VERIFIED: src/opencode_go_model_optimizer/engine/pricing.py:207-236]`.
**How to avoid:** Re-run `plan_models` (deep copy) + `attach_health` inside the loop, exactly like independent CLI invocations.
**Warning signs:** Row values change when the combo order is permuted.

### Pitfall 7: Treating an empty free pick as success with a sentinel
**What goes wrong:** A snapshot with no free model yields `""` from `primary["free"]`, which a naive projection writes as `""` or `"None"`.
**Why it happens:** `_allocate_tiers` fills every standard tier with `""` `[VERIFIED: src/opencode_go_model_optimizer/engine/tiers.py:271-273]`.
**How to avoid:** `pick = selection.primary.get("free") or None`; verified with a handcrafted snapshot (benchmarked paid, no free) which returned `''` `[VERIFIED: prototype 2026-12-21]`.

### Pitfall 8: Recipes that only work online
**What goes wrong:** The doc block starts with `curl`, so the verbatim test either hits the network or cannot run.
**Why it happens:** Recipes are written for humans first.
**How to avoid:** Put download commands outside the marked block; marked blocks operate on local filenames `select.json`/`free-matrix.json`.

## Code Examples

### Verified builder skeleton (executed against the live fixture)
```python
# Source: composed from src/opencode_go_model_optimizer/cli.py:575-584 and executed 2026-12-21
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from opencode_go_model_optimizer.engine.criteria import SelectionCriteria
from opencode_go_model_optimizer.engine.tiers import (
    BenchmarksUnavailableError,
    CapabilityGateError,
    select_tiers,
)
from opencode_go_model_optimizer.ingest.models import Privacy, effective_plan
from opencode_go_model_optimizer.ingest.snapshot import attach_health, load_snapshot, plan_models

COMBOS: tuple[tuple[str, str, dict[str, Any]], ...] = (
    ("Default (no training, region locked)", "", {}),
    ("Allow free training", "--allow-free-training", {"allow_free_training": True}),
    ("Allow global region", "--allow-global-region", {"allow_global_region": True}),
    (
        "Allow both (CI setting)",
        "--allow-global-region --allow-free-training",
        {"allow_global_region": True, "allow_free_training": True},
    ),
)


@dataclass(frozen=True)
class FreeMatrixRow:
    label: str
    flags: str
    model_id: str | None
    zdr_eligible: bool | None
    trains_on_data: bool | None
    retention_days: int | None
    limited_regions: bool | None


def _zdr_fields(privacy: Privacy | None) -> dict[str, Any]:
    if privacy is None:
        return dict.fromkeys(
            ("zdr_eligible", "trains_on_data", "retention_days", "limited_regions")
        )
    return {
        "zdr_eligible": privacy.zdr,
        "trains_on_data": privacy.trains_on_data,
        "retention_days": privacy.retention_days,
        "limited_regions": privacy.limited_regions,
    }


def build_rows(snapshot_path: Path, plan: str, *, at: datetime | None = None) -> list[FreeMatrixRow]:
    snap = load_snapshot(snapshot_path)
    resolved = effective_plan(snap.plan, plan, snap.models)
    by_full_id = {m.full_id: m for m in snap.models}
    rows: list[FreeMatrixRow] = []
    for label, flags, overrides in COMBOS:
        models = attach_health(plan_models(snap.models, resolved), snap.metadata)
        criteria = SelectionCriteria(plan=resolved, at=at or datetime.now(UTC), **overrides)
        try:
            selection = select_tiers(models, criteria)
        except (BenchmarksUnavailableError, CapabilityGateError):
            rows.append(FreeMatrixRow(label, flags, None, **_zdr_fields(None)))
            continue
        pick = selection.primary.get("free") or None
        picked = by_full_id.get(pick) if pick else None
        rows.append(
            FreeMatrixRow(label, flags, pick, **_zdr_fields(picked.privacy if picked else None))
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--plan", default="go")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--at", type=datetime.fromisoformat, default=None)
    args = parser.parse_args(argv)
    rows = [asdict(row) for row in build_rows(args.snapshot, args.plan, at=args.at)]
    text = json.dumps(rows, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0
```
Executed result on `tests/fixtures/live_snapshot.json` (all four combos picked `opencode-go/sierra-free`): `zdr_eligible: false`, `trains_on_data: false`, `retention_days: null`, `limited_regions: true` `[VERIFIED: prototype 2026-12-21]`.

### Failure and empty-pick rows (executed)
```python
# Source: executed 2026-12-21 with tests/factories.make_model/write_snapshot
# 1) no AA-benchmarked paid model  -> BenchmarksUnavailableError -> all-null row
# 2) benchmarked paid, no free     -> primary["free"] == ""       -> model_id None
# 3) free model without privacy   -> pick present, privacy None  -> ZDR fields None
```
Observed: `error row: BenchmarksUnavailableError`, `pick: ''`, `pick: 'opencode-go/free-a'` `[VERIFIED: prototype 2026-12-21]`.

### Workflow diff (target)
```yaml
# Source: replacing .github/workflows/run-optimizer.yml:354-370
          uv run python scripts/build_free_matrix.py \
            --snapshot out/snapshot.json \
            --plan "$OPTIMIZER_PLAN" \
            --output out/free-matrix.json
          jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null
```
The downstream consumers need no change: `render_optimizer_issue.py --free-matrix-json` and `cp out/free-matrix.json out/site/free-matrix.json` stay as-is `[VERIFIED: .github/workflows/run-optimizer.yml:386,403]`.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Bash `jq` loop shelling out per combo, `"Error"`/`"None"` sentinels | Typed Python builder importing the engine, tri-state `null` | This phase | Testable in-process; no sentinel class; failure rows carry the same keys. |
| Free-matrix rows `{label, flags, model_id}` | `+ zdr_eligible, trains_on_data, retention_days, limited_regions` | This phase | Consumers can filter on ZDR without cross-joining `models.json`. |
| OpenCode V1 `agent`/`plugin` config | V2 `agents`/`plugins` (object form carries options) | OpenCode v2 | Recipes must show both forms; V1 remains read by the fallback plugin. |
| `select(.zdr)` or `//` idioms | `select(.zdr_eligible == true)` | This phase | Tri-state-safe; executed proof in Pitfall 2. |

**Deprecated/outdated:**
- `"Error"`/`"None"` in `model_id`: removed by this phase (CONTEXT locked null).
- Trusting `jq //` for boolean fields: documented trap.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | When a picked model has no `privacy` record, `limited_regions` is `null` rather than `Privacy`'s `False` default | Pattern 1 | A consumer filtering `limited_regions == false` would treat "unknown" as "not limited"; `null` is the honest choice but the roadmap does not mandate it. |
| A2 | The v2 recipe names `opencode-runtime-fallback` with `options.agents.<name>.fallback_models` | Pattern 5 | Plugin options are not an OpenCode core contract; a plugin release could rename them and the docs recipe would mislead. |
| A3 | The v1 `agent.<name>.fallback_models` form remains supported on v2 hosts | Pattern 5 | Verified from the plugin README, not OpenCode core; if dropped, the v1 recipe only works on v1 hosts. |
| A4 | The config recipes pass the full `fallbacks.<tier>` chain (primary first) as `fallback_models`, matching SC3's "primary model first followed by its fallbacks"; the plugin de-duplicates the primary | Pattern 5 | If the plugin treats the list as strictly successors, the primary is redundant but harmless; if SC3 intended `[1:]`, the exact recipe text differs. |
| A5 | No external consumer depends on the `"Error"`/`"None"` `model_id` strings | Runtime State Inventory | We can grep this repo only; an external dashboard could display the old strings. Additive keys are safe, the sentinel→null change is observable. |
| A6 | Both an exception and an empty free pick produce a failure row (nulls), not a non-zero builder exit | Pattern 2 | If the workflow should fail on total failure, the exit-code policy differs; a `--strict` flag can cover it. |
| A7 | Recipe blocks read local `select.json`/`free-matrix.json` filenames (downloaded in prose) so they run verbatim offline | Pattern 4 | If docs keep `curl` inside blocks, the verbatim test cannot run without network or stubs. |

## Open Questions (RESOLVED)

1. **Which tier and agent name the recipes use?**
   - What we know: `fallbacks.<tier>` is primary-first for any tier; the plugin examples use `build` and `coder`.
   - What's unclear: whether `heavy`/`build` or a neutral `balanced`/`my-agent` reads better.
   - Recommendation: use `heavy` + `build` in both config forms so the test can assert they agree; state that any tier/agent works.
   - **Resolved:** adopted — plan 05-03 uses `heavy` + `build` and the doc says any tier or agent name works.

2. **Should the chain recipe and config forms use the full chain or `[1:]` successors?**
   - What we know: SC3 says the chain recipe lists primary first; the plugin reads `agents.<name>.fallback_models` and unshifts the primary only if absent.
   - What's unclear: whether "fallback_models" in SC3 refers to the chain array or the config field.
   - Recommendation: full chain everywhere (`// []`), because it satisfies SC3 literally and the plugin de-dups; document the alternative in one sentence.
   - **Resolved:** adopted — the recipes pass the full primary-first chain and the doc notes the `[1:]` alternative.

3. **Should the analysis page show ZDR columns in the free-matrix table?**
   - What we know: the renderer ignores extra keys today `[VERIFIED: scripts/optimizer_issue/analysis.py:42-63]`.
   - What's unclear: whether visibility of ZDR is desired in the issue.
   - Recommendation: out of scope; only fix the `model_id: null` display (Pitfall 4) to keep the phase minimal.
   - **Resolved:** adopted — plan 05-02 only makes the null `model_id` display honest; no ZDR columns are added to the analysis table.

4. **Should the builder exit non-zero when every combo fails?**
   - What we know: today's loop never fails the step; SC2 treats failure rows as valid output.
   - What's unclear: whether a totally-failed matrix should block publish.
   - Recommendation: default exit 0 with four null rows; add `--strict` only if the planner wants the gate.
   - **Resolved:** adopted — the builder always exits 0 and a failed combo is a null row (plan 05-01 task 3); no `--strict` flag is added.

5. **Inline `jq -e` or a checked-in `.jq` file?**
   - What we know: the workflow validates the output per CONTEXT.
   - What's unclear: whether a checked-in file is acceptable under `scripts/`.
   - Recommendation: checked-in `scripts/free_matrix_contract.jq` so pytest and CI execute the same bytes.
   - **Resolved:** adopted — plan 05-02 checks in `scripts/free_matrix_contract.jq` and both CI and pytest run it.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| Python | Builder/tests | ✓ | 3.15.3 (`>=3.15` required) | — |
| uv | Test/lint runner | ✓ | 0.14.0 | `python -m pytest` in an existing venv |
| jq | Recipes + workflow gate | ✓ | 1.8.2 | Skip recipe tests with an explicit reason if absent locally; CI `ubuntu-latest` provides it |
| bash | Executing marked recipe blocks | ✓ | system | Run `jq` directly if blocks are single commands |
| OpenCode runtime | Not needed — docs only | ✗ | — | Config forms are validated structurally (JSON parse + shape), not by launching OpenCode |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** OpenCode runtime is intentionally absent; the phase never launches it (no config mutation in this repo `[CITED: .planning/REQUIREMENTS.md:47]`).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (`pythonpath = ["."]`, markers `live`, `browser`) `[VERIFIED: pyproject.toml:49-54]` |
| Quick run command | `uv run pytest tests/test_build_free_matrix.py tests/test_consumer_recipes.py -x` |
| Full suite command | `uv run pytest` (CI runs `uv run pytest --cov=opencode_go_model_optimizer --cov-report=term-missing` `[VERIFIED: .github/workflows/ci.yml:45]`) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REQ-008 / SC1a | Four rows, bare array, every row has the 7 keys incl. failure rows | unit | `uv run pytest tests/test_build_free_matrix.py::test_rows_shape -x` | ❌ Wave 0 |
| REQ-008 / SC1b | `zdr_eligible` is `True`/`False`/`None` passthrough, never coerced | unit | `uv run pytest tests/test_build_free_matrix.py::test_tristate_passthrough -x` | ❌ Wave 0 |
| REQ-008 / SC1c | `jq` loop gone from `run-optimizer.yml`; builder invoked; gate present | contract | `uv run pytest tests/test_build_free_matrix.py::test_workflow_uses_builder -x` | ❌ Wave 0 |
| REQ-008 / SC2 | Failure rows are all-null; no `"Error"`/`"None"` string in any ZDR field | unit | `uv run pytest tests/test_build_free_matrix.py::test_failure_rows_are_null -x` | ❌ Wave 0 |
| REQ-008 / SC3a | Chain recipe lists primary first then fallbacks in order | integration | `uv run pytest "tests/test_consumer_recipes.py::test_recipe_verbatim[fallback-chain]" -x` | ❌ Wave 0 |
| REQ-008 / SC3b | ZDR-only recipe returns only `zdr_eligible == true` rows | integration | `uv run pytest "tests/test_consumer_recipes.py::test_recipe_verbatim[zdr-only]" -x` | ❌ Wave 0 |
| REQ-008 / SC4 | v2 plugin-options and v1 agent forms both parse from the same `select.json` tiers | integration | `uv run pytest "tests/test_consumer_recipes.py::test_recipe_verbatim" -x` | ❌ Wave 0 |
| REQ-008 / regression | Renderer handles `model_id: null` without printing `None` | unit | `uv run pytest tests/test_render_issue.py -x` | ✅ (extend) |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_build_free_matrix.py tests/test_consumer_recipes.py -x`
- **Per wave merge:** `uv run pytest`
- **Phase gate:** full suite green plus `uv run ruff check` before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_build_free_matrix.py` — builder unit/contract tests (all SC1/SC2 behaviors + workflow text)
- [ ] `tests/test_consumer_recipes.py` — marker extraction + verbatim `bash`/`jq` execution + per-recipe assertions
- [ ] `tests/fixtures/recipe/select.json` — plans.go tiers/fallbacks: 3-element chain, 1-element chain, absent fallbacks
- [ ] `tests/fixtures/recipe/free-matrix.json` — `zdr_eligible` true/false/null, `model_id: null` failure row, `trains_on_data` true beside `zdr` true
- [ ] `scripts/free_matrix_contract.jq` (if the checked-in-gate option is chosen)
- [ ] `jq` guard: `pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")` (jq is present locally and in CI)

## Security Domain

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth surface changes. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | no | No permissions changes. |
| V5 Input Validation | yes | `load_snapshot` validates the snapshot payload before returning `[VERIFIED: src/opencode_go_model_optimizer/ingest/snapshot.py:371-374]`; the `jq -e` gate validates the published artifact's key set and types; recipes quote jq programs and never interpolate upstream strings into shell. |
| V6 Cryptography | no | No crypto; nothing hand-rolled. |

### Known Threat Patterns for this stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Shell injection through copy-paste recipes (model ids are upstream data) | Tampering / Elevation | Keep model ids inside the `jq` program; never `eval`, never unquoted `$model` in the shell; jq outputs JSON-escaped text. |
| Tri-state coercion (`//`, truthiness, `!= false`) silently widening the ZDR filter | Information disclosure (wrong trust decision) | Always `select(.zdr_eligible == true)`; documented trap with executed proof. |
| Sentinel strings masquerading as data | Spoofing / Tampering | Typed projection from `Privacy`; type-aware gate rejects strings in ZDR fields. |
| Null-dropping hides failure rows | Repudiation (silent absence) | Explicit dataclass with all keys; test asserts key equality across success/failure rows. |
| Third-party plugin supply chain in docs | Tampering | Name one plugin, say it is third-party, pin a version, and avoid blending plugins; never install from this repo. |
| Malicious snapshot / huge payload | Denial of service | Existing `load_snapshot` validation; the builder reads only typed fields and writes bounded rows. |

## Sources

### Primary (HIGH confidence)
- Repo files opened this session: `.github/workflows/run-optimizer.yml:1-429`, `src/opencode_go_model_optimizer/{cli.py,cli_parser.py,ingest/models.py,ingest/snapshot.py,engine/{tiers,criteria,pricing,pareto,diff}.py,formatters/{select,markdown}.py}`, `scripts/optimizer_issue/{common,analysis}.py`, `scripts/render_optimizer_issue.py`, `docs/{how-to/consume-published-json.md,how-to/enforce-privacy.md,reference/outputs.md}`, `tests/{conftest.py,factories.py,test_cli.py,test_docsify_pages.py,test_render_issue.py}`, `pyproject.toml`, `.planning/{CONTEXT,REQUIREMENTS,ROADMAP,STATE}.md`, `.planning/research/{SUMMARY,FEATURES,PITFALLS,STACK,ARCHITECTURE}.md`.
- Executed this session: builder prototype against `tests/fixtures/live_snapshot.json`; failure/empty-pick/no-privacy prototypes via `tests/factories`; jq tri-state probes on 1.8.2; `jq -e` gate accept/reject matrix; all four recipe pipelines on fixture artifacts.

### Secondary (MEDIUM confidence)
- OpenCode V2 configuration docs — `plugins` object form, `agents` plural: <https://opencode.ai/docs/config>
- OpenCode V1 configuration docs — `agent` singular, `plugin` string array: <https://opencode.ai/v1/docs/config>
- Fallback plugin options (`agents.<name>.fallback_models`, global `fallback_models`, legacy `agent.<name>.fallback_models`): <https://www.npmjs.com/package/opencode-runtime-fallback> and <https://github.com/youngbinkim0/opencode-fallback> (via web search, not fetched in full).

### Tertiary (LOW confidence)
- Exact npm version/age/downloads of `opencode-runtime-fallback` — not audited by the legitimacy seam this session; the recipe should pin a version at write time.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; all reused modules opened and executed.
- Architecture: HIGH — the builder is a direct copy of the CLI prep path; the prototype produced valid rows from the real fixture.
- Row/ZDR semantics: HIGH — `Privacy` fields read verbatim; tri-state behavior executed for true/false/null and missing privacy.
- Workflow/testing integration: HIGH — the loop, gate, consumers and test conventions are all in-repo and quoted.
- Recipes: MEDIUM — the `jq` pipelines execute, but the plugin option shapes are plugin-defined (READMEs), not OpenCode core contracts.

**Research date:** 2026-12-21
**Valid until:** 2027-01-20 for the in-repo seams (stable); re-check the `opencode-runtime-fallback` option shape before editing the recipe if more than ~30 days have passed.
