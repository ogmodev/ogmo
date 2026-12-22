# Phase 6: Frozen v1 Schemas - Pattern Map

**Mapped:** 2026-12-22
**Files analyzed:** 10 (1 new script, 3 generated schema artifacts, 2 new test modules, 4 modified files)
**Analogs found:** 7 / 10 (the three generated schema JSON files have no in-repo analog)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `scripts/published_schemas.py` (new) | utility / build script (contract module) | transform + file-I/O | `scripts/build_free_matrix.py` (script shape); `src/opencode_go_model_optimizer/ingest/models.py` (pydantic model style) | role-match |
| `docs/schemas/v1/select.v1.schema.json` (new, generated) | config / static artifact | static | none (only placement analog: `docs/assets/*.svg`) | none |
| `docs/schemas/v1/models.v1.schema.json` (new, generated) | config / static artifact | static | none | none |
| `docs/schemas/v1/free-matrix.v1.schema.json` (new, generated) | config / static artifact | static | none | none |
| `tests/test_published_schemas.py` (new) | test | batch / validation | `tests/test_build_free_matrix.py` (primary); `tests/test_baseline_golden.py`, `tests/test_docsify_pages.py` (secondary) | exact |
| `tests/live/test_published_schemas.py` (new) | test (live) | request-response | `tests/live/test_contract.py` + `tests/live/conftest.py` | exact |
| `.github/workflows/run-optimizer.yml` (modify) | config (CI workflow) | event-driven pipeline | itself (existing gate/upload steps) | exact |
| `scripts/optimizer_issue/data_page.py` (modify) | utility (Markdown renderer) | transform | itself (`artifact_rows`) | exact |
| `docs/reference/outputs.md` (modify) | docs | static | itself (`Published artifacts`, `Contract stability`) | exact |
| `docs/how-to/consume-published-json.md` (modify) | docs | static | itself (artifact sections) | exact |

## Pattern Assignments

### `scripts/published_schemas.py` (utility / build script, transform + file-I/O)

**Primary analog:** `scripts/build_free_matrix.py`

**Module docstring + import pattern** (`scripts/build_free_matrix.py:1-27`):
```python
#!/usr/bin/env python3
"""Build the published free-matrix rows from a snapshot: one row per flag combo.
...
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from opencode_go_model_optimizer.engine.criteria import SelectionCriteria
...
```
Copy this shape: `from __future__ import annotations`, stdlib imports grouped first
(`argparse`, `json`, `pathlib`, `typing`), then `pydantic` and project imports.

**Declarative contract constants at module top** (`scripts/build_free_matrix.py:29-55`):
```python
# One entry per published row: (label, flag string shown to consumers, criteria overrides).
COMBOS: tuple[tuple[str, str, dict[str, Any]], ...] = (...)

_ZDR_KEYS = ("zdr_eligible", "trains_on_data", "retention_days", "limited_regions")

@dataclass(frozen=True)
class FreeMatrixRow:
    """One published free-matrix row; every field is always present."""
    label: str
    flags: str
    model_id: str | None
    ...
```
Phase 6 equivalent: one `SCHEMA_DIR` constant and one `ARTIFACTS` mapping
(`name -> (filename, model)`), with file paths derived from the single constant
(RESEARCH.md Pattern 2 / Pitfall 7).

**Pure build function + thin `main`** (`scripts/build_free_matrix.py:70-122`):
```python
def build_rows(
    snapshot_path: Path, plan: str | None, *, at: datetime | None = None
) -> list[FreeMatrixRow]:
    """Build one row per flag combo from one loaded snapshot."""
    ...

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True, help="Snapshot JSON to read")
    ...
    args = parser.parse_args(argv)
    rows = [asdict(row) for row in build_rows(args.snapshot, args.plan, at=args.at)]
    text = json.dumps(rows, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
```
Copy: `main(argv: list[str] | None = None) -> int`, typed `Path` arguments,
`raise SystemExit(main())`, and parent-directory creation before writes. For Phase 6
the verbs are `--write` / `--check` / `--validate-dir`, and `main` must return `1`
on any drift/validation error (never `4`).

**Pydantic model style** (`src/opencode_go_model_optimizer/ingest/models.py:8,22-58`):
```python
from pydantic import BaseModel, Field, PrivateAttr, StrictBool, field_serializer, field_validator

class TokenCost(BaseModel):
    """Token pricing in USD per 1M tokens; None means the price is not published."""
    input: float | None = None
    output: float | None = None
    cache_read: float | None = None
    cache_write: float | None = None

class Privacy(BaseModel):
    """Data-handling and region requirements from the Go models API and docs Privacy section."""
    trains_on_data: bool | None = None
    retention_days: int | None = None  # None: "Not ZDR" or unknown
    zdr: bool | None = None  # True only for "0 days"
    ...
```
Phase 6 differs deliberately: schema-only models use `ConfigDict(extra="allow")`
and **no defaults** on required container fields, so `required[]` gets teeth
(RESEARCH.md Pattern 1). Do not reuse `Privacy` itself as the schema model for
that reason (every ingest field has a default).

