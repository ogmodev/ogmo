# Phase 3: Status / Health End-to-End - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-19
**Phase:** 03-status-health-end-to-end
**Areas discussed:** Health storage & status fetch, Health UX

---

## Health storage & status fetch

### Q1: Where does health live in the persisted snapshot?

| Option | Description | Selected |
|--------|-------------|----------|
| Snapshot-level `metadata.health` map | Keyed by bare model id + provenance; stays additive on v4; no stale per-model persistence; diff untouched | ✓ |
| Per-model `NormalizedModel.health` | Simpler projections, but persists stale health per model and strengthens a future schema bump | |

**User's choice:** Accept all (recommended answers)

### Q2: How is the status feed fetched?

| Option | Description | Selected |
|--------|-------------|----------|
| Fresh fetch per run, no cross-run cache | Records fetched_at + upstream stale; never blocks the snapshot | ✓ |
| AA-style TTL cache (300 s) | Labelled staleness, more moving parts | |
| TTL for local CLI only, fresh in CI | Split behavior between paths | |

**User's choice:** Accept all (recommended answers)

---

## Health UX

### Q3: Where should health appear for humans beyond the required JSON locations?

| Option | Description | Selected |
|--------|-------------|----------|
| Add Health column to --explain | One narrow column; consistent with Phase 2 capability columns | ✓ |
| JSON only | Keeps the table narrow | |
| Compact state+age badge | Dense, carries provenance, needs a legend | |

**User's choice:** Add Health column to --explain

---

## Decided autonomously

[auto] [Status source] — Q: "Which URL?" → Selected: "Canonical https://status.opencode.ai/api/status (research-verified; brief URL 404s)" (reversible technical — one constant)
[auto] [Mapping] — Q: "How is a model matched?" → Selected: "Exact NormalizedModel.id against the go component breakdown only; near-match or other component → unknown" (reversible technical — one resolver)
[auto] [Vocabulary] — Q: "How are upstream states handled?" → Selected: "Passed through verbatim; absent → unknown; never coerced to operational" (reversible technical — pure passthrough)
[auto] [Health shape] — Q: "Which fields?" → Selected: "state, degraded_windows_7d, outage_windows_7d, observed_ttft_s, observed_tps, fetched_at, scope" (reversible technical — additive object)
[auto] [Gates] — Q: "Filter semantics?" → Selected: "Fail-open-but-labelled on unknown; same reason helper in both filter paths, before the free-tier early return and before Pareto" (reversible technical — shared helper)
[auto] [Non-scoring] — Q: "Can health touch ranking?" → Selected: "No — never in BPE/Pareto/speed_tps; out of diff capability fields" (reversible technical — separate object)
[auto] [Degradation] — Q: "On fetch/parse error?" → Selected: "status_source unavailable, health unknown, snapshot still succeeds, exit codes 1/4 unchanged" (reversible technical — best-effort module)
[auto] [Settings & reasons] — Q: "Echo & wording?" → Selected: "Flat exclude_outage/exclude_degraded; reason 'health state {state} (--exclude-{flag})' following the Phase 2 convention" (reversible technical — additive keys)

## the agent's Discretion

- Internal shape of the metadata health map and provenance fields.
- Tolerant parser mapping details and scope label values.
- Health column layout in the `--explain` table.
- models.json health row coverage for unresolvable models (must read unknown, never penalized).

## Deferred Ideas

- Labelled local-CLI TTL cache for the status feed.
- Settings-aware diff narrative for health-driven exclusions.
