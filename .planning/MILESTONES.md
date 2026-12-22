# Milestones

## v0.2 Control Plane & Ecosystem Signals (Shipped: 2026-12-22)

**Phases completed:** 5 phases, 17 plans, 44 tasks

**Key accomplishments:**
- Scheduled live tests now fail red without blocking publishing — job-level continue-on-error with one retry, trimmed summary and log artifact, wired to a single parameterized monitor for the aa-failure and live-contract-failure issues, with the D-08 design proven live on GitHub Actions.
- Primary D-08 path proven sufficient with a zero-diff publish gate — two injected-failure dispatches rendered a red Live Contract Tests job under a green workflow with the docs-site artifact present, the clean dispatch stayed green, and no live-contract issue was created off-main (monitor-live ref guard), leaving exit-4/exit-1 PR semantics byte-untouched.
- Offline SC4 golden locking publish-flag select tiers, schema_version 1, the 14-key shape and httpx+pydantic-only deps on the frozen fixture, plus verbatim seven-check REQ-009 proof that the ogmodev/ogmo home is canonical with unchanged package identity.
- Vision threads from catalogue/models.dev payloads through the tri-state model and the v4 snapshot into a fail-closed `--require-vision` gate shared by the paid Pareto pool and the free recency pool.
- Capabilities now reach every consumer surface: explanations carry max_output aliased from limit.output, models.json rows preserve nulls that rank.json drops, diff reports cross-boundary capability transitions, and the --explain table and --prefer warning speak the same tri-state contract.
- Best-effort OpenCode status ingestion with exact-go-id health metadata on snapshot v4, a run-scoped per-model projection, and an explicit seven-key health object in every select explanation tier
- Opt-in `--exclude-outage` / `--exclude-degraded` gates sharing one fail-open reason helper across both filter paths, with named reasons, flat settings echo, prefer warnings and honest empty-pool errors
- Seven-key health on every models.json row, a Health column after Reasoning in the --explain table with unknown rendered as `?`, the Run Settings health-filter echo, and fixture-refresh cleanup that stops renamed ids from dangling
- Health proven orthogonal by permutation and diff invisibility, an opt-in structural status contract that can never go red on upstream churn, matching reference docs, and a green full phase gate (506 passed, 14 skipped)
- Typed in-process free-matrix builder: four flag combos selected through the real engine, seven always-present keys per row, and ZDR fields passed through from `Privacy` as honest tri-state values instead of `"Error"`/`"None"` sentinels.
- CI now builds `free-matrix.json` with the typed builder and refuses to publish it unless a checked-in `jq` gate proves four seven-key rows with honest types; a null free pick renders as `-` in both the analysis table and the Mermaid graph instead of `None`.
- Four marked jq recipes in the consumer doc now run verbatim offline against checked-in fixtures, proving the primary-first fallback chain, both OpenCode config forms and the tri-state-safe ZDR filter; the reference doc records the new ZDR keys and the sentinel-to-null `model_id` change.
- One pydantic contract module generating drift-locked v1 schemas for select, models and free-matrix, validated against real emitter output and gated before the docs-site upload
- Payload matrix, broken-payload exit-code lock and the pre-v0.2 key-set superset guard as executable evidence for the frozen v1 schemas
- Transient-neutral live schema validation of the deployed artifacts, v1 schema links in the data page and consumer docs, and a recorded phase freeze gate with a clean dependency surface

---