**Error/exit discipline to copy from the workflow gate, not from the optimizer**
(`.github/workflows/run-optimizer.yml:354-362`):
```yaml
uv run python scripts/build_free_matrix.py \
  --snapshot out/snapshot.json \
  --plan "$OPTIMIZER_PLAN" \
  --output out/free-matrix.json
if ! jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null; then
  echo "::error::free-matrix.json violates the published contract (scripts/free_matrix_contract.jq)"
  jq . out/free-matrix.json >&2 || true
  exit 1
fi
```
The validator should print `filename: <pydantic error locations>` (never payload
bodies or env) and return `1`.

**Do NOT copy:** the optimizer's exit-4 classification
(`.github/workflows/run-optimizer.yml:345-347`):
```bash
if [[ "$optimizer_status" -eq 4 ]]; then
  echo "Pareto unavailable (exit 4; transient Artificial Analysis failure, no fallback used)."
fi
```
Exit 4 is the AA-transient neutral signal; a schema failure is a plain failure.

---

### `docs/schemas/v1/*.schema.json` (config / static artifact, generated)

**No analog in the codebase.** There is currently no `*.json` or `*.schema.json`
file anywhere under `docs/` (verified: `find docs -name '*.json' -o -name '*.schema*'`
returns nothing). These files are pure output of `scripts/published_schemas.py --write`
and must never be hand-edited.

Related-but-not-analog patterns:
- Static docs assets are committed under `docs/` and published by
  `cp -a docs/. out/site/` (`.github/workflows/run-optimizer.yml:364-365`), e.g.
  `docs/assets/favicon.svg`, `docs/assets/mark.svg`, `docs/assets/theme.css`.
- `tests/test_docsify_pages.py:511-571` scans every `docs/**/*.json` for hardcoded
  personal/repo identifiers, so the generated schema files must not contain a
  contributor login.
- `tests/test_docsify_pages.py:457-474` resolves relative Markdown links, so the
  data-page/docs links to `schemas/v1/*.schema.json` must point at files that
  actually exist under `docs/`.

Use RESEARCH.md § Code Examples (array roots, `json_schema_extra`) for the content.

---

### `tests/test_published_schemas.py` (test, batch / validation)

**Primary analog:** `tests/test_build_free_matrix.py`

**Module header: root paths, script loading, fixture paths** (`tests/test_build_free_matrix.py:22-37`):
```python
_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT_PATH = _ROOT / "scripts" / "build_free_matrix.py"
_MOD = load_script("build_free_matrix", _SCRIPT_PATH)
_FIXTURE = _ROOT / "tests" / "fixtures" / "live_snapshot.json"
_WORKFLOW = _ROOT / ".github" / "workflows" / "run-optimizer.yml"
_CONTRACT = _ROOT / "scripts" / "free_matrix_contract.jq"
_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
_KEYS = (...)
```
Phase 6 equivalent: `_SCHEMA_DIR`, `_SCRIPT`, `_WORKFLOW`, `_FIXTURE`, and the frozen
`PRE_V0_2_*` constants from RESEARCH.md § Pitfall 8.

**Emitter-first payload test** (`tests/test_build_free_matrix.py:71-85`):
```python
def test_builder_matches_cli_free_pick(capsys: pytest.CaptureFixture[str], snap_path: Path) -> None:
    rows = _MOD.build_rows(snap_path, "go", at=_AT)
    for row, (_label, flags, _overrides) in zip(rows, _MOD.COMBOS, strict=True):
        payload = run_cli_json(
            capsys,
            "select",
            "--plan",
            "go",
            "--snapshot",
            str(snap_path),
            "--at",
            _AT.isoformat(),
            *shlex.split(flags),
        )
        assert (payload["tiers"]["free"] or None) == row.model_id
```
Copy for the payload matrix: generate `select.json` through `run_cli_json`, models rows
through `build_models_rows`, free-matrix through `_MOD.build_rows`; never hand-write
mock payloads.

