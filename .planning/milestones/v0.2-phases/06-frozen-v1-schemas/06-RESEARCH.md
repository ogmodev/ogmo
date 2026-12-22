# Phase 6: Frozen v1 Schemas - Research

**Researched:** 2026-12-22
**Domain:** Pydantic-generated JSON Schema (Draft 2020-12) for three published JSON artifacts, plus a pre-publish CI validation gate
**Confidence:** HIGH for the generation/validation seam and the payload shapes (prototyped this session on the pinned pydantic against real emitter output); MEDIUM for the exact interpretation of the "pre-v0.2 fixture" key-set diff and for the live-validation split (concrete recommendations below, marked `[ASSUMED]` where they need confirmation)

**Provenance key:** `[VERIFIED: path:lines]` = source-of-truth file opened this session (discrete values quoted verbatim beside the claim); `[VERIFIED: prototype 2026-12-22]` = code executed against this repo's installed environment this session; `[CITED: url]` = official documentation or a prior planning artifact; `[ASSUMED]` = design judgment needing confirmation before it is locked.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Seam & identity**
- Pydantic-only seam: schemas generated from serialization-mode pydantic models (`model_json_schema(mode="serialization")`, `extra="allow"` schema-only models), payloads validated via `model_validate`/`TypeAdapter` — no `jsonschema` dependency at all. One seam only; never build both. (User accepted the research default.)
- `$id` base is the canonical published URL: `https://ogmo.dev/ogmo/schemas/v1/<name>.schema.json` (version inside the id; immutable). Draft 2020-12 `$schema` injected.
- Schemas are committed under `docs/schemas/v1/` and copied into `out/site/` atomically with the data by the existing `cp -a docs/.` publish path.

**Validation & CI**
- Emitter-first: every schema is validated against real emitter output (`format_*` functions, the free-matrix builder, workflow artifacts) — never hand-written mocks.
- Drift test: regenerating the schemas from the emitter models produces zero diff.
- Payload validation runs in tests on fixtures AND inside `optimize` before artifact upload; a validation failure is a real failure (non-zero exit, no upload, last-good deploy preserved), never exit-4 semantics.
- Scheduled-live payload validation is transient-neutral: upstream status/AA weather never turns into a red run from schema validation.
- Open roots with `required[]` teeth: no root `additionalProperties: false`; `free-matrix.json` keeps a bare-array root.
- v1 is immutable once published; a breaking change means v2, never an in-place edit.

**Discoverability**
- The data page links each schema beside the artifact it describes (user choice).

**Decided autonomously**
- [Mode] Q: "Which pydantic mode?" → Selected: "serialization mode" (validation mode falsely types `unlimited` as number).
- [Roots] Q: "Closed or open roots?" → Selected: "open roots with required[] teeth".
- [Immutability] Q: "Can v1 be edited?" → Selected: "no — breaking change ⇒ v2".
- [Live] Q: "Can live validation fail the build?" → Selected: "transient-neutral classification".

### the agent's Discretion
- Schema-only model structure and how `$schema`/`$id` are injected.
- Exact file names/locations of the validation script and the CI step ordering inside `optimize`.
- How the data page links the schemas (table row vs inline list).
- Which fixtures feed the payload-validation tests.

### Deferred Ideas (OUT OF SCOPE)
None.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REQ-007 | Published v1 JSON Schemas (`schemas/select.v1.schema.json`, `schemas/models.v1.schema.json`, `schemas/free-matrix.v1.schema.json`) generated with Pydantic serialization-mode (`model_json_schema(mode="serialization")`, Draft 2020-12 `$schema`/versioned `$id` injected), published to GitHub Pages, and validated in CI against fixture/live outputs (regeneration drift-test + payload validation; validator is dev/CI-only). Frozen last, after all additive v0.2 fields land; zero breaking key removals enforced. Open roots with `required[]` teeth — no root `additionalProperties: false`. `[CITED: .planning/REQUIREMENTS.md:29]` | Prototyped generation + validation for all three payloads (§ Architecture Patterns 1–2, Code Examples); the serialization-mode `unlimited` trap proven on real output (§ Pitfalls 2); emitter-first matrix (§ Pattern 4); pre-publish gate wiring (§ Pattern 3); pre-v0.2 key-set diff captured from real v0.1 code (§ Pitfalls 8, Code Examples); drift test and schema-file invariants (§ Validation Architecture) |
</phase_requirements>

## Summary

Phase 6 freezes the three consumer-facing JSON artifacts (`select.json`, `models.json`, `free-matrix.json`) into immutable v1 JSON Schemas and inserts a validation gate into the publish pipeline. The seam is already decided: pydantic 2.14.3 (already a runtime dependency) generates the schemas in serialization mode and validates the payloads; no `jsonschema` dependency is added. I prototyped the entire seam this session against real emitter output and it works: all three artifacts validate, the object roots come out with `additionalProperties: true`, fields without defaults become `required[]`, and the bare-array roots for `models.json`/`free-matrix.json` come out as `{"type": "array", "items": {"$ref": "#/$defs/..."}}` `[VERIFIED: prototype 2026-12-22]`.

The most important finding is that the serialization-mode decision is not theoretical: the real published `select.json` from the frozen fixture contains **104** occurrences of the string `"unlimited"` (in `explanations.*.requests_per_5h` / `requests_per_month`, and further inside `plans.*` and `plans.*.profiles.*`), and `rank.json` contains 40 more `[VERIFIED: prototype 2026-12-22]`. `json_count` and `serialize_inf_float` are the emitters of that string `[VERIFIED: src/opencode_go_model_optimizer/numbers.py:94-112]`, and a validation-mode schema types those fields as plain numbers, so it would reject the real payload. The second finding is that emitter-first validation catches hand-imagined shapes: my first prototype typed `next_price_change` as a string and was rejected by the real payload, because it is actually `{"at": <timestamp>, "multiplier": <float>}` `[VERIFIED: src/opencode_go_model_optimizer/formatters/table.py:51-60]`.

For the "zero removed or renamed keys" criterion I did not guess: I checked out the last v0.1 commit (`a01a720`) in a throwaway worktree, ran its own CLI against the frozen fixture, and diffed recursive key paths against today's output. Result: **0 removed/renamed**, 960 added paths in select; the models row went from 7 to 13 keys; the free-matrix row went from 3 to 7 keys `[VERIFIED: prototype 2026-12-22]`. The concrete pre-v0.2 key sets are recorded in § Pitfalls 8 so the planner can encode them as constants without checking out old code.

