---
phase: 06-frozen-v1-schemas
plan: 03
subsystem: testing
tags: [pytest, live-tests, json-schema, pydantic, docsify]

# Dependency graph
requires:
  - plan: 06-01
    provides: "scripts/published_schemas.py contract models + ARTIFACTS registry, and the committed v1 schemas under docs/schemas/v1/"
  - plan: 06-02
    provides: "the offline payload matrix and exit-code lock proving the v1 schemas against real emitters"
provides:
  - "tests/live/test_published_schemas.py: transient-neutral validation of deployed select/models/free-matrix artifacts and of a live-built free-matrix payload"
  - "scripts/optimizer_issue/data_page.py: v1 schema link beside select.json, models.json and free-matrix.json in data.md"
  - "docs/reference/outputs.md: v1 schema column plus the v1 immutability statement"
  - "docs/how-to/consume-published-json.md: canonical schema URLs for consumers"
  - "tests/live/__init__.py: package boundary that keeps the live module's basename distinct from the offline one"
affects: []

# Actuals (#2632) - same estimateTokens scale as the plan estimate (chars/4 of the realized diff).
actuals:
  tokens: 2532
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []  # no new dependency; pydantic and httpx were already runtime dependencies
  patterns:
    - "Live schema check: skip on httpx.HTTPError, 404 and 5xx; fail only on a 200 that violates the schema"
    - "Schema link beside each artifact with the Docsify ':ignore' suffix so the JSON is not rendered as a page"
    - "Docs relative links resolve to the same docs/schemas/v1 tree that the publish step copies"

key-files:
  created:
    - tests/live/test_published_schemas.py
    - tests/live/__init__.py
  modified:
    - scripts/optimizer_issue/data_page.py
    - docs/reference/outputs.md
    - docs/how-to/consume-published-json.md
    - tests/test_render_issue.py

key-decisions:
  - "The live test defaults to https://ogmo.dev/ogmo with an OCGO_SITE_URL override, so fork runs can validate their own Pages site"
  - "The live snapshot is retrieved through request.getfixturevalue and any failure skips, so an upstream status or console-profile outage never turns the schema check red"
  - "Schema links in data.md keep the ':ignore' suffix; rows still flow through render_markdown_table"
  - "outputs.md uses the relative ../schemas/v1 form because only that resolves from docs/reference/ for test_relative_doc_links_resolve"
  - "v1 is documented as frozen at its published $id: a breaking change publishes v2 at a new $id, never an in-place edit"

requirements-completed: [REQ-007]

coverage:
  - id: D1
    description: "Live validation of the deployed artifacts and of a live-built free-matrix payload, transient-neutral"
    requirement: REQ-007
    verification:
      - kind: integration
        ref: "uv run pytest tests/live/test_published_schemas.py -m live -q"
        status: pass
    human_judgment: true
    rationale: "The command proves collection and skipping offline (4 skipped, exit 0); validating the deployed Pages site needs OCGO_LIVE=1 and outbound HTTPS and was not run in this session."
  - id: D2
    description: "The data page links each v1 schema beside its artifact and every target resolves to a committed file"
    requirement: REQ-007
    verification:
      - kind: unit
        ref: "tests/test_render_issue.py#test_data_page_lists_every_catalogue_model"
        status: pass
    human_judgment: false
  - id: D3
    description: "Every relative schema link in the reference and how-to docs resolves"
    requirement: REQ-007
    verification:
      - kind: integration
        ref: "tests/test_docsify_pages.py#test_relative_doc_links_resolve"
        status: pass
    human_judgment: false
  - id: D4
    description: "v1 immutability is stated in the Contract stability section"
    requirement: REQ-007
    verification:
      - kind: other
        ref: "grep 'never an in-place edit of v1' docs/reference/outputs.md"
        status: pass
    human_judgment: false
  - id: D5
    description: "Phase freeze gate: idempotent schemas, untouched dependency surface, no JSON-Schema library, green suite and style gates"
    requirement: REQ-007
    verification:
      - kind: integration
        ref: "uv run python scripts/published_schemas.py --write && git status --porcelain -- docs/schemas/v1 pyproject.toml uv.lock (empty) && uv run pytest -q && uv run ruff check && uv run ruff format --check ."
        status: pass
    human_judgment: false

# Metrics
duration: 5min
completed: 2026-12-22
status: complete
plan_head_before: de0a6deb7f004e143a33aa22947985f9da65edf5
plan_head_after: bf0ba5ecaed7e6ea663044ece43abf3591cf8c9c
---

# Phase 6 Plan 3: Frozen v1 Schemas Summary

**Transient-neutral live schema validation of the deployed artifacts, v1 schema links in the data page and consumer docs, and a recorded phase freeze gate with a clean dependency surface**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-22T14:38:55Z
- **Completed:** 2026-12-22T14:44:00Z
- **Tasks:** 3
- **Files modified:** 6

## Accomplishments
- `tests/live/test_published_schemas.py` validates the deployed `select.json`, `models.json` and `free-matrix.json` against their v1 schema models, skipping on transport errors, 404 and 5xx: only a 200 response that violates the schema is red, and it never fetches Artificial Analysis or the status feed. It also builds the free-matrix payload in-process from the live snapshot and validates it (failed combos stay null rows, so no AA data is needed).
- A consumer can now find the v1 schema beside each artifact: `data.md` rows link `schemas/v1/<name>.v1.schema.json` (with `':ignore'`), `docs/reference/outputs.md` has a `v1 schema` column with relative links, and `docs/how-to/consume-published-json.md` names the three absolute schema URLs and explains open roots vs `required` teeth.
- v1 immutability is documented: a breaking change publishes v2 at a new `$id`, never an in-place edit of v1.
- The freeze gate is recorded green: `--write` is idempotent, `pyproject.toml`/`uv.lock` are untouched, no JSON-Schema library is imported, and the full suite plus both ruff gates pass.