**Subprocess CLI test** (`tests/test_build_free_matrix.py:119-128`):
```python
def test_cli_writes_bare_array(tmp_path: Path) -> None:
    output = tmp_path / "free-matrix.json"
    subprocess.run(
        [sys.executable, str(_SCRIPT_PATH), "--snapshot", str(_FIXTURE), "--output", str(output)],
        check=True,
    )
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert isinstance(payload, list)
```
Use the same `subprocess.run([sys.executable, ...])` shape for the broken-payload
`--validate-dir` test and assert `returncode == 1` and `!= 4`.

**Workflow-wiring test** (`tests/test_build_free_matrix.py:255-272`):
```python
def test_workflow_uses_builder() -> None:
    """CI builds the artifact once with the typed builder, gates it, then publishes."""
    text = _WORKFLOW.read_text(encoding="utf-8")
    assert "scripts/build_free_matrix.py" in text
    ...
    # A gate failure must surface the offending artifact, not exit silently.
    assert "::error::free-matrix.json violates the published contract" in text
    assert "jq . out/free-matrix.json >&2" in text
```
Phase 6 asserts step ordering, presence of `steps.schema.outcome == 'success'` in the
upload block, absence of `continue-on-error`, and `UV_NO_SYNC` (RESEARCH.md Code
Examples § Workflow wiring test).

**Secondary analogs:**

`tests/test_baseline_golden.py:120-148` - key-set lock and dependency lock:
```python
def test_baseline_golden_key_set_lock(snap_path, capsys):
    data = _publish_select(snap_path, capsys)
    assert set(data) == {
        "excluded", "explanations", "fallbacks", "generated_at", ...
    }

def test_runtime_dependencies_lock():
    with (REPO_ROOT / "pyproject.toml").open("rb") as fh:
        dependencies = tomllib.load(fh)["project"]["dependencies"]
    ...
    assert names == {"httpx", "pydantic"}
```
The same "read the payload, assert exact key set" shape becomes the pre-v0.2
superset test; the dependency lock test already guards REQ-007 criterion 4.

`tests/test_docsify_pages.py:326-363` - workflow text slicing:
```python
select_block = workflow_text.split("The consumer endpoint", 1)[1].split(
    'if [[ "$optimizer_status" -eq 0 ]]', 1
)[0]
...
assert workflow_text.index("Upload Docsify site artifact") < workflow_text.index(
    "Fail if the optimizer failed"
)
```
Use `text.split(<step name>, 1)[1].split("- name:", 1)[0]` to scope assertions to
one YAML step instead of matching the whole workflow.

`tests/test_docsify_pages.py:457-474` - relative link resolution (will validate the
new schema links):
```python
for page in pages:
    for raw in link_re.findall(page.read_text(encoding="utf-8")):
        ...
        resolved = (page.parent / target).resolve()
        assert resolved.exists(), f"{page.relative_to(_ROOT)} links to missing file: {target}"
```

---

### `tests/live/test_published_schemas.py` (test, live request-response)

**Primary analog:** `tests/live/test_contract.py`

**Live marker at module level** (`tests/live/test_contract.py:20`):
```python
pytestmark = pytest.mark.live
```
Collection is skipped unless `OCGO_LIVE=1` by `tests/live/conftest.py:10-16`:
```python
def pytest_collection_modifyitems(config, items):
    if os.environ.get("OCGO_LIVE") == "1":
        return
    skip = pytest.mark.skip(reason="live contract tests need OCGO_LIVE=1")
    for item in items:
        if item.get_closest_marker("live"):
            item.add_marker(skip)
```

**Transient-neutral HTTP check** (`tests/live/test_contract.py:114-122`):
```python
def test_status_feed_is_json(live_snapshot):
    """The status feed is reachable JSON with the expected structural keys (never values)."""
    with client_scope(None) as http:
        response = http.get(STATUS_URL)
    if response.status_code >= 500:
        pytest.skip("status feed temporarily failing")
    assert response.status_code == 200, "status host/path moved"
```
Copy exactly: `client_scope(None)` from
`opencode_go_model_optimizer.ingest.http`, `pytest.skip` on `httpx.HTTPError` and
404/5xx, `assert` only on structure. The schema validation itself
(`cls.model_validate_json(resp.text)`) is the one real failure. Never fetch AA or the
status feed from this test (RESEARCH.md Pattern 5).

---

### `.github/workflows/run-optimizer.yml` (config / CI workflow, event-driven)

**Analog:** itself. Modify two places.

