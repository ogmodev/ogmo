# Phase 5: Free-Matrix ZDR Fields & Consumer Recipes - Pattern Map

**Mapped:** 2026-12-21
**Files analyzed:** 11 (6 new, 5 modified/extended)
**Analogs found:** 10 / 11 (only the optional `.jq` gate file has no in-repo analog)

Every analog path below was verified git-tracked (`git ls-files -- <path>` non-empty) before being named. No gitignored mirror paths are used.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `scripts/build_free_matrix.py` (NEW) | script / builder | batch transform (snapshot in → JSON rows out) | `scripts/render_optimizer_issue.py` (+ `scripts/refresh_test_fixtures.py` for the simpler argparse/Path form) | role-match |
| `scripts/free_matrix_contract.jq` (NEW, optional) | config / validation gate | transform | none (no `.jq` file exists in the repo) | none |
| `.github/workflows/run-optimizer.yml` (MOD) | config / CI workflow | batch | itself: the jq loop to delete (lines 354-370) and its existing `jq -e` gates (lines 330-338) | exact (self) |
| `scripts/optimizer_issue/analysis.py` (MOD) | utility / renderer | transform | itself: `_render_free_matrix_section` (lines 42-63) | exact (self) |
| `docs/how-to/consume-published-json.md` (MOD) | docs / how-to | n/a (documentation) | itself: existing `jq` recipe block (lines 53-55) | exact (self) |
| `docs/reference/outputs.md` (MOD) | docs / reference | n/a (documentation) | itself: published-artifacts table (lines 344-357) and contract-stability section (lines 363-374) | exact (self) |
| `tests/test_build_free_matrix.py` (NEW) | test | n/a | `tests/test_render_issue.py` | role-match |
| `tests/test_consumer_recipes.py` (NEW) | test | file-I/O + subprocess | `tests/test_run_optimizer_script.py` + `tests/test_docsify_pages.py` | role-match |
| `tests/fixtures/recipe/select.json` (NEW) | fixture | n/a | `_select_payload()` in `tests/test_render_issue.py` (lines 30-93) | role-match |
| `tests/fixtures/recipe/free-matrix.json` (NEW) | fixture | n/a | inline free-matrix fixture in `tests/test_render_issue.py` (lines 574-578) | partial |
| `tests/test_render_issue.py` (EXTEND) | test | n/a | itself: `test_render_analysis_markdown_and_cli` (lines 548-622) | exact (self) |

## Pattern Assignments

### `scripts/build_free_matrix.py` (script, batch transform)

**Primary analog:** `scripts/render_optimizer_issue.py` (tracked). **Secondary analog:** `scripts/refresh_test_fixtures.py` (tracked).

**Module/entrypoint pattern** (`scripts/render_optimizer_issue.py:1-9, 199-221`):
```python
#!/usr/bin/env python3
"""Render GitHub-pretty markdown from opencode-go-model-optimizer JSON and script output."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any
...
def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    ...
    if markdown is None:
        sys.stderr.write(
            "Error: one of --select-json, --ci-dir, or PR comment "
            "status/stderr flags with JSON inputs must be specified.\n"
        )
        return 1
    ...
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

**argparse + file-output pattern** (`scripts/refresh_test_fixtures.py:165-183`):
```python
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", help="Local snapshot.json to rename (default: download)")
    ...
    parser.add_argument("--out", default=str(OUT_PATH), help="Output fixture path")
    args = parser.parse_args(argv)

    renamed = rename_snapshot(_load_source(args.input, args.url))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(renamed, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(renamed['models'])} renamed models)")
    return 0
```

**JSON write helper convention** (`scripts/optimizer_issue/common.py:456-458`) — copy this exact dump shape (indent=2, trailing newline, never `exclude_none`):
```python
def _write_json(path: str | Path, obj: Any) -> None:
    """Write an object as indented JSON with a trailing newline."""
    _write_text(path, json.dumps(obj, indent=2) + "\n")