## Task Commits

Each task was committed atomically:

1. **Task 1: Transient-neutral live schema validation of published artifacts** - `7a0f194` (feat)
2. **Task 2: Discoverability: schema links on the data page and in the reference/how-to docs** - `67b01c1` (feat)
3. **Task 3: Phase freeze gate** - verification-only; the blocking collection fix it exposed is `bf0ba5e` (chore)

**Plan metadata:** `docs(06-03): complete ...` (final commit)

## Files Created/Modified
- `tests/live/test_published_schemas.py` — live, transient-neutral schema validation of the deployed artifacts and of an in-process free-matrix payload.
- `tests/live/__init__.py` — empty package marker that disambiguates the live module's basename from the offline one.
- `scripts/optimizer_issue/data_page.py` — select/models/free-matrix rows now append the `v1 schema` link.
- `docs/reference/outputs.md` — `v1 schema` column and the v1 immutability sentence.
- `docs/how-to/consume-published-json.md` — canonical schema URLs and the free-matrix schema pointer.
- `tests/test_render_issue.py` — data page test asserts every schema link text and that its target is a committed file.

## Freeze Gate Record

| Gate | Command | Result |
| --- | --- | --- |
| Schema regeneration idempotent | `uv run python scripts/published_schemas.py --write && git status --porcelain -- docs/schemas/v1` | empty status (pass) |
| Dependency surface untouched | `git status --porcelain -- pyproject.toml uv.lock` | empty status (pass) |
| No JSON-Schema library | `rg -n "jsonschema" src scripts tests` | no matches (pass) |
| Full offline suite | `uv run pytest -q` | 557 passed, 18 skipped |
| Lint | `uv run ruff check` | All checks passed |
| Format | `uv run ruff format --check .` | 90 files already formatted |
| Live module without opt-in | `uv run pytest tests/live/test_published_schemas.py -m live -q` | 4 skipped, exit 0 |

## Decisions Made
- The live test reads `OCGO_SITE_URL` (default `https://ogmo.dev/ogmo`), so a fork's scheduled run validates its own Pages site instead of the canonical one.
- `live_snapshot` is fetched through `request.getfixturevalue` inside a `try/except` that skips: an upstream status or console outage is weather, not a schema verdict.
- Schema links keep the `':ignore'` suffix and the rows still go through `render_markdown_table`; no hand-built table strings.
- `docs/reference/outputs.md` links `../schemas/v1/...` because that relative form is what resolves from `docs/reference/` for `test_relative_doc_links_resolve`.
- `models.json` and `free-matrix.json` schema links are asserted by the extended data-page test, not a new test module, keeping the offline suite's module count unchanged.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Duplicate test basename broke full-suite collection**
- **Found during:** Task 3 (freeze gate, `uv run pytest -q`)
- **Issue:** `tests/live/test_published_schemas.py` and `tests/test_published_schemas.py` are both collected under pytest's prepend import mode. With no `__init__.py` in either directory both imported as the top-level module `test_published_schemas`, so the second one failed with `import file mismatch` and the suite was interrupted during collection.
- **Fix:** Added an empty `tests/live/__init__.py`, giving the live module the package-qualified name `live.test_published_schemas`. The plan's artifact path is preserved; `tests.conftest` imports keep working through the existing namespace-package layout.
- **Files modified:** `tests/live/__init__.py`
- **Verification:** `uv run pytest -q` → 557 passed, 18 skipped; `ruff check` and `ruff format --check .` clean.
- **Committed in:** `bf0ba5e` (separate chore commit after the Task 3 gate)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The package marker is required for the whole suite to collect the plan's own live test module; no behavior or scope change.

## Issues Encountered
None beyond the collection collision above (documented as a deviation).

## User Setup Required
None - no external service configuration required. The live checks remain opt-in via `OCGO_LIVE=1`.

## Known Stubs
None.

## Threat Flags
None - no new surface beyond the plan's threat model. The live test hardens T-06-07 (skip on transport/404/5xx, structure-only), the link assertions harden T-06-08, and the freeze gate hardens T-06-09 (empty dependency status, no JSON-Schema import).

## Next Phase Readiness
- REQ-007 is frozen end to end: schemas are reproducible, the validator is dev/CI-only, the runtime dependency set is unchanged, and the discoverability links resolve.
- The scheduled live job can start validating deployed artifacts under `OCGO_LIVE=1`; the module stays out of the offline suite by marker.

## Self-Check: PASSED

- Created files exist: `tests/live/test_published_schemas.py`, `tests/live/__init__.py`
- Commits exist: `7a0f194`, `67b01c1`, `bf0ba5e`
- Plan-level verification: live module skips offline (exit 0); data-page and relative-link tests green; `--write` idempotent; full suite 557 passed / 18 skipped; `ruff check` and `ruff format --check .` clean

---
*Phase: 06-frozen-v1-schemas*
*Completed: 2026-12-22*
