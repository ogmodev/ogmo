---
status: complete
phase: 06-frozen-v1-schemas
source: [06-01-SUMMARY.md, 06-02-SUMMARY.md, 06-03-SUMMARY.md, 06-VERIFICATION.md]
started: 2026-12-22T21:45:54Z
updated: 2026-12-23T00:57:19.998Z
---

## Current Test

[testing complete]

## Tests

### 1. Live deployed artifact validation
expected: 4 passed: select.json, models.json and free-matrix.json each validate against the v1 schema deployed beside them (no deploy-lag skip), and the in-process free-matrix payload validates.
result: pass

### 2. Docsify renders schema links as raw JSON
expected: Opening https://ogmo.dev/ogmo/data.md and clicking each "v1 schema" link beside select.json, models.json and free-matrix.json shows the raw JSON schema, not a rendered page (`:ignore` works).
result: pass

### 3. [06-01-D1] Free-matrix v1 schema generated from a schema-only model and validated against real build_rows output
expected: Free-matrix v1 schema generated from a schema-only model and validated against real build_rows output
result: pass
source: automated
coverage_id: 06-01-D1

### 4. [06-01-D2] Select v1 schema validates the workflow publish payload (serialization mode, unlimited) and an empty-tier explanation
expected: Select v1 schema validates the workflow publish payload (serialization mode, unlimited) and an empty-tier explanation
result: pass
source: automated
coverage_id: 06-01-D2

### 5. [06-01-D3] Models v1 row schema validates real build_models_rows output and the unknown-health skeleton
expected: Models v1 row schema validates real build_models_rows output and the unknown-health skeleton
result: pass
source: automated
coverage_id: 06-01-D3

### 6. [06-01-D4] Every schema is Draft 2020-12 with a versioned $id, open root and required teeth
expected: Every schema is Draft 2020-12 with a versioned $id, open root and required teeth
result: pass
source: automated
coverage_id: 06-01-D4

### 7. [06-01-D5] The optimize job validates before upload and the upload requires the validation outcome
expected: The optimize job validates before upload and the upload requires the validation outcome
result: pass
source: automated
coverage_id: 06-01-D5

### 8. [06-01-D6] Validation failures exit 1 (never the AA-transient 4) and name locations without the payload body
expected: Validation failures exit 1 (never the AA-transient 4) and name locations without the payload body
result: pass
source: automated
coverage_id: 06-01-D6

### 9. [06-02-D1] v0.2-rich select, models and free-matrix payloads validate (capabilities true/false/null, ZDR privacy, health metadata)
expected: v0.2-rich select, models and free-matrix payloads validate (capabilities true/false/null, ZDR privacy, health metadata)
result: pass
source: automated
coverage_id: 06-02-D1

### 10. [06-02-D2] Empty shapes validate: four all-null free-matrix rows and the 8-key empty-tier explanation
expected: Empty shapes validate: four all-null free-matrix rows and the 8-key empty-tier explanation
result: pass
source: automated
coverage_id: 06-02-D2

### 11. [06-02-D3] A broken payload exits 1, never the AA-transient 4, names its file and never echoes payload content
expected: A broken payload exits 1, never the AA-transient 4, names its file and never echoes payload content
result: pass
source: automated
coverage_id: 06-02-D3

### 12. [06-02-D4] The recorded v0.1 key surface remains a subset of today's payloads and schema_version stays 1
expected: The recorded v0.1 key surface remains a subset of today's payloads and schema_version stays 1
result: pass
source: automated
coverage_id: 06-02-D4

### 13. [06-03-D2] The data page links each v1 schema beside its artifact and every target resolves to a committed file
expected: The data page links each v1 schema beside its artifact and every target resolves to a committed file
result: pass
source: automated
coverage_id: 06-03-D2

### 14. [06-03-D3] Every relative schema link in the reference and how-to docs resolves
expected: Every relative schema link in the reference and how-to docs resolves
result: pass
source: automated
coverage_id: 06-03-D3

### 15. [06-03-D4] v1 immutability is stated in the Contract stability section
expected: v1 immutability is stated in the Contract stability section
result: pass
source: automated
coverage_id: 06-03-D4

### 16. [06-03-D5] Phase freeze gate: idempotent schemas, untouched dependency surface, no JSON-Schema library, green suite and style gates
expected: Phase freeze gate: idempotent schemas, untouched dependency surface, no JSON-Schema library, green suite and style gates
result: pass
source: automated
coverage_id: 06-03-D5

## Summary

total: 16
passed: 16
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none yet]