**Step environment pattern** (`:301-309`) - the optimizer step already demonstrates the
`UV_NO_SYNC` idiom the new step must copy:
```yaml
      - name: Run optimizer
        id: optimizer
        env:
          OPTIMIZER_PLAN: ${{ inputs.plan || 'go' }}
          UV_NO_SYNC: "1"
          GITHUB_SERVER_URL: ${{ github.server_url }}
          GH_REPO: ${{ github.repository }}
          GITHUB_RUN_ID: ${{ github.run_id }}
          SITE_URL: ${{ steps.pages.outputs.base_url }}
        run: |
```
`setup-env` synced with `--no-dev` at `:167-170`, so the new step also sets
`UV_NO_SYNC: "1"` and uses no `${{ }}` interpolation inside `run:`.

**Gate + upload wiring** (`:408-418`):
```yaml
      # The site is published by publish-pages.yml from this artifact; splitting
      # the build upload from the deploy keeps the same-job upload→deploy race
      # ...
      - name: Upload Docsify site artifact
        if: always() && steps.optimizer.outputs.optimizer_status == '0' && hashFiles('out/site/_home.md') != ''
        uses: actions/upload-artifact@v7
        with:
          name: docs-site
          path: out/site
          retention-days: 1
```
Because of `always()`, a failed validation step alone does not block the upload.
Insert the schema step between `Run optimizer` and this upload, give it `id: schema`,
no `continue-on-error`, and extend the condition with
`&& steps.schema.outcome == 'success'`.

**Failure surfacing pattern** (`:420-426`):
```yaml
      - name: Fail if the optimizer failed
        if: steps.optimizer.outputs.optimizer_status != '0'
        env:
          OPTIMIZER_STATUS: ${{ steps.optimizer.outputs.optimizer_status }}
        run: |
          echo "::error::Optimizer failed (status=$OPTIMIZER_STATUS); no site was deployed."
          exit 1
```

**Downstream deploy dependency** (`publish-pages.yml:44-47`) - the reason a failed
step also protects the last-good deploy:
```yaml
    if: >-
      github.event_name == 'workflow_dispatch' ||
      github.event.workflow_run.conclusion == 'success'
```

---

### `scripts/optimizer_issue/data_page.py` (utility / renderer, transform)

**Analog:** itself.

**Artifact table rows** (`:79-104`):
```python
    artifact_rows = [
        [
            "[select.json](select.json ':ignore')",
            "All-plan consumer payload (`plans` map, each with picks, names, fallbacks and explanations)",
        ],
        ["[rank.json](rank.json ':ignore')", "Every model ranked by Pareto efficiency"],
        ["[models.json](models.json ':ignore')", "Status and AA ranking of every catalogue model"],
        *plan_rows,
        ...
        [
            "[free-matrix.json](free-matrix.json ':ignore')",
            "Free-tier picks under every privacy/region flag combination",
        ],
```
Add the schema link inside the same row (RESEARCH.md Code Examples § Data page link):
`"[select.json](select.json ':ignore') · [v1 schema](schemas/v1/select.v1.schema.json ':ignore')"`.
Keep the `':ignore'` suffix so Docsify does not try to render the JSON as a page.

**Rendered table helper** (`:143-150`):
```python
    sections = [
        ("## Rendered pages", ["Page", "Contents"], pages_rows),
        ("## Other choices and raw data", ["Artifact", "Contents"], artifact_rows),
        ...
    ]
    for heading, headers, rows in sections:
        lines.extend([heading, "", *render_markdown_table(headers, rows), ""])
```
Do not build Markdown table strings by hand; `render_markdown_table` comes from
`opencode_go_model_optimizer.formatters.markdown`.

---

### `docs/reference/outputs.md` (docs, static)

**Analog:** itself.

**Published-artifacts table** (`:344-357`):
```markdown
## Published artifacts

| Artifact | Contents |
| --- | --- |
| `select.json` | All-plan, all-profile consumer payload from `select --format json --explain --top-n 3 --all-profiles` |
| `rank.json` | Every available model ranked by Pareto metrics |
| `models.json` | Every catalogue model with `model_id`, `name`, `status`, ... |
...
| `free-matrix.json` | Free pick under each privacy and region flag combination, with ... |
```
Add the schema filenames beside each artifact (e.g. a `Schema` column or inline
`schema: v1/<name>.schema.json`) for `select.json`, `models.json` and `free-matrix.json`.

**Contract-stability section** (`:363-379`) is the place to state v1 immutability:
```markdown
## Contract stability

The `select`, `rank` and `diff` JSON output is a public contract for downstream consumers.
Additive fields are safe. Removing or renaming a key needs owner sign-off. ...
The four ZDR keys on each `free-matrix.json` row are additive. ...
```
Add: v1 is frozen; a breaking change publishes v2 at a new `$id`, never an in-place edit.

---

### `docs/how-to/consume-published-json.md` (docs, static)

**Analog:** itself.

