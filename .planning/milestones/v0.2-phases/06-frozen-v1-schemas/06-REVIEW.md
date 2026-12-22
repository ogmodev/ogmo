---
phase: 06-frozen-v1-schemas
reviewed: 2026-12-22T15:04:32Z
depth: deep
files_reviewed: 13
files_reviewed_list:
  - .github/workflows/run-optimizer.yml
  - docs/how-to/consume-published-json.md
  - docs/reference/outputs.md
  - docs/schemas/v1/free-matrix.v1.schema.json
  - docs/schemas/v1/models.v1.schema.json
  - docs/schemas/v1/select.v1.schema.json
  - scripts/optimizer_issue/data_page.py
  - scripts/published_schemas.py
  - tests/conftest.py
  - tests/live/__init__.py
  - tests/live/test_published_schemas.py
  - tests/test_published_schemas.py
  - tests/test_render_issue.py
findings:
  critical: 0
  warning: 2
  info: 4
  total: 6
  necessity: 0
status: findings_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-12-22T15:04:32Z
**Depth:** deep
**Files Reviewed:** 13
**Status:** findings_found

## Summary

Phase 6 was reviewed at deep depth: the contract module, the three committed schemas, the offline and live test modules, the workflow gate, the data-page links, the docs, and the shared `load_script` change.

What holds up: the pydantic-only seam is real (no `jsonschema` import, `pyproject.toml`/`uv.lock` untouched), the schema models mirror the actual emitters (I re-ran every key through `SelectPayload`/`PlanPayload` and found zero undeclared keys), and the committed schemas are byte-reproducible (`--write` leaves the tree clean). The full offline suite is green (557 passed, 18 skipped), `ruff check` and `ruff format --check .` are clean, and the workflow gate is correctly ordered and cannot upload after a failed validation. Beyond the fixture, I probed extra emitter variants (no `--explain`, `--top-n 1`, `--require-zdr`, single plan, `fast` profile, and a forced price-multiplier time) and all validated.

The two concerns worth fixing: the live artifact test misclassifies a reachable-but-older deployment as a schema failure (it is red against the real site today, verified), and v1 "immutability" has no executable guard - the drift test makes in-place v1 edits the path of least resistance. Four minor items follow. No critical or security findings.

## Warnings

### WR-01: Live artifact test treats deployment lag as a schema failure

**File:** `tests/live/test_published_schemas.py:36-47`
**Issue:** Only transport errors, 404 and 5xx are transient. A reachable but older deployment returns 200 and is asserted as a schema violation. Verified on 2026-12-22: the deployed `https://ogmo.dev/ogmo/{select,models,free-matrix}.json` (select `generated_at` `2026-12-22T10:57:11Z`) all fail `uv run python scripts/published_schemas.py --validate-dir`, because the site is built from `main` (`eb6e8b1`, v0.1 payloads) while this schema describes v0.2 output - explanations lack `health`/capability keys, `snapshot` lacks `status_*`, `settings` lacks five keys, models rows lack capabilities and `health`, free-matrix rows lack the four ZDR keys. `06-RESEARCH.md` Pitfall 9 explicitly named "a Pages deploy lag" as a flake to avoid. `live-tests` is `continue-on-error`, but the failure opens/updates the `monitor-live` issue. A fork with an older deploy, a rollback, or a failed optimizer run (so the site is never redeployed) stays red indefinitely. 403/429 responses would likewise be reported as "host/path moved".
**Fix:** fetch the schema published beside the artifact and skip on contract skew before validating with pydantic (no JSON-Schema library needed):

```python
schema_url = f"{_SITE_URL}/schemas/v1/{name}.v1.schema.json"
with client_scope(None) as http:
    try:
        schema_response = http.get(schema_url, timeout=15)
    except httpx.HTTPError as exc:
        pytest.skip(f"{name} schema unreachable: {exc}")
if schema_response.status_code != 200:
    pytest.skip(f"{name} schema not deployed yet ({schema_response.status_code})")
local = json.loads(_MOD.schema_path(name).read_text(encoding="utf-8"))
if json.loads(schema_response.text) != local:
    pytest.skip(f"{name}: deployed contract differs from this checkout (deploy lag)")
cls.model_validate_json(response.text)
```

The artifact and its schema ship in the same `docs-site` artifact, so an equal deployed schema makes the local pydantic model an exact stand-in for it; a differing one means the deployment is simply older. This also closes a second gap: nothing currently verifies that the schemas are actually deployed beside the artifacts.

### WR-02: v1 immutability is documented but not enforced