```

**Core pipeline pattern to compose** (`src/opencode_go_model_optimizer/cli.py:575-584`):
```python
def _prepare_selection_context(
    args: argparse.Namespace,
) -> tuple[LoadedSnapshot, list[NormalizedModel], str, SelectionCriteria]:
    """Load an AA-enabled snapshot, apply its effective plan, and build Pareto criteria."""
    loaded = _loaded_snapshot(args, plan=args.plan, path=args.snapshot)
    snap = loaded.snapshot
    plan = effective_plan(snap.plan, args.plan, snap.models)
    models = attach_health(plan_models(snap.models, plan), snap.metadata)
    criteria = replace(_criteria_from_args(args), plan=plan)
    return loaded, models, plan, criteria
```

Reuse `load_snapshot` (`src/.../ingest/snapshot.py:371-374`), `plan_models` (`snapshot.py:86-88`, deep-copies), `attach_health` (`snapshot.py:91-97`), `effective_plan` (`ingest/models.py:256-260`), `select_tiers` (`engine/tiers.py:284-289`), and `TierSelection.primary` (`tiers.py:99-107`).

**Row projection pattern** (`src/.../ingest/models.py:45-57`) — the ZDR source; read attributes, never text:
```python
class Privacy(BaseModel):
    """Data-handling and region requirements from the Go models API and docs Privacy section."""

    trains_on_data: bool | None = None
    retention_days: int | None = None  # None: "Not ZDR" or unknown
    zdr: bool | None = None  # True only for "0 days"
    ...
    limited_regions: bool = False
```

**Error handling:** catch `BenchmarksUnavailableError` / `CapabilityGateError` (`engine/tiers.py:44, 56`) per combo and emit an all-null row; keep `main` returning `0` by default (A6 in RESEARCH.md). Use the `sys.stderr.write(...)` + `return 1` form above only for hard argument/IO failures.

**Empty pick:** `selection.primary.get("free") or None` — `_allocate_tiers` fills every standard tier with `""` (`tiers.py:271-273`).

**No reimplementation:** do not re-rank free models; `select_tiers` is the only selection path.

---

### `scripts/free_matrix_contract.jq` (config, transform) — OPTIONAL

**No analog found.** No `.jq` file exists in the repository today. Use the gate expression from RESEARCH.md § Pattern 3 verbatim (it was executed on jq 1.8.2: accepts valid rows; rejects `zdr_eligible: "Error"`, `retention_days: "None"`, and a dropped `limited_regions` key; accepts `zdr_eligible: false`). If the planner prefers an inline expression in the workflow, the same expression can live in the YAML `jq -e` line, but then pytest cannot execute the same bytes.

---

### `.github/workflows/run-optimizer.yml` (config, batch) — MODIFIED

**Analog:** the file itself.

**Block being deleted** (lines 354-370) — the sentinel-producing loop:
```yaml
          free_matrix='[]'
          while IFS='|' read -r label flags; do
            read -r -a flag_args <<< "$flags"
            model_id="Error"
            if selection="$(uv run opencode-go-model-optimizer select --plan "$OPTIMIZER_PLAN" \
              "${snapshot_args[@]}" --format json "${flag_args[@]}" 2>/dev/null)"; then
              model_id="$(jq -r '.tiers.free // "None"' <<< "$selection")" || model_id="Error"
            fi
            free_matrix="$(jq --arg label "$label" --arg flags "$flags" --arg model_id "$model_id" \
              '. + [{label: $label, flags: $flags, model_id: $model_id}]' <<< "$free_matrix")"
          done <<'EOF'
          Default (no training, region locked)|
          Allow free training|--allow-free-training
          Allow global region|--allow-global-region
          Allow both (CI setting)|--allow-global-region --allow-free-training
          EOF
          jq . <<< "$free_matrix" > out/free-matrix.json
```

**Existing `jq -e` gate style to copy** (lines 330-338) — the workflow already gates artifacts with `jq -e ... >/dev/null`:
```yaml
            for p in go go-plus go-teams; do
              jq -e --arg p "$p" '.plans[$p]' out/site/select.json \
                > "out/plans/${p}.json" 2>> out/plans.err || optimizer_status=$?
            done
            if ! jq -e '.plans | has("go") and has("go-plus") and has("go-teams")' \
              out/site/select.json >/dev/null; then
              echo "::error::select.json is missing one or more plans."
              optimizer_status=1
            fi
```

**Existing script-invocation style** (lines 375-390):
```yaml
            uv run python scripts/render_optimizer_issue.py \
              --select-json out/site/select.json \
              ...
              --free-matrix-json out/free-matrix.json \