**Primary recommendation:** implement one script `scripts/published_schemas.py` holding the schema-only pydantic models plus `--write` / `--check` / `--validate-dir`, commit the generated schemas to `docs/schemas/v1/`, cover them with a pytest module (drift, real-payload matrix, broken-payload exit 1, root openness, `$id`, pre-v0.2 superset), and add one `optimize` step between the optimizer step and the artifact upload whose outcome is wired into the upload `if:` (the upload currently uses `always()`, so a failed step alone would not stop it) `[VERIFIED: .github/workflows/run-optimizer.yml:412-413]`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Contract definition (schema-only models, `$id`/`$schema`, `required[]`) | Build script (`scripts/published_schemas.py`) | pydantic 2.14.3 | The repo keeps consumer-facing build tooling in `scripts/` beside `build_free_matrix.py`/`render_optimizer_issue.py`; pydantic is the already-pinned generator. |
| Schema artifact storage / publication | Docs static assets (`docs/schemas/v1/`) | CI copy (`cp -a docs/. out/site/`) | CONTEXT locked this path; the existing publish step copies the whole docs tree atomically with the data `[VERIFIED: .github/workflows/run-optimizer.yml:364-365]`. |
| Pre-publish payload validation | CI workflow (`optimize` job) | Validator script | The gate must run inside `optimize` before the artifact upload, in the `--no-dev` environment. |
| Drift + fixture validation | Tests (`tests/test_published_schemas.py`) | pytest 9.2.0 | Offline, fast, runs in `ci.yml` on every push and PR. |
| Scheduled-live validation | Tests (`tests/live/test_published_schemas.py`) | Published Pages artifacts | Must be transient-neutral and must never join `optimize.needs`. |
| Discoverability | Docs (`scripts/optimizer_issue/data_page.py`, `docs/reference/outputs.md`, `docs/how-to/consume-published-json.md`) | — | The data page is generated from the payloads each run. |
| Key-removal enforcement | Tests + schema `required[]` | Git history (pre-v0.2 capture) | Required keys fail validation; the pre-v0.2 sets are the recorded baseline. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pydantic | 2.14.3 installed; `pyproject.toml` pins `>=2.12.0,<3` | Schema generation (`model_json_schema(mode="serialization")`) and payload validation (`model_validate_json`) | Already a runtime dependency; its JSON Schema output targets Draft 2020-12 by design `[CITED: https://docs.pydantic.dev/latest/concepts/json_schema/]`; no new dependency is allowed by the phase criteria. |
| Python | 3.15.3 | Runtime for the script and tests | `requires-python = ">=3.15"` in `pyproject.toml`. |
| pytest | 9.2.0 | Drift and payload tests (offline + live) | Existing test runner with `live`/`browser` markers configured in `pyproject.toml`. |
| ruff | 0.17.4 | Lint/format gate | Existing CI gate (`uv run ruff check`); `scripts/` is linted (only `.planning` is excluded). |
| uv | 0.14.0 locally (CI pins 0.13.7 per `paseo.json`) | Command runner in the workflow and locally | The workflow already runs every step through `uv run`. |
| jq | 1.8.2 | Existing free-matrix contract gate (kept) | Already used by `run-optimizer.yml` `[VERIFIED: .github/workflows/run-optimizer.yml:358]`. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `tests.conftest.run_cli_json` | in-repo | Run the real CLI in-process and parse stdout | Fixture payload generation in tests `[VERIFIED: tests/conftest.py:147-149]`. |
| `tests.conftest.load_script` | in-repo | Import a standalone `scripts/*.py` as a module | Importing `published_schemas.py` from tests `[VERIFIED: tests/conftest.py:157-163]`. |
| `tests.factories.make_model` / `write_snapshot` | in-repo | Build a v0.2-rich snapshot (capabilities/health/privacy) offline | The "every additive v0.2 field" payload test. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pydantic-only seam | dev-only `jsonschema` (Architecture research) | Rejected by the user decision in CONTEXT: one seam only, no `jsonschema` at all. Would also need `uv run --with jsonschema` inside `optimize` because that job syncs `--no-dev` `[VERIFIED: .github/workflows/run-optimizer.yml:170]`. |
| Generated schemas | Hand-authored JSON Schema files | Rejected by the drift-test requirement: hand-authored schemas silently diverge from the emitter, and the real payload already disproved a hand-imagined `next_price_change` type (§ Pitfalls 1). |
| `RootModel[list[Row]]` for array roots | `TypeAdapter(list[Row]).json_schema()` | Both produce the same bare-array root with `$defs`; `RootModel` additionally allows `ConfigDict(json_schema_extra=...)` to inject `$schema`/`$id` at the root without post-processing `[VERIFIED: prototype 2026-12-22]`. |

**Installation:**
```bash
# No installation: pyproject.toml must not change (REQ-007 criterion 4).
uv sync --locked
```

**Version verification:** pydantic 2.14.3 / httpx 0.28.1 / pytest 9.2.0 / ruff 0.17.4 were read from the project `.venv` this session; `uv`, `jq`, `node`, `git` and `gh` were probed on PATH (§ Environment Availability). No new package is recommended, so no registry lookup is needed.

## Package Legitimacy Audit

This phase installs **no external packages**: the seam reuses pydantic, already a runtime dependency. There is nothing to check against a registry and no `gsd query package-legitimacy` run is required.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| *(none)* | — | — | — | — | — | No new packages |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

`tests/test_baseline_golden.py::test_runtime_dependencies_lock` already asserts the runtime dependency names are exactly `{"httpx", "pydantic"}` `[VERIFIED: tests/test_baseline_golden.py:147-158]`, which is the standing enforcement of criterion 4's "no new runtime dependency".

## Architecture Patterns

### System Architecture Diagram

```
                    emitters (unchanged)
  cli select --all-profiles --explain ──► out/site/select.json
  render_optimizer_issue.py          ──► out/models.json
  build_free_matrix.py              ──► out/free-matrix.json
                    │
                    │ same shapes mirrored by
                    ▼
        scripts/published_schemas.py  (schema-only pydantic models)
          │ --write            │ --check                 │ --validate-dir
          ▼                    ▼                         ▼
 docs/schemas/v1/*.schema.json   committed == generated   real payloads validate
          │                                               │
          │ cp -a docs/. out/site/                        ▼
          │                                        optimize job gate
          ▼                                     (exit 1, never exit 4)
 Upload Docsify site artifact ◄── upload `if:` also requires schema success
          │
          ▼
 publish-pages.yml (only when the Run Optimizer workflow succeeds)
          │
          ▼
 GitHub Pages ──► live test: GET published artifacts, validate
                   (network/5xx ⇒ skip, never red from upstream weather)
```