**File:** `scripts/published_schemas.py:266-285` (see also `tests/test_published_schemas.py:45-59`)
**Issue:** `docs/reference/outputs.md:381-382` promises v1 is frozen at its `$id` and a breaking change publishes v2, but `write_schemas()` regenerates the same `$id` in place and the drift test only asserts `committed == build_schemas()`. A breaking model change - dropping a declared optional property, widening a type, removing a `required` key from the models or free-matrix row - is normalized by `--write`, and the suite stays green because rows/objects accept extras. Only the `Explanation` required count is pinned (`tests/test_published_schemas.py:90-95`). This repo's convention is to lock contracts in tests (`tests/test_baseline_golden.py:120-137`), so the published contract is the one contract without a lock.
**Fix:** pin the committed bytes (or at least the required sets) so changing v1 requires a deliberate lock update:

```python
SCHEMA_SHA256 = {
    "select": "<sha256 of docs/schemas/v1/select.v1.schema.json>",
    "models": "<sha256 of docs/schemas/v1/models.v1.schema.json>",
    "free-matrix": "<sha256 of docs/schemas/v1/free-matrix.v1.schema.json>",
}

@pytest.mark.parametrize("name", sorted(SCHEMA_SHA256))
def test_v1_schemas_are_immutable(name: str) -> None:
    digest = hashlib.sha256(_MOD.schema_path(name).read_bytes()).hexdigest()
    assert digest == SCHEMA_SHA256[name], "v1 changed in place; publish v2 at a new $id instead"
```

## Info

### IN-01: `price_multiplier` / `next_price_change` never exercised against real output

**File:** `tests/test_published_schemas.py:215-262`
**Issue:** The frozen fixture's publish payload contains zero explanations with `price_multiplier` (its two multipliers only apply 01:00-04:00 and 06:00-10:00 UTC on weekdays), so `Explanation.price_multiplier` and `PriceChange` (`scripts/published_schemas.py:139-140`) are only validated by code reading. I forced the branch (`select ... --at 2026-12-22T02:00:00Z --price-basis now --prefer heavy=opencode-go/alpha-flash`) and the model accepted `{"at": "2026-12-22T04:00:00Z", "multiplier": 1.0}`, so the contract is right today - but a future drift there is uncaught.
**Fix:** add the forced invocation to the rich-payload matrix.

### IN-02: `validate_dir` does not catch undecodable payload files

**File:** `scripts/published_schemas.py:299-307`
**Issue:** `Path.read_text(encoding="utf-8")` can raise `UnicodeDecodeError`, which is not an `OSError`; a non-UTF-8 payload file escapes as a traceback instead of the attributed `filename: <loc>: <msg>` message (the exit is still non-zero and never 4, so the CI classification stays safe).
**Fix:** `cls.model_validate_json((path / filename).read_bytes())` (pydantic accepts bytes), or add `UnicodeDecodeError` to the `except` tuple.

### IN-03: Payload-matrix tests assume the frozen fixture's exact shape

**File:** `tests/test_published_schemas.py:184-212,342-346`
**Issue:** `by_full_id[model_id]` raises `KeyError` if any explanation id is not a snapshot model (an empty tier publishes the string `"None"`); `unpicked = next(...)` raises `StopIteration` when every model is picked, and it can select `free_pick`, silently overwriting the ZDR privacy set two lines earlier (the later assertion then fails with a confusing message); in the broken-payload test `model_id` can be `None` (a `TypeError` on `model_id not in proc.stderr`) and `payload[0]` assumes a non-empty models/free-matrix list. Everything passes today, but a fixture refresh would fail these tests confusingly.
**Fix:** look targets up with an explicit skip/assert, exclude `free_pick` from the `unpicked` search, and guard `if model_id is not None` (and assert rows exist) before indexing.

### IN-04: How-to overstates schema coverage

**File:** `docs/how-to/consume-published-json.md:20-23`
**Issue:** "Every published artifact has a v1 JSON Schema" is false: `rank.json`, `plans/*.json` and `snapshot.json` are published without one (`docs/reference/outputs.md:349-352` marks them `-`). For the array artifacts the `required` teeth are on each row, not on the root, so "Each root is open ... while `required` catches a removed contract key" is imprecise.
**Fix:** "`select.json`, `models.json` and `free-matrix.json` have v1 JSON Schemas: <...>. Each root is open - additive keys never fail - and the object roots and every array row carry `required` entries that catch a removed contract key."

---

_Reviewed: 2026-12-22T15:04:32Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
