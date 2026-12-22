---
phase: 06-frozen-v1-schemas
fixed_at: 2026-12-22T15:12:00Z
review_path: .planning/phases/06-frozen-v1-schemas/06-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 6: Code Review Fix Report

**Fixed at:** 2026-12-22T15:12:00Z
**Source review:** `.planning/phases/06-frozen-v1-schemas/06-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 6 (2 warnings, 4 info)
- Fixed: 6
- Skipped: 0

**Verification:** The final gate ran in this session's checkout
(`/home/pengwin/.paseo/worktrees/0uuzkugp/jobless-yak`, branch `docs/discuss-phase-1`) directly:
`workflow.use_worktrees` is `false`, so no separate worktree was created.
`uv run pytest -q` → 567 passed, 18 skipped; `uv run ruff check` → clean;
`uv run ruff format --check .` → 90 files already formatted.

## Fixed Issues

### WR-01: Live artifact test treats deployment lag as a schema failure

**Files modified:** `tests/live/test_published_schemas.py`
**Commit:** `f7e1922`
**Applied fix:** The live test now fetches the schema published beside each artifact
(`{site}/schemas/v1/{name}.v1.schema.json`) and skips when it differs from this checkout's
committed schema (deploy lag), when it is not deployed, or on a transport error. 403/429 join
404/5xx as transient statuses. Only a 200 artifact under a matching deployed contract is
validated, so a reachable-but-older deployment can never fail the live job. The probe helpers
(`_get`, `_require_ok`, `_require_current_contract`) are covered by four offline regression tests
(stale schema skips, matching schema proceeds, missing schema skips, transient statuses and
transport errors skip while 400 still fails). Live tests now carry `@pytest.mark.live`
individually so the regression tests run in the default offline suite.

### WR-02: v1 immutability is documented but not enforced

**Files modified:** `tests/test_published_schemas.py`
**Commit:** `d7215b7`
**Applied fix:** Added a `SCHEMA_SHA256` lock pinning the committed bytes of each v1 schema, a
parametrized `test_v1_schema_bytes_are_frozen` whose failure message says to publish v2 at a new
`$id` instead, and `test_schema_lock_covers_every_artifact` so a new artifact cannot escape the
lock. Verified the lock fails when a schema byte changes (temporary mutation reverted with
`git checkout --`). `--write` is unchanged; changing v1 now requires a deliberate, reviewed lock
update.

### IN-01: `price_multiplier` / `next_price_change` never exercised against real output

**Files modified:** `tests/test_published_schemas.py`
**Commit:** `d0d44c4`
**Applied fix:** Added `test_price_multiplier_explanation_validates`, which runs the publish
selection at a forced weekday peak instant (`--at 2026-12-22T02:00:00Z --price-basis now
--prefer heavy=opencode-go/alpha-flash`), validates the payload against the v1 model, and asserts
`price_multiplier == 2.0` and `next_price_change == {"at": "2026-12-22T04:00:00Z", "multiplier":
1.0}`.

### IN-02: `validate_dir` does not catch undecodable payload files

**Files modified:** `scripts/published_schemas.py`, `tests/test_published_schemas.py`
**Commit:** `f5cd57a`
**Applied fix:** `validate_dir` now passes payload bytes to `model_validate_json` (pydantic
decodes UTF-8 itself), so a non-UTF-8 file becomes an attributed `ValidationError` instead of an
escaping `UnicodeDecodeError`. Added `test_undecodable_payload_is_reported`, which asserts the
`select.json:` attribution, exit 1 (never 4), and no traceback.

### IN-03: Payload-matrix tests assume the frozen fixture's exact shape

**Files modified:** `tests/test_published_schemas.py`
**Commit:** `8fe7ddb`
**Applied fix:** `_mutated_rich_snapshot` now asserts every explanation id is a snapshot model,
asserts the free pick is one too, excludes the free pick from the unpicked search (so it can no
longer silently clear the ZDR privacy set up two lines earlier), and asserts an unpicked model
exists. `test_broken_payload_exits_1` now asserts explanations/rows are non-empty before indexing
and only interpolates `model_id` when it is not `None`.

### IN-04: How-to overstates schema coverage

**Files modified:** `docs/how-to/consume-published-json.md`
**Commit:** `df24a52`
**Applied fix:** The sentence now names only `select.json`, `models.json` and `free-matrix.json` as
schema-covered and says the `required` teeth live on the object roots and every array row.

---

_Fixed: 2026-12-22T15:12:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