Data flows one way: emitter output is the only source of truth; the schema-only models mirror it; the committed schema is a pure function of the models; both the schema file and the real payloads are validated before anything is uploaded.

### Recommended Project Structure
```
scripts/
└── published_schemas.py        # schema-only models + --write/--check/--validate-dir
docs/
└── schemas/
    └── v1/
        ├── select.v1.schema.json
        ├── models.v1.schema.json
        └── free-matrix.v1.schema.json
tests/
├── test_published_schemas.py    # drift, payload matrix, broken payload, $id/root, pre-v0.2 superset
└── live/
    └── test_published_schemas.py  # transient-neutral validation of published artifacts
```

### Pattern 1: Schema-only contract models — explicit `required`, open roots
**What:** Each published artifact is mirrored by a schema-only pydantic model whose container fields have **no defaults** (so they land in `required[]`) and whose `model_config` is `ConfigDict(extra="allow")` (so the generated root is `additionalProperties: true`). Leaf models (`Health`, `Privacy`, `PriceChange`) are declared explicitly rather than reusing the ingest models, because every ingest model field has a default and would therefore contribute **zero** required keys.
**When to use:** Every schema in this phase.
**Example:**
```python
class Explanation(BaseModel):
    model_config = ConfigDict(extra="allow")
    model_id: str
    name: str
    max_output: int | None
    vision: bool | None
    tool_calling: bool | None
    reasoning: bool | None
    structured_output: bool | None
    health: "Health"                      # required
    monthly_allowance: float | Literal["unlimited"] | None = None  # optional, union
    requests_per_5h: int | float | Literal["unlimited"] | None = None
```
**Verified output:** the object root gets `"additionalProperties": true`; `required` lists exactly the fields declared without defaults; `requests_per_5h` renders as `{"anyOf": [{"type": "integer"}, {"type": "number"}, {"const": "unlimited", "type": "string"}, {"type": "null"}]}` `[VERIFIED: prototype 2026-12-22]`.

### Pattern 2: One contract module, three verbs (write / check / validate)
**What:** A single module owns the models and exposes `build_schemas() -> dict[str, dict]`, `write_schemas()`, `check_schemas()` and `validate_dir(path)`. The CLI wraps them as `--write`, `--check`, `--validate-dir`; defaults are the committed `docs/schemas/v1/` and the three artifact filenames.
**When to use:** Both the drift test and the CI gate import/execute the same functions, so CI and pytest can never disagree about what "the schema" is.
**Example:**
```python
SCHEMA_DIR = Path(__file__).resolve().parents[1] / "docs" / "schemas" / "v1"
ARTIFACTS = {
    "select": ("select.json", SelectPayload),
    "models": ("models.json", ModelsPayload),
    "free-matrix": ("free-matrix.json", FreeMatrixPayload),
}
def build_schemas() -> dict[str, dict]:
    return {name: cls.model_json_schema(mode="serialization") for name, (_, cls) in ARTIFACTS.items()}
```

### Pattern 3: Pre-publish gate wired through an explicit outcome
**What:** Add one step after `Run optimizer` and before `Upload Docsify site artifact`, then extend the upload condition with that step's outcome. The upload currently reads `if: always() && steps.optimizer.outputs.optimizer_status == '0' && hashFiles('out/site/_home.md') != ''` `[VERIFIED: .github/workflows/run-optimizer.yml:412-413]`; because of `always()`, a failed validation step **would not** stop the upload on its own.
**When to use:** This phase, in `run-optimizer.yml` only.
**Example:**
```yaml
      - name: Validate published artifacts against v1 schemas
        id: schema
        if: steps.optimizer.outputs.optimizer_status == '0'
        env:
          UV_NO_SYNC: "1"          # setup-env synced --no-dev; uv run must not re-sync dev deps
        run: |
          uv run python scripts/published_schemas.py --check
          uv run python scripts/published_schemas.py --validate-dir out/site
```
and the upload gate becomes `... && steps.schema.outcome == 'success' && ...`. Do **not** set `continue-on-error: true` on the validation step.

### Pattern 4: Emitter-first payload matrix
**What:** Validate the schemas against payloads produced by the real emitters, never hand-written dicts. Minimum matrix: (1) published `select.json` from the frozen fixture (contains 104 `"unlimited"` values and every pre-v0.2 key); (2) a `--require-zdr` select whose free tier is empty (proves the 8-key empty explanation shape); (3) a synthetic v0.2-rich snapshot built with `tests.factories` carrying capabilities true/false/None, snapshot health metadata and privacy (`zdr=true`, `retention_days=0`) → select, models rows and free-matrix; (4) a zero-model snapshot → free-matrix all-null rows; (5) deliberately broken payloads (one required key removed per artifact) → validation raises.
**When to use:** Wherever a schema claim would otherwise be based on imagination.
**Example:** the empty-tier explanation from the real run is exactly `['health', 'max_output', 'model_id', 'name', 'reasoning', 'structured_output', 'tool_calling', 'vision']` `[VERIFIED: prototype 2026-12-22]`; requiring `monthly_allowance` on `Explanation` would therefore reject a legitimate payload.

### Pattern 5: Transient-neutral live validation
**What:** The live test validates *published* artifacts over HTTP: on `httpx.HTTPError`, timeout, 404/5xx it calls `pytest.skip(...)`; on a schema violation it fails (a real contract failure, which `monitor-live` may report). It never fetches AA or the status feed to validate, so upstream weather cannot turn into a red schema run. Optionally also build the free-matrix in-process from the live snapshot (the builder already converts selection failures into null rows) `[VERIFIED: scripts/build_free_matrix.py:83-94]`.
**When to use:** `tests/live/test_published_schemas.py` only; never added to `optimize.needs`.
**Example:** see § Code Examples.

