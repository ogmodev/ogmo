# Deferred Items

Out-of-scope discoveries logged during execution; not fixed in the discovering plan.

| Category | Item | Status | Found at |
| --- | --- | --- | --- |
| State tooling | `gsd_run query state.update-progress` declines: STATE.md names milestone `v0.2`, but ROADMAP.md has no milestone headings. Accepted 2026-12-22: STATE.md is rewritten at milestone close, so the mismatch no longer exists. | resolved | 06-03 |
| Post-deploy verification | Live deployed artifact validation and Docsify schema-link rendering (06-VERIFICATION acknowledged gaps). Verified after PR #114/deploy green: live test 4 passed; all three schema links return HTTP 200 JSON. | resolved 2026-12-23 (`06-UAT.md` 16/16 passed) | 06-03 |