```

**Downstream consumers stay unchanged:** `--free-matrix-json out/free-matrix.json` (line 386) and `cp out/free-matrix.json out/site/free-matrix.json` (line 403).

**Workflow-text contract tests already exist** in `tests/test_docsify_pages.py:326-338` (`assert "jq -e --arg p" in workflow_text`, `assert "cp out/free-matrix.json out/site/free-matrix.json" in workflow_text`); the new contract test for "loop gone / builder invoked / gate present" should follow that assertion style (see test assignment below).

---

### `scripts/optimizer_issue/analysis.py` (utility, transform) — MODIFIED

**Analog:** the function itself.

**Pattern to fix** (lines 42-63):
```python
def _render_free_matrix_section(free_matrix: list[dict[str, Any]]) -> list[str]:
    table_rows = [
        [
            row.get("label", "Default"),
            f"`{row.get('flags', '')}`",
            f"`{row.get('model_id', 'None')}`",
        ]
        for row in free_matrix
    ]
    mids = [_short_model_id(r.get("model_id") or "None") for r in free_matrix]
    nodes = [(f"S{i}", r.get("label") or f"Setting {i + 1}") for i, r in enumerate(free_matrix)]
    edges = [(f"S{i}", sanitize_mermaid_id(mid, "M_"), mid) for i, mid in enumerate(mids)]
```

Pitfall 4: `row.get("model_id", "None")` returns the stored `None` (not the default) once the builder writes `model_id: null`. Change the table cell to `row.get("model_id") or "-"` and keep `_short_model_id(r.get("model_id") or "None")` for the Mermaid graph. `_short_model_id` lives in `scripts/optimizer_issue/common.py:69`.

---

### `docs/how-to/consume-published-json.md` (docs) — MODIFIED

**Analog:** the file itself.

**Existing recipe style** (lines 48-59) — the new marked recipes extend this section and keep the same `jq`-first phrasing:
````markdown
## Use fallbacks

The CI publisher runs `select --format json --explain --top-n 3`, so each paid tier normally has an
ordered fallback chain:

```bash
jq -r '.plans["go-plus"].fallbacks.heavy[]?' select.json
```

Try the primary pick first. Move to the next candidate when the primary is unavailable in your
client, or when you want to spread work across providers.
````

**Conventions to preserve:** artifact URL prose lives outside code blocks (lines 8-18); download commands belong in prose/their own un-marked block so marked blocks run offline (RESEARCH Pattern 4); relative doc links are checked by `test_relative_doc_links_resolve` (`tests/test_docsify_pages.py:457-474`) so any new link must resolve.

**Required recipe set** (RESEARCH Pattern 5, all executed on jq 1.8.2): ordered chain, v1 `agent` form, v2 plugin-options form, ZDR-only filter. Marker convention: `<!-- recipe: <name> -->` immediately before the fenced `bash` block.

---

### `docs/reference/outputs.md` (docs) — MODIFIED

**Analog:** the file itself.

**Published-artifacts table row to update** (line 353):
```markdown
| `free-matrix.json` | Free pick under each privacy and region flag combination |
```
Document the new ZDR keys and the `model_id: null` (was `"Error"`/`"None"`) change here, per RESEARCH.md § Runtime State Inventory.

**Contract language to extend, not contradict** (lines 363-374): additive fields are safe; a key removal/rename needs owner sign-off. The sentinel→null change is observable, so it needs the explicit note. Privacy-record field table (lines 193-205) is the reference for naming `zdr`/`trains_on_data`/`retention_days`/`limited_regions`.

---

### `tests/test_build_free_matrix.py` (test)

**Analog:** `tests/test_render_issue.py` (tracked).

**Standalone-script import pattern** (`tests/test_render_issue.py:12-16`):
```python
from tests.conftest import STAMPS_NOV28, load_script
from tests.factories import make_model

_SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "render_optimizer_issue.py"
_MOD = load_script("render_optimizer_issue", _SCRIPT_PATH)
```
`load_script` is defined at `tests/conftest.py:157-163`. Use it as
`_MOD = load_script("build_free_matrix", _SCRIPT_PATH)` so the builder is tested in-process without polluting `sys.path`.

**Snapshot fixture pattern** (`tests/factories.py:53-76` + `tests/conftest.py:185-201`):
```python
def write_snapshot(path: Path, models: Iterable[NormalizedModel] = (), **kwargs: Any) -> Path:
    """Build a snapshot with :func:`make_snapshot` and save it to ``path``."""
    save_snapshot(make_snapshot(models, **kwargs), path)
    return path