### Anti-Patterns to Avoid
- **Hand-authoring the schema JSON:** it drifts immediately and the drift test cannot detect it because there is nothing to regenerate from. Generate, commit, and check.
- **Using `mode="validation"`:** it types `"unlimited"` as a number and rejects the real payload (§ Pitfalls 2).
- **Putting conditional keys in `required[]`:** `fallbacks` (top-n), `profiles` (`--all-profiles`), `benchmark_error`/`benchmark_stats` (data-dependent), `privacy`/`price_multiplier`/`next_price_change` (model-dependent) and every non-empty-explanation key except the 8 always-emitted ones.
- **`additionalProperties: false` at the root:** breaks additive evolution and is explicitly banned by the phase criteria.
- **Relying on job failure alone to block upload:** `always()` re-enables the upload step (§ Pattern 3).
- **Mapping a schema failure onto the optimizer's exit-4 path:** exit 4 is the AA-transient neutral signal; schema failure must be a plain non-zero exit (1).
- **`strict=True` validation:** pydantic strict rejects `3.0` for an `int`, while JSON Schema accepts `3.0` as an integer. Lax mode is closer to JSON Schema semantics for numbers. `[VERIFIED: prototype 2026-12-22]`
- **Re-declaring the free-matrix ZDR keys from memory:** read them from the emitter (`_ZDR_KEYS`) and add a test that the schema row properties are a superset of `FreeMatrixRow`'s dataclass fields.

### Suggested plan split (3 plans)
1. **Contract module + schemas + drift:** `scripts/published_schemas.py` (`--write`/`--check`), the three committed schema files, `tests/test_published_schemas.py` drift + file invariants (`$schema`, `$id`, open root, `required`), docs links (data page + reference). Gate: `uv run pytest tests/test_published_schemas.py -x`.
2. **Payload validation + pre-publish gate:** the payload matrix (real, empty-tier, v0.2-rich, null free-matrix, broken), the `optimize` validation step with the upload gate, and the workflow-wiring test. Gate: full offline `uv run pytest`.
3. **Live validation + docs freeze:** `tests/live/test_published_schemas.py`, `docs/reference/outputs.md` / `docs/how-to/consume-published-json.md` final text, full `uv run pytest` + `uv run ruff check` + `uv run ruff format --check`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON Schema for a Python shape | A hand-written `.schema.json` | `Model.model_json_schema(mode="serialization")` / `RootModel[...]` | Types, `$defs`, `required` and unions stay in sync with the model; the drift test becomes possible. |
| Infinity → JSON | A custom `"unlimited"` encoder or a `NaN`/`Infinity` literal | Existing `serialize_inf_float` / `json_count` semantics `[VERIFIED: src/opencode_go_model_optimizer/numbers.py:94-112]` | RFC 8259 forbids `Infinity`; the string is already the published contract. |
| Payload fixtures | Hand-written mock JSON | `run_cli_json`, `build_rows`, `build_models_rows` on the frozen fixture / factories | Emitter-first is a locked decision; mocks validate the mock, not the emitter. |
| `$schema`/`$id` injection | String surgery on the pretty-printed file | `ConfigDict(json_schema_extra={...})` at model level (works for `BaseModel` and `RootModel`) | Verified this session; keeps generation a pure function. |
| CLI argument handling | Custom `sys.argv` parsing | `argparse` | Existing house style in `scripts/build_free_matrix.py`. |
| Docs table rendering | Manual Markdown strings | `render_markdown_table` used by `data_page.py` `[VERIFIED: scripts/optimizer_issue/data_page.py:150]` | Existing rendered-table helper. |

**Key insight:** the only thing worth writing by hand here is the *contract decision* (which keys are required, which unions are allowed). Everything mechanical — schema emission, payload validation, table rendering, infinity encoding — already exists in the repo or in pydantic.

## Common Pitfalls

### Pitfall 1: A hand-imagined leaf type rejects the real payload
**What goes wrong:** The schema is written from memory (`next_price_change` as a string, `requests_per_5h` as an int) and the first real payload fails.
**Why it happens:** Emitter payloads are assembled from many helpers (`_next_change`, `json_count`, `serialize_inf_float`), and their runtime types are not visible in the formatter's dict literal.
**How to avoid:** Emitter-first validation from day one; run the real publish command against the frozen fixture before committing any schema. My prototype hit exactly this: `next_price_change` is `{"at": ..., "multiplier": ...}` `[VERIFIED: src/opencode_go_model_optimizer/formatters/table.py:51-60]`.
**Warning signs:** A schema that validates a hand-written example but not `out/site/select.json`.

### Pitfall 2: Validation mode types `"unlimited"` as a number
**What goes wrong:** `model_json_schema()` (the default `mode="validation"`) renders a `float` field with a `field_serializer` returning `float | str` as a plain number, so a published `"unlimited"` fails validation.
**Why it happens:** Serialization-only transformations (field serializers) are invisible to the validation schema.
**How to avoid:** Always `mode="serialization"`. Evidence: the real select payload has 104 `"unlimited"` strings and rank has 40 `[VERIFIED: prototype 2026-12-22]`; `json_count` emits it `[VERIFIED: src/opencode_go_model_optimizer/numbers.py:106-108]` and `serialize_inf_float` emits it `[VERIFIED: src/opencode_go_model_optimizer/numbers.py:94-98]`.
**Warning signs:** The union appears as `{"type": "number"}` in the generated schema.

### Pitfall 3: `required[]` on conditional keys
**What goes wrong:** An explanation entry is required to have `monthly_allowance`, `context` or `requests_per_5h`, but an empty tier emits only 8 keys, so a normal `--require-zdr` run fails.
**Why it happens:** `explain_tiers` has two branches `[VERIFIED: src/opencode_go_model_optimizer/formatters/select.py:192-236]`; the empty branch emits `model_id`, `name`, `max_output`, the four capability keys and `health` only.
**How to avoid:** Require only the intersection of both branches (the 8 keys), plus the seven health keys. Keep the rest as declared-but-optional properties.
**Warning signs:** A payload test that only ever runs with all tiers populated.

### Pitfall 4: A closed root (or closed nested object)
**What goes wrong:** `additionalProperties` is set to `false` (by a `ConfigDict(extra="forbid")` or post-processing), and the next additive emitter field breaks every consumer.
**Why it happens:** Copying a "strict schema" habit; pydantic's default for a model without `extra` is to *omit* `additionalProperties`, which behaves as open in JSON Schema but is easy to "tighten" by mistake.
**How to avoid:** `extra="allow"` on every schema model; a test asserting `schema.get("additionalProperties") is not False` at the root (and at `$defs` objects) `[VERIFIED: prototype 2026-12-22]`.
**Warning signs:** Any `additionalProperties: false` in a committed schema.

