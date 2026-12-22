---
phase: 05-free-matrix-zdr-fields-consumer-recipes
asvs_level: 1
block_on: high
threats_total: 6
threats_closed: 6
threats_open: 0
status: SECURED
audited: 2026-12-21
---

# Phase 5 Security Audit

Verification of every threat declared in the `<threat_model>` blocks of
`05-01-PLAN.md`, `05-02-PLAN.md` and `05-03-PLAN.md` against the implemented code.
`T-05-SC` is declared once per plan; it is one threat and is counted once.

## Threat Verification

| Threat ID | Category | Severity | Disposition | Status | Evidence |
|-----------|----------|----------|-------------|--------|----------|
| T-05-01 | Spoofing / Tampering | high | mitigate | CLOSED | `scripts/build_free_matrix.py:58-67` `_zdr_fields` reads `Privacy.zdr`/`trains_on_data`/`retention_days`/`limited_regions` as typed attributes (no text parsing); `FreeMatrixRow` (`:45-55`) is a typed frozen dataclass. `tests/test_build_free_matrix.py:179-210` `test_no_sentinel_strings_and_key_set_equality` asserts no ZDR value is a `str`, the seven-key set is equal across success and failure rows, and no legacy sentinel literal appears; `:40-57` `test_rows_shape` asserts `type(v) is bool or v is None`. |
| T-05-02 | Information Disclosure | high | mitigate | CLOSED | `_zdr_fields` (`:58-67`) passes `privacy.zdr` through verbatim; no `or False`, no `bool(...)`, no composite inference from training/retention. A missing record returns four nulls via `dict.fromkeys` (`:60-61`). `tests/test_build_free_matrix.py:112-129` `test_tristate_passthrough` asserts `is True` / `is False` / `is None` and that `trains_on_data` stays independent; `:160-176` proves no-privacy yields nulls, not `False` defaults. Consumer recipe `docs/how-to/consume-published-json.md:84` matches only `select(.zdr_eligible == true)`, with the `//` trap documented at `:87-89`. |
| T-05-03 | Repudiation / Tampering | high | mitigate | CLOSED | `.github/workflows/run-optimizer.yml:354-358`: one builder invocation then `jq -e -f scripts/free_matrix_contract.jq out/free-matrix.json > /dev/null`, which precedes the render/publish branch at `:360` and the site copy at `:391`. `scripts/free_matrix_contract.jq` enforces array-of-four, all seven keys, and `model_id` string|null / ZDR boolean|null / retention number|null. `tests/test_build_free_matrix.py:230-262` `test_contract_gate_accepts_and_rejects` executes that same file and rejects string ZDR, string retention, a dropped key and a three-row array while accepting `zdr_eligible: false`. `:213-227` `test_workflow_uses_builder` asserts the old loop literals (`free_matrix='[]'`, the heredoc combo line, `model_id="Error"`) are absent; a direct grep of the workflow confirms no match. |
| T-05-04 | Tampering / Elevation | high | mitigate | CLOSED | The four marked recipes (`docs/how-to/consume-published-json.md:61-64,82-85,99-102,106-109`) are pure `jq` pipelines: model ids stay inside the jq program and are never interpolated into the shell, and there is no `eval`. `tests/test_consumer_recipes.py:16,23-26,43-47` extracts each marker block with one regex and runs it verbatim (`bash -c`) offline against `tests/fixtures/recipe/`; `:50-52` pins the ZDR output to exactly `["opencode-go/free-a"]`, so a widened filter fails a test. |
| T-05-05 | Tampering (supply chain) | medium | mitigate | CLOSED | `docs/how-to/consume-published-json.md:93-95` names one plugin, states it is third-party, tells the reader to pin the installed version, and says this repository never installs it or changes config. The plugin appears only as a string in the `jq` recipe (`:108`); the repo installs nothing. |
| T-05-SC | Tampering | high | accept | CLOSED (accepted) | No packages installed this phase: `git diff --stat 0475691..e8d94e3 -- pyproject.toml` is empty; the builder uses the stdlib plus existing in-repo modules; `jq` is preinstalled in CI and was already a workflow dependency. Accepted risk recorded below. |

## Accepted Risks

| Threat ID | Risk | Rationale | Owner |
|-----------|------|-----------|-------|
| T-05-SC | Supply-chain tampering via package installs | The phase adds no dependencies (`pyproject.toml` unchanged) and installs nothing; `jq` is a pre-existing CI runner dependency. | Phase 5 executor |

## Unregistered Flags

None. The three SUMMARY.md files report no `## Threat Flags` section, so no new
attack surface was logged without a threat mapping.

## Notes

- All six unique threats resolve CLOSED; `threats_open` is 0.
- The `v2-plugin-options` shape (`agents.<name>.fallback_models`) remains a documented
  assumption (plugin-defined, not an OpenCode core contract), carried in `05-03-PLAN.md`
  and the summary; it is not a security gap.