```
Use `make_model(...)` (`factories.py:21-50`) for tri-state privacy models, `write_snapshot` for temp snapshots, and the `snap_path` fixture (`conftest.py:198-201`) for the real fixture-backed cases. `create_temp_snapshot` (`conftest.py:185-195`) loads `tests/fixtures/live_snapshot.json`.

**CLI subprocess smoke pattern** (`tests/test_render_issue.py:583-606`):
```python
    res = subprocess.run(
        [
            sys.executable,
            str(_SCRIPT_PATH),
            "--select-json",
            str(select_path),
            ...
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert res.returncode == 0
```

**Workflow-contract assertion style** (`tests/test_docsify_pages.py:326-338`):
```python
    assert "jq -e --arg p" in workflow_text
    assert ".plans[$p]" in workflow_text
    ...
    assert "cp out/free-matrix.json out/site/free-matrix.json" in workflow_text
```
For SC1c, read `.github/workflows/run-optimizer.yml` as text (via `_ROOT = Path(__file__).resolve().parents[1]`) and assert the while-loop heredoc is gone, `scripts/build_free_matrix.py` is invoked with `--snapshot out/snapshot.json`, and the `jq -e -f scripts/free_matrix_contract.jq` gate is present.

**Tri-state assertions:** assert `row["zdr_eligible"] is None` (not falsy) for unknown, `is False` for published not-ZDR, `is True` for proven ZDR, and the exact key set on failure rows (`set(row) == {...7 keys...}`).

---

### `tests/test_consumer_recipes.py` (test, file-I/O + subprocess)

**Analogs:** `tests/test_run_optimizer_script.py` (bash/subprocess) and `tests/test_docsify_pages.py` (docs text + fixture files).

**Docs-text loading pattern** (`tests/test_docsify_pages.py:13-18`):
```python
_ROOT = Path(__file__).resolve().parents[1]


@functools.cache
def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")
```

**Regex extraction pattern** (`tests/test_docsify_pages.py:462-464`) shows the house style of regex-parsing markdown:
```python
    link_re = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
    for page in pages:
        for raw in link_re.findall(page.read_text(encoding="utf-8")):
```

**Verbatim bash execution pattern** (`tests/test_run_optimizer_script.py:46-64`):
```python
def _run_script(
    bin_dir: Path,
    extra_env: dict[str, str],
    args: list[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    ...
    return subprocess.run(
        ["bash", str(_SCRIPT), *(args or [])],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
```
For recipes, run `subprocess.run(["bash", "-c", recipe_code], cwd=fixture_dir, capture_output=True, text=True)` where `fixture_dir` contains `select.json` and `free-matrix.json` under those exact names.

**jq guard:** `@pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")` (the repo's only skipif analog is `tests/live/test_console_hydration.py:136`; jq is present locally and on `ubuntu-latest`).

**Per-recipe assertions:** parametrize over extracted recipe names; for `fallback-chain` assert the exact primary-first list; for `zdr-only` assert only `true` rows; for both config forms `json.loads` the output and assert the same primary/chain.

---

### `tests/fixtures/recipe/select.json` (fixture)

**Analog:** `_select_payload()` in `tests/test_render_issue.py:30-93` (the shape to trim) and `tests/conftest.py:27-29` (fixture-loading convention):
```python
FIXTURES_DIR = Path(__file__).parent / "fixtures"
MDX_TEXT = (FIXTURES_DIR / "go_docs.mdx").read_text(encoding="utf-8")
CATALOGUE_HTTP_DATA = json.loads((FIXTURES_DIR / "catalogue_http.json").read_text(encoding="utf-8"))
```
Keep it minimal: `plans.go.tiers.heavy` + `plans.go.fallbacks.heavy` with a 3-element chain, a 1-element chain (another tier), and an absent `fallbacks` key (third tier) so `// []` is exercised. Do not include `explanations`.

---

### `tests/fixtures/recipe/free-matrix.json` (fixture)

**Analog:** inline fixture in `tests/test_render_issue.py:574-578`:
```python
    free_matrix_file = tmp_path / "free_matrix.json"
    _write_json(
        free_matrix_file,
        [{"label": "Default", "flags": "", "model_id": "opencode-go/free-default"}],
    )
```
Extend to the full 7-key row shape: `zdr_eligible` true/false/null rows, a failure row with `model_id: null` and all ZDR fields null, and a row where `trains_on_data` is `true` beside `zdr_eligible: true` (proves the fields are independent, not composite).

---

### `tests/test_render_issue.py` (test) — EXTENDED

**Analog:** the file itself, specifically `test_render_analysis_markdown_and_cli` (lines 548-622) which already exercises `--free-matrix-json` and asserts the rendered content:
```python
    assert "opencode-go/free-default" in content
    assert "flowchart LR" in content
```
Add a case where the free-matrix row carries `model_id: null` and assert the table renders `-` (or the chosen placeholder) and never the literal `` `None` ``; also assert the Mermaid node still renders.

## Shared Patterns

### Tri-state passthrough (never coerce)
**Source:** `src/opencode_go_model_optimizer/ingest/models.py:45-57`
**Apply to:** `scripts/build_free_matrix.py` row projection and `tests/fixtures/recipe/free-matrix.json`
```python
    trains_on_data: bool | None = None
    retention_days: int | None = None  # None: "Not ZDR" or unknown
    zdr: bool | None = None  # True only for "0 days"
```
Rules: `zdr_eligible` is `privacy.zdr` verbatim (never `or False`, never `bool(...)`); dump with `json.dumps` and no `exclude_none`; consumers use `select(.zdr_eligible == true)`, never `//` or bare truthiness.

### Standalone-script loading in tests
**Source:** `tests/conftest.py:157-163`, used by `tests/test_render_issue.py:12-16`
**Apply to:** `tests/test_build_free_matrix.py`
```python
def load_script(name: str, path: Path) -> ModuleType:
    """Import a standalone script as a module without adding it to ``sys.path``."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
```

### JSON file I/O in scripts and tests
**Source:** `scripts/optimizer_issue/common.py:437-465`
**Apply to:** builder output writing and test fixture setup
```python
def _load_json(path: str | Path) -> Any:
    """Load JSON from a file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: str | Path, obj: Any) -> None:
    """Write an object as indented JSON with a trailing newline."""
    _write_text(path, json.dumps(obj, indent=2) + "\n")
```

### Snapshot factories for unit tests
**Source:** `tests/factories.py:21-76` (`make_model`, `make_snapshot`, `write_snapshot`), `tests/conftest.py:185-201` (`create_temp_snapshot`, `snap_path`)
**Apply to:** builder tests for ZDR true/false/unknown, no-privacy picks, failure combos and empty free picks.

### Subprocess + workflow-text contract tests
**Source:** `tests/test_run_optimizer_script.py:46-64`, `tests/test_docsify_pages.py:13-18, 175-180, 326-338`
**Apply to:** `tests/test_consumer_recipes.py` (bash -c verbatim recipe execution) and `tests/test_build_free_matrix.py::test_workflow_uses_builder` (workflow text assertions).

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `scripts/free_matrix_contract.jq` (optional) | config / validation gate | transform | The repository has no `.jq` files; the gate expression is fully specified in RESEARCH.md § Pattern 3 and was executed this session. If the planner wants an analog-based approach instead, put the expression inline in the workflow and test it through the workflow text, at the cost of not executing the same bytes in pytest. |

## Metadata

**Analog search scope:** `scripts/`, `scripts/optimizer_issue/`, `src/opencode_go_model_optimizer/{ingest,engine}/`, `tests/`, `tests/fixtures/`, `docs/how-to/`, `docs/reference/`, `.github/workflows/`
**Files scanned:** 15 analogs read (render_optimizer_issue.py, refresh_test_fixtures.py, pareto_check.py, optimizer_issue/{common,analysis}.py, tests/{conftest,factories,test_render_issue,test_run_optimizer_script,test_docsify_pages}.py, ingest/models.py, ingest/snapshot.py, engine/{tiers,criteria}.py, cli.py excerpt, docs/how-to/consume-published-json.md, docs/reference/outputs.md, run-optimizer.yml excerpt)
**Tracked-source check:** all named analog paths are git-tracked.
**Pattern extraction date:** 2026-12-21