### Pitfall 5: The upload gate hole
**What goes wrong:** Validation fails, but the artifact is still uploaded because the upload step has `if: always() && ...` `[VERIFIED: .github/workflows/run-optimizer.yml:412-413]`.
**Why it happens:** `always()` was added so a later step could still run after optimizer failures; it also overrides a failed validation step.
**How to avoid:** Add `steps.schema.outcome == 'success'` to the upload condition, and keep the schema step without `continue-on-error` so the job fails (which also stops `publish-pages.yml`, whose `package` job requires `workflow_run.conclusion == 'success'` `[VERIFIED: .github/workflows/publish-pages.yml:44-47]`).
**Warning signs:** A red validation step followed by a green "Upload Docsify site artifact".

### Pitfall 6: Exit-4 masquerade and the `--no-dev` environment
**What goes wrong:** The schema failure is classified like an AA transient (exit 4, neutral), or the new step re-syncs dev dependencies mid-run.
**Why it happens:** Copying the optimizer's error handling; forgetting `UV_NO_SYNC: "1"` while `setup-env` synced with `--no-dev` `[VERIFIED: .github/workflows/run-optimizer.yml:170]`.
**How to avoid:** The validator returns 1 on any validation/drift error and never imports the AA exception path; the step sets `UV_NO_SYNC: "1"`; a subprocess test asserts exit code 1 for a broken payload and `!= 4`.
**Warning signs:** `exit 4`, a "neutral" annotation, or uv trying to install playwright in the optimize job.

