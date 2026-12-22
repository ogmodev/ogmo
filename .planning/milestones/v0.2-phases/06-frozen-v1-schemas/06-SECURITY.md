---
phase: 06-frozen-v1-schemas
asvs_level: 1
block_on: high
threats_total: 10
threats_closed: 10
threats_open: 0
status: SECURED
audited: 2026-12-22
---

# Phase 6 Security Audit

Verification of every threat declared in the `<threat_model>` blocks of
`06-01-PLAN.md`, `06-02-PLAN.md` and `06-03-PLAN.md` against the implemented code.
`T-06-SC` is declared once per plan; it is one threat and is counted once.

## Threat Verification

| Threat ID | Category | Severity | Disposition | Status | Evidence |
|-----------|----------|----------|-------------|--------|----------|
| T-06-01 | Tampering | high | mitigate | CLOSED | `scripts/published_schemas.py:262` generates with `model_json_schema(mode="serialization")`; a single `SCHEMA_URL_BASE` (`:32`) feeds every `$id` (`:176,205,235`); models use `extra="allow"` (open roots). `tests/test_published_schemas.py:45-47` `test_committed_schemas_match_models` asserts `check_schemas() == []` (drift lock), and `:51-59` asserts Draft 2020-12 `$schema`, versioned `$id`, `additionalProperties is not False`, and `required` teeth. |
| T-06-02 | Tampering | medium | mitigate | CLOSED | Every valid payload in `tests/test_published_schemas.py` comes from a real emitter: `run_cli_json` select/rank (`:70,116-127`), `_FREE_MOD.build_rows` (`:64,260`), `build_models_rows` (`:129,256`). No hand-written dict is validated as a valid payload; the rich matrix (`:215-262`) mutates the frozen fixture and validates through the real CLI. |
| T-06-03 | Tampering | high | mitigate | CLOSED | `.github/workflows/run-optimizer.yml:411-418`: the `Validate published artifacts against v1 schemas` step (`id: schema`) runs `--check` then `--validate-dir out/site` with no `continue-on-error`. The upload `if:` at `:425` requires `steps.schema.outcome == 'success'` ahead of `hashFiles(...)`, so the pre-existing `always()` cannot re-enable it. `tests/test_published_schemas.py:142-154` asserts step ordering, the outcome clause inside the upload block, `UV_NO_SYNC`, and no failure tolerance. `publish-pages.yml:42-44` deploys only on `workflow_run.conclusion == 'success'`, preserving the last good deploy. |
| T-06-04 | Tampering | high | mitigate | CLOSED | `tests/test_published_schemas.py:297-353` `test_broken_payload_exits_1` runs the validator as a subprocess over a valid control (`returncode == 0`) then a broken payload, asserting `returncode == 1` and `!= 4` (`:350-351`). `scripts/published_schemas.py` imports no AA exception path (only stdlib + pydantic) and `main` returns only 0/1 (`:327-338`). |
| T-06-05 | Tampering | medium | mitigate | CLOSED | `tests/test_published_schemas.py:359-448` freezes the v0.1 key sets from commit `a01a720`, and `:451-494` asserts each is a subset of today's root/plan/profile/explanation/privacy/snapshot/settings/models-row/free-matrix-row output, with `select_payload["schema_version"] == 1` pinned at `:473`. |
| T-06-06 | Information disclosure | low | mitigate | CLOSED | `scripts/published_schemas.py:288-296` `_format_error` builds `filename: <loc>: <msg>` from `error['loc']` and `error['msg']` only, never the payload body. `tests/test_published_schemas.py:352-353` asserts the broken filename is in stderr and a payload `model_id` is not. |
| T-06-07 | Denial of service | medium | mitigate | CLOSED | `tests/live/test_published_schemas.py:36-44` skips on `httpx.HTTPError`, 404 and 5xx, and only a 200 that violates the schema fails (`:45-47`). It fetches only the artifact URLs and the `live_snapshot` fixture (`:50-61`), never AA or the status feed; the snapshot fetch is wrapped to skip on any exception (`:52-55`). The `live-tests` job is `continue-on-error: true` (`run-optimizer.yml:67-70`) and the optimize job `needs: test` (`:148`), not the live job. |
| T-06-08 | Tampering | low | mitigate | CLOSED | `scripts/optimizer_issue/data_page.py:81,86,92` render `schemas/v1/<name>.v1.schema.json` links beside each artifact. `tests/test_render_issue.py:361-363` asserts each link text is in `data.md` and its target `(_SCRIPT_PATH.parents[1]/"docs"/"schemas"/"v1"/f"{name}.v1.schema.json").is_file()` — the same tree the publish step copies. `docs/reference/outputs.md:348,350,353` links the relative schema files, validated by `test_relative_doc_links_resolve`. |
| T-06-09 | Tampering | high | mitigate | CLOSED | No JSON-Schema library is imported: a repo-wide grep for `jsonschema` over `*.py`, `pyproject.toml` and `uv.lock` returns nothing. `pyproject.toml`/`uv.lock` are unchanged by the phase (recorded empty `git status`), and the existing `tests/test_baseline_golden.py:140` `test_runtime_dependencies_lock` runs in the suite. |
| T-06-SC | Tampering | high | mitigate | CLOSED | No package was installed: `jsonschema` appears in neither `pyproject.toml` nor `uv.lock`, and pydantic was already a pinned runtime dependency. The threat stays reserved; nothing was added. |

## Accepted Risks

None. Every declared threat is mitigated in code.

## Unregistered Flags

None. `06-01-SUMMARY.md`, `06-02-SUMMARY.md` and `06-03-SUMMARY.md` each report
`## Threat Flags: None`, so no new attack surface was logged without a threat mapping.

## Notes

- All ten unique threats resolve CLOSED; `threats_open` is 0 (nothing at or above the `high` block threshold is open).
- ASVS level 1: each mitigation was confirmed present at the boundary the threat names, not merely claimed in a summary.
- `docs/schemas/v1/` rides the existing `cp -a docs/. out/site/` publish path, so the schema links resolve to files that are actually deployed beside the artifacts.