**Canonical URL section** (`:8-18`):
```markdown
`select.json` is the consumer contract. One response contains every OpenCode plan. The canonical
URL is <https://ogmo.dev/ogmo/select.json>: ...
```
The schema `$id` base must match this published base
(`https://ogmo.dev/ogmo/schemas/v1/<name>.schema.json`).

**Per-artifact sections** (`:73-95`) show where a "Validate against the schema" note fits:
```markdown
## Filter free picks by ZDR eligibility

`free-matrix.json` is a bare array with one row per privacy and region flag combination. Download
it first:
...
```
Add the schema URL next to each artifact's download URL and one sentence on what
validation gives a consumer (open roots: unknown keys are additive-safe).

## Shared Patterns

### Emitter-first fixture generation
**Source:** `tests/conftest.py:130-149`, `tests/factories.py:21-76`,
`tests/test_build_free_matrix.py:71-85`
**Apply to:** payload tests in `tests/test_published_schemas.py`
```python
def run_cli_json(capsys: pytest.CaptureFixture[str], *argv: str) -> dict:
    """Run the CLI and parse its stdout as JSON."""
    return json.loads(run_cli(capsys, *argv))
```
Plus `make_model` / `write_snapshot` for the v0.2-rich snapshot and
`_MOD.build_rows` for free-matrix rows. No hand-written mock payloads.

### Standalone-script import in tests
**Source:** `tests/conftest.py:157-163`
**Apply to:** drift/validation tests importing `scripts/published_schemas.py`
```python
def load_script(name: str, path: Path) -> ModuleType:
    """Import a standalone script as a module without adding it to ``sys.path``."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
```

### Transient-neutral live checks
**Source:** `tests/live/test_contract.py:114-122`, `tests/live/conftest.py:10-16`
**Apply to:** `tests/live/test_published_schemas.py`
```python
    if response.status_code >= 500:
        pytest.skip("status feed temporarily failing")
    assert response.status_code == 200, "status host/path moved"
```
Skip on transport error/404/5xx; fail only on a schema violation; assert structure,
never model values or AA/status values.

### Exit-code classification (1 = real failure, 4 = AA transient)
**Source:** `.github/workflows/run-optimizer.yml:345-347`, `:358-362`, `:420-426`
**Apply to:** `scripts/published_schemas.py` and its subprocess tests
```bash
echo "::error::free-matrix.json violates the published contract (scripts/free_matrix_contract.jq)"
jq . out/free-matrix.json >&2 || true
exit 1
```
Never map schema errors onto the optimizer's exit-4 path, and always set
`UV_NO_SYNC: "1"` in the workflow step.

### Workflow text as a contract test
**Source:** `tests/test_build_free_matrix.py:255-272`,
`tests/test_docsify_pages.py:326-363`
**Apply to:** `tests/test_published_schemas.py -k workflow`
```python
text = _WORKFLOW.read_text(encoding="utf-8")
assert "scripts/build_free_matrix.py" in text
...
upload_block = text.split("Upload Docsify site artifact", 1)[1].split("- name:", 1)[0]
assert "steps.schema.outcome == 'success'" in upload_block
```
Scope assertions by splitting on the step name; assert both the ordering and the
negative (`continue-on-error` absent).

### Docs link integrity
**Source:** `tests/test_docsify_pages.py:457-474`
**Apply to:** new schema links in `data_page.py`, `docs/reference/outputs.md`,
`docs/how-to/consume-published-json.md`
```python
resolved = (page.parent / target).resolve()
assert resolved.exists(), f"{page.relative_to(_ROOT)} links to missing file: {target}"
```
Every relative schema link must resolve to a committed file under `docs/schemas/v1/`.
Also note `tests/test_docsify_pages.py:511-571` scans `docs/**/*.json` for hardcoded
owner identifiers, so generated schemas must stay free of personal logins.

## No Analog Found

Files with no close match in the codebase (planner should use RESEARCH.md patterns instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `docs/schemas/v1/select.v1.schema.json` | config / static artifact | static | No JSON Schema or static JSON artifact exists under `docs/` today; the file is generated output, not hand-written code |
| `docs/schemas/v1/models.v1.schema.json` | config / static artifact | static | Same |
| `docs/schemas/v1/free-matrix.v1.schema.json` | config / static artifact | static | Same |

## Metadata

**Analog search scope:** `scripts/`, `tests/`, `tests/live/`, `src/opencode_go_model_optimizer/`,
`docs/`, `.github/workflows/`, `pyproject.toml`
**Files scanned:** ~25 source/test/doc files opened or grepped; all named analogs verified
git-tracked with `git ls-files`
**Pattern extraction date:** 2026-12-22