### Pitfall 7: `$id` does not match the published path, or schemas never reach the site
**What goes wrong:** `$id` points at a URL that 404s, or the schemas are committed outside `docs/` and never copied to `out/site`.
**Why it happens:** Path assumptions (`schemas/` at repo root per REQ-007's wording) versus CONTEXT's locked `docs/schemas/v1/`.
**How to avoid:** Derive `$id` and the file path from one constant; assert each `$id` equals `https://ogmo.dev/ogmo/schemas/v1/<filename>`; assert the files live under `docs/` and that the workflow's existing `cp -a docs/. out/site/` covers them `[VERIFIED: .github/workflows/run-optimizer.yml:364-365]`.
**Warning signs:** `schemas/` at repo root, or a data-page link to a file that is not in `out/site`.

### Pitfall 8: "Key-set diff against the pre-v0.2 fixture" done against the wrong baseline
**What goes wrong:** Diffing today's payload against today's payload (same code) is vacuous, and diffing against a v0.1 *snapshot fixture* alone does not capture what v0.1 *emitted*.
**Why it happens:** The repo stores the pre-v0.2 snapshot fixture (`tests/fixtures/live_snapshot.json`, last changed 2026-12-09) but no pre-v0.2 select/models/free-matrix artifacts.
**How to avoid:** I reproduced the real v0.1 payload from commit `a01a720` (last v0.1 commit) in a throwaway worktree and diffed recursive key paths against the current emitter on the same fixture. Result: **0 removed/renamed**, 960 added select paths `[VERIFIED: prototype 2026-12-22]`. The pre-v0.2 sets, ready to freeze as test constants, are:
```python
# select payload, from a01a720 run against tests/fixtures/live_snapshot.json
PRE_V0_2_ROOT = {"excluded", "explanations", "fallbacks", "generated_at",
    "intelligence_fetched_at", "names", "opencode_fetched_at", "plan", "plans",
    "profiles", "schema_version", "settings", "snapshot", "tiers"}
PRE_V0_2_PLAN = {"excluded", "explanations", "fallbacks", "generated_at",
    "intelligence_fetched_at", "names", "opencode_fetched_at", "plan", "profiles",
    "settings", "snapshot", "tiers"}
PRE_V0_2_PROFILE = {"excluded", "explanations", "fallbacks", "generated_at",
    "intelligence_fetched_at", "names", "opencode_fetched_at", "plan", "settings",
    "snapshot", "tiers"}
PRE_V0_2_EXPLANATION = {"aa_engineering", "aa_iq", "bpe", "context", "is_pareto",
    "model_id", "monthly_allowance", "name", "output_cost_per_1m", "privacy",
    "quota_burn_pct", "requests_per_5h", "requests_per_month", "speed_tps",
    "turn_cost_usd"}
PRE_V0_2_PRIVACY = {"agreement_valid_until", "limited_regions", "note",
    "requires_global_region", "retention_days", "trains_on_data", "zdr"}
PRE_V0_2_SNAPSHOT = {"benchmark_source", "benchmark_stats", "source"}
PRE_V0_2_SETTINGS = {"allow_free_training", "allow_global_region",
    "allow_paid_training", "at", "max_burn", "max_output_cost",
    "max_retention_days", "min_context", "min_output", "prefer", "price_basis",
    "profile", "require_zdr", "skip", "top_n", "weights"}
# models.json row at a01a720 (7 keys) and free-matrix row (3 keys)
PRE_V0_2_MODELS_ROW = {"aa_ranking", "model_id", "name", "rank", "reason", "status", "tiers"}
PRE_V0_2_FREE_MATRIX_ROW = {"label", "flags", "model_id"}
```
The standing test then runs today's emitters on the frozen fixture and asserts each pre-v0.2 set is a subset of today's corresponding set, and that `select.json["schema_version"] == 1`. This is exactly "zero removed or renamed keys" without running old code in CI.
**Warning status:** `[ASSUMED]` that this subset-check is the intended reading of success criterion 3 (see § Assumptions Log A1).

### Pitfall 9: Live schema tests that flake or that assert upstream values
**What goes wrong:** The live test fails on a network blip, a Pages deploy lag, or a missing AA key, turning into a red run and an issue.
**Why it happens:** Fetching the published site or generating a select payload requires network/AA.
**How to avoid:** Skip on transport errors and 404/5xx; validate only structure (schema), never model values; do not fetch AA/status in the schema test; keep `live-tests` `continue-on-error` and out of `optimize.needs` `[VERIFIED: .github/workflows/run-optimizer.yml:71-74]`.
**Warning signs:** A live failure whose message names a model id, a tier, or a benchmark value.

### Pitfall 10: Green drift test, stale emitter contract
**What goes wrong:** The drift test only proves `committed schema == build_schemas()`; if the emitter renames a key and the schema models are not updated, drift stays green while real payloads break.
**Why it happens:** Drift compares models to files, not emitters to models.
**How to avoid:** Both layers: drift **and** real-payload validation. The pre-v0.2 superset test also catches removals in the emitter direction.
**Warning signs:** Only one of the two test groups exists.

## Code Examples

Verified patterns from this session's prototype and the repo.

### Select contract models (skeleton that validated the real payload)
```python
# Source: prototype 2026-12-22 against pydantic 2.14.3 + out/site/select.json
Count = int | float | Literal["unlimited"]

class Health(BaseModel):
    model_config = ConfigDict(extra="allow")
    state: str
    degraded_windows_7d: int | None
    outage_windows_7d: int | None
    observed_ttft_s: float | None
    observed_tps: float | None
    fetched_at: str | None
    scope: str

class PriceChange(BaseModel):          # the real next_price_change shape
    at: str
    multiplier: float

class Explanation(BaseModel):
    model_config = ConfigDict(extra="allow")
    model_id: str
    name: str
    max_output: int | None
    vision: bool | None
    tool_calling: bool | None
    reasoning: bool | None
    structured_output: bool | None
    health: Health
    monthly_allowance: float | Literal["unlimited"] | None = None
    requests_per_5h: Count | None = None
    requests_per_month: Count | None = None
    privacy: "Privacy" | None = None
    price_multiplier: float | int | None = None
    next_price_change: PriceChange | None = None

class SelectPayload(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        json_schema_extra={
            "$id": "https://ogmo.dev/ogmo/schemas/v1/select.v1.schema.json",
            "$schema": "https://json-schema.org/draft/2020-12/schema",
        },
    )
    schema_version: Literal[1]
    plan: str
    tiers: dict[str, str]
    names: dict[str, str]
    snapshot: "SnapshotInfo"          # required: source, benchmark_source, status_source,
    settings: "Settings"              #           status_fetched_at, status_stale
    generated_at: str
    opencode_fetched_at: str | None
    intelligence_fetched_at: str | None
    plans: dict[str, "PlanPayload"]
```

### Array roots (models.json / free-matrix.json)
```python
class FreeMatrix(BaseModel):
    model_config = ConfigDict(extra="allow")
    label: str
    flags: str
    model_id: str | None
    zdr_eligible: bool | None
    trains_on_data: bool | None
    retention_days: int | None
    limited_regions: bool | None

class FreeMatrixPayload(RootModel[list[FreeMatrix]]):
    model_config = ConfigDict(json_schema_extra={
        "$id": "https://ogmo.dev/ogmo/schemas/v1/free-matrix.v1.schema.json",
        "$schema": "https://json-schema.org/draft/2020-12/schema",
    })
# generated root: {"$defs": {"FreeMatrix": {...required: 7 keys...}},
#                  "items": {"$ref": "#/$defs/FreeMatrix"}, "type": "array", ...}
```

### Generation, drift and validation
```python
ARTIFACTS = {
    "select": ("select.json", SelectPayload),
    "models": ("models.json", ModelsPayload),
    "free-matrix": ("free-matrix.json", FreeMatrixPayload),
}

def schema_path(name: str) -> Path:
    return SCHEMA_DIR / f"{name}.v1.schema.json"

def build_schemas() -> dict[str, dict[str, Any]]:
    return {name: cls.model_json_schema(mode="serialization") for name, (_, cls) in ARTIFACTS.items()}

def check_schemas() -> list[str]:
    return [name for name, schema in build_schemas().items()
            if json.loads(schema_path(name).read_text(encoding="utf-8")) != schema]

def validate_dir(site: Path) -> list[str]:
    errors: list[str] = []
    for name, (filename, cls) in ARTIFACTS.items():
        path = site / filename
        try:
            cls.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValidationError) as exc:
            errors.append(f"{filename}: {exc}")
    return errors

def main(argv=None) -> int:
    args = build_parser().parse_args(argv)       # --write / --check / --validate-dir
    ...                                          # print concise errors
    return 1 if errors else 0                    # never 4
```

### Drift test
```python
def test_committed_schemas_match_models() -> None:
    mod = load_script("published_schemas", SCRIPT)
    assert mod.check_schemas() == []
```

### Schema file invariants
```python
@pytest.mark.parametrize("name", ["select", "models", "free-matrix"])
def test_schema_identity_and_open_root(name: str) -> None:
    schema = json.loads((SCHEMA_DIR / f"{name}.v1.schema.json").read_text())
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$id"] == f"https://ogmo.dev/ogmo/schemas/v1/{name}.v1.schema.json"
    assert schema.get("additionalProperties") is not False
    assert schema.get("required") or any(d.get("required") for d in schema.get("$defs", {}).values())
```

### Broken payload → exit 1, never 4
```python
def test_broken_payload_exits_1(tmp_path: Path) -> None:
    site = tmp_path / "site"
    site.mkdir()
    payload = json.loads((_ROOT / "out" / "site" / "select.json").read_text())  # or a generated fixture
    payload.pop("plans")
    (site / "select.json").write_text(json.dumps(payload))
    # copy valid models.json / free-matrix.json next to it
    proc = subprocess.run([sys.executable, str(SCRIPT), "--validate-dir", str(site)],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 1
    assert proc.returncode != 4
```

### Workflow wiring test
```python
def test_optimize_gates_upload_on_schema_validation() -> None:
    text = WORKFLOW.read_text()
    assert text.index("Validate published artifacts against v1 schemas") < text.index("Upload Docsify site artifact")
    upload_block = text.split("Upload Docsify site artifact", 1)[1].split("- name:", 1)[0]
    assert "steps.schema.outcome == 'success'" in upload_block
    schema_block = text.split("Validate published artifacts against v1 schemas", 1)[1].split("- name:", 1)[0]
    assert "continue-on-error" not in schema_block
    assert "UV_NO_SYNC" in schema_block
```

### Live validation (transient-neutral)
```python
SITE_URL = os.environ.get("OCGO_SITE_URL", "https://ogmo.dev/ogmo").rstrip("/")

@pytest.mark.parametrize("name", ["select", "models", "free-matrix"])
def test_published_artifact_validates(name: str) -> None:
    filename, cls = ARTIFACTS[name]
    with client_scope(None) as http:
        try:
            resp = http.get(f"{SITE_URL}/{filename}", timeout=15)
        except httpx.HTTPError as exc:
            pytest.skip(f"published artifact unreachable: {exc}")
    if resp.status_code == 404 or resp.status_code >= 500:
        pytest.skip(f"published artifact temporarily unavailable ({resp.status_code})")
    assert resp.status_code == 200
    cls.model_validate_json(resp.text)          # a violation here is a real failure
```

### Data page link (artifact table)
```python
# scripts/optimizer_issue/data_page.py artifact_rows
["[select.json](select.json ':ignore') · [v1 schema](schemas/v1/select.v1.schema.json ':ignore')",
 "All-plan consumer payload (`plans` map, each with picks, names, fallbacks and explanations)"],
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hand-written JSON Schema docs | Schema generated from typed models (`model_json_schema`) with a committed-file drift test | pydantic v2 era (this repo: new in Phase 6) | Schema cannot silently diverge from the contract models |
| `mode="validation"` for published schemas | `mode="serialization"` | pydantic v2 | Serializer-only unions (`"unlimited"`) validate as published |
| Root `additionalProperties: false` | Open roots + `required[]` teeth | JSON Schema guidance for additive APIs | Additive emitter fields never break consumers |
| Deploy from the build job | Split upload artifact / deploy (`publish-pages.yml`) | Already done in this repo | A validation failure keeps the last-good deploy |

**Deprecated/outdated:**
- `jsonschema` as a dev-only dependency for this phase: rejected by the locked pydantic-only seam.
- Row sentinels (`"Error"`/`"None"`) in `free-matrix.json`: already migrated to typed null in Phase 5; the v1 schema types `model_id` as `str | None`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Success criterion 3's "key-set diff against the pre-v0.2 fixture" is satisfied by freezing the captured v0.1 key sets (from commit `a01a720`) as constants and asserting today's emitter output is a superset per context | Pitfall 8, Validation Architecture | The plan builds a test the owner considers insufficient; alternative is checking in the captured pre-v0.2 payload (≈ 63 KB) or running old code in CI (fragile) |
| A2 | The live schema test should default to `https://ogmo.dev/ogmo` (env override `OCGO_SITE_URL`) | Pattern 5 | A fork's live test would validate the canonical site; low risk, overridable |
| A3 | `required[]` should contain only keys that are always emitted today (root/envelope, per-plan core, 21 settings, 5 snapshot provenance, 8 explanation, 7 health, 13 models-row, 7 free-matrix-row) | Pattern 1, Pitfall 3 | Over-requiring fails on real payloads (empty tier, older deploy); under-requiring weakens the "zero removed keys" teeth |
| A4 | The `$id` stays the canonical `ogmo.dev` URL even for forks | Standard Stack / CONTEXT | A fork's schemas self-identify as canonical; CONTEXT locked this |
| A5 | `models.json` is also a bare-array root (like `free-matrix.json`) | Pattern 1 | Verified against `build_models_rows` output this session; if it ever becomes an envelope the schema must change to v2 |

## Open Questions

1. **`schemas/` vs `docs/schemas/v1/`** (RESOLVED)
   - What we know: REQ-007 and the roadmap success criteria name `schemas/<name>.v1.schema.json`; CONTEXT locked `docs/schemas/v1/` (which is what the existing `cp -a docs/.` publish path ships).
   - What's unclear: whether the owner wants a repo-root `schemas/` directory as well.
   - Recommendation: use `docs/schemas/v1/` only (locked decision, published path). Do not create a second location; if the owner insists, a copy step must be added and the `$id` must still match the published URL.

2. **Pre-v0.2 baseline method** (RESOLVED)
   - What we know: the v0.1 payload is reproducible from commit `a01a720`; the captured sets are in Pitfall 8.
   - What's unclear: whether the owner accepts constants-as-fixture or wants the raw payload checked in.
   - Recommendation: constants (small, reviewable, no old code in CI); mark the source commit in a comment.

3. **Live validation target** (RESOLVED)
   - What we know: published artifacts are always fetchable; generating select live needs AA and would usually skip.
   - What's unclear: whether the owner prefers validating the deployed site or freshly built in-process payloads.
   - Recommendation: published artifacts (select/models/free-matrix) + in-process free-matrix from the live snapshot; skip on transport/5xx.

4. **Should `plans/*.json` aliases be validated too?** (RESOLVED)
   - Recommendation: yes, cheaply, with the same `PlanPayload` (they are `jq '.plans[$p]'` extracts) `[VERIFIED: .github/workflows/run-optimizer.yml:329-333]`; optional if scope pressure exists.

5. **Immutability guard** (RESOLVED)
   - What we know: "v1 immutable once published" is a policy, not a runtime property.
   - Recommendation: optional sha256 fingerprint constants in the schema test (any v1 edit requires a deliberate fingerprint update in review), plus a docs statement.

6. **Is `profiles` required at the select root?** (RESOLVED)
   - What we know: the publish command always passes `--all-profiles`; per-plan aliases never have it.
   - Recommendation: keep `profiles` optional in the envelope and in `PlanPayload`; require it nowhere, so the same models validate `plans/*.json`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | Workflow `uv run`, local test runs | ✓ | 0.14.0 local (CI pins 0.13.7 per `paseo.json` `[CITED: paseo.json]`) | — |
| Python | Everything | ✓ | 3.15.3 | — |
| pydantic | Schema generation + validation | ✓ | 2.14.3 (`>=2.12,<3`) | — |
| httpx | Live published-artifact fetch | ✓ | 0.28.1 | Skip live test if absent |
| pytest | Tests | ✓ | 9.2.0 | — |
| ruff | Lint/format gate | ✓ | 0.17.4 | — |
| jq | Existing free-matrix contract gate | ✓ | 1.8.2 | — |
| git / gh | Pre-v0.2 capture (one-off) / issue monitor | ✓ | git 2.53.0, gh 2.46.0 | — |
| Network | Live schema test only | ✓ in CI | — | Offline tests never need it |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (markers `live`, `browser` configured in `pyproject.toml`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (`pythonpath = ["."]`) |
| Quick run command | `uv run pytest tests/test_published_schemas.py -x` |
| Full suite command | `uv run pytest` |
| Live suite | `OCGO_LIVE=1 uv run pytest tests/live -m live` |
| Lint/format | `uv run ruff check && uv run ruff format --check` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REQ-007 | Committed schemas equal regenerated models (drift) | unit | `uv run pytest tests/test_published_schemas.py::test_committed_schemas_match_models -x` | ❌ Wave 0 |
| REQ-007 | `$schema`/`$id`/open root/required[] invariants per schema file | unit | `uv run pytest tests/test_published_schemas.py::test_schema_identity_and_open_root -x` | ❌ Wave 0 |
| REQ-007 | Real select payload validates (incl. 104 `"unlimited"`, all profiles, empty tier) | unit | `uv run pytest tests/test_published_schemas.py -k select -x` | ❌ Wave 0 |
| REQ-007 | Real models.json and free-matrix.json validate (incl. null failure rows) | unit | `uv run pytest tests/test_published_schemas.py -k "models or free_matrix" -x` | ❌ Wave 0 |
| REQ-007 | v0.2-rich payload (capabilities/health/ZDR values) validates | unit | `uv run pytest tests/test_published_schemas.py -k rich -x` | ❌ Wave 0 |
| REQ-007 | Deliberately broken payload exits 1 (never 4) | integration | `uv run pytest tests/test_published_schemas.py -k broken -x` | ❌ Wave 0 |
| REQ-007 | Upload gate wired to the schema step outcome | unit (workflow text) | `uv run pytest tests/test_published_schemas.py -k workflow -x` | ❌ Wave 0 |
| REQ-007 | Pre-v0.2 key sets are subsets of today's payloads; `schema_version == 1` | unit | `uv run pytest tests/test_published_schemas.py -k pre_v0_2 -x` | ❌ Wave 0 |
| REQ-007 | No new runtime dependency | unit (existing) | `uv run pytest tests/test_baseline_golden.py::test_runtime_dependencies_lock -x` | ✅ exists |
| REQ-007 | Published artifacts validate (transient-neutral) | live | `OCGO_LIVE=1 uv run pytest tests/live/test_published_schemas.py -m live` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_published_schemas.py -x`
- **Per wave merge:** `uv run pytest`
- **Phase gate:** Full suite green + `uv run ruff check` + `uv run ruff format --check` before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `scripts/published_schemas.py` — schema-only models + `--write`/`--check`/`--validate-dir`
- [ ] `docs/schemas/v1/select.v1.schema.json`, `models.v1.schema.json`, `free-matrix.v1.schema.json` (generated, committed)
- [ ] `tests/test_published_schemas.py` — drift, invariants, payload matrix, broken payload, workflow wiring, pre-v0.2 superset
- [ ] `tests/live/test_published_schemas.py` — published-artifact validation
- [ ] `.github/workflows/run-optimizer.yml` validation step + upload gate
- [ ] `scripts/optimizer_issue/data_page.py` schema links; `docs/reference/outputs.md` / `docs/how-to/consume-published-json.md` text
- [ ] No test-framework install needed (pytest already present)

## Security Domain

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth surface is touched; the workflow's permissions are unchanged. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | no | The optimize job keeps `contents: read` + `pages: read`; no new write permission. |
| V5 Input Validation | yes | pydantic schema-only models with typed fields, open roots, required keys; local files only. |
| V6 Cryptography | no | No crypto. The optional immutability fingerprint is a plain sha256 of a public file, not a security control. |

### Known Threat Patterns for this stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SSRF / remote `$ref` resolution during validation | Tampering / Information disclosure | pydantic never resolves remote `$ref`; the validator reads only fixed local paths and never dereferences `$id` URLs. Do not add URL fetching to the validator. |
| Tampered or malformed artifact reaching Pages | Tampering | Pre-upload validation gate; upload gated on its outcome; `publish-pages.yml` deploys only on workflow success; last-good deploy preserved. |
| Secret leakage into published artifacts or logs | Information disclosure | No new secrets; the validator prints filenames + pydantic error locations only, never payload bodies or env; `AA_API_KEY` is not read by the new step. |
| Workflow expression injection in the new `run:` step | Tampering | The step uses fixed paths and no `${{ }}` interpolation inside `run:`. |
| Supply-chain risk from a new validator dependency | Tampering | No new package: pydantic is already pinned; `jsonschema` is banned by CONTEXT. |
| Over-strict schema breaking consumers | Denial of service (consumer-side) | Open roots, required only on stable keys, additive-only policy, v2 for breaking changes. |

## Sources

### Primary (HIGH confidence)
- Repo files opened this session (line ranges quoted inline): `src/opencode_go_model_optimizer/formatters/select.py`, `.../formatters/table.py`, `.../ingest/models.py`, `.../ingest/snapshot.py`, `.../numbers.py`, `scripts/build_free_matrix.py`, `scripts/optimizer_issue/common.py`, `scripts/optimizer_issue/data_page.py`, `.github/workflows/run-optimizer.yml`, `.github/workflows/publish-pages.yml`, `.github/workflows/ci.yml`, `.github/workflows/pr-ci.yml`, `tests/conftest.py`, `tests/test_baseline_golden.py`, `docs/reference/outputs.md`, `tests/fixtures/live_snapshot.json`.
- Local execution (2026-12-22) on pydantic 2.14.3 / Python 3.15.3: JSON Schema generation in both modes, `extra="allow"`, `required[]`, `RootModel` array roots, `json_schema_extra` `$id`/`$schema` injection, `model_validate_json` accept/reject, and the v0.1-vs-v0.2 key-path diff from commit `a01a720`.
- [pydantic JSON Schema docs](https://docs.pydantic.dev/latest/concepts/json_schema/) — `mode` parameter, 2020-12 compliance, `json_schema_extra`, `GenerateJsonSchema` `$schema` injection.

### Secondary (MEDIUM confidence)
- [JSON Schema Tour — `$id` and `$schema`](https://tour.json-schema.org/content/06-Combining-Subschemas/02-id-and-schema) (search result, not fetched) — `$id` sets the schema's URI; `$schema` names the dialect.
- `.planning/research/SUMMARY.md` (project research, committed) — the validator-seam ruling, superRef "version-in-$id / immutable published versions", and the "schema freezes the wrong shape" pitfall `[CITED: .planning/research/SUMMARY.md:39,107,183]`.

### Tertiary (LOW confidence)
- Context7 was unavailable this session (monthly quota exceeded), so no Context7 digest backs any claim here; every pydantic claim above was instead executed locally on the pinned version and cross-checked against the official docs page.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - no new packages; versions read from the installed environment; the no-new-runtime-dep test already exists.
- Architecture: HIGH - the full seam (models → generated schema → real-payload validation → workflow gate) was prototyped against real emitter output this session.
- Pitfalls: HIGH for the pydantic/emitter traps (observed, not speculated); MEDIUM for the pre-v0.2 baseline reading (A1) and live-test classification details.

**Research date:** 2026-12-22
**Valid until:** 2027-01-21 (30 days; pydantic schema-generation APIs and the pinned repo shapes are stable, but re-verify if pydantic is upgraded)
