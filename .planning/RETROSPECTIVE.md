# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v0.2 — Control Plane & Ecosystem Signals

**Shipped:** 2026-12-22
**Phases:** 6 (5 executed, 1 descoped) | **Plans:** 18 | **Sessions:** 1 autonomous run

### What Was Built
- Hardened live-contract CI on the scheduled optimizer (job-level continue-on-error, retry, trimmed summary, artifact, generalized monitor for the live-contract issue).
- Tri-state model capabilities end-to-end (`vision`, `tool_calling`, `reasoning`, `structured_output`, `max_output` alias) with fail-closed `--require-*` gates shared by both filter paths.
- Orthogonal non-scoring `health` metadata from `https://status.opencode.ai/api/status`, with fail-open `--exclude-outage` / `--exclude-degraded` filters and graceful degradation.
- Typed free-matrix ZDR builder replacing the workflow `jq` loop, plus four verified consumer recipes.
- Immutable v1 JSON Schemas for `select`, `models` and `free-matrix`, generated in pydantic serialization mode and gated in CI before publish.

### What Worked
- Additive-only schema discipline: keeping `SNAPSHOT_SCHEMA_VERSION=4` and `schema_version: 1` meant no migrations and cross-milestone `diff` kept working.
- Emitter-first schema work: validating against real `format_*` output immediately disproved a hand-imagined field shape.
- Tracer-first plans: each phase proved one thin end-to-end slice before expanding.
- The fail-closed/fail-open asymmetry (capabilities vs health) stayed consistent across phases.

### What Was Inefficient
- Live/deploy-dependent truths were not classified as deferred at plan time; they surfaced as end-of-phase `human_needed` gates twice (Phases 1 and 6) and required user decisions.
- Several stale bookkeeping artifacts accumulated (verification fingerprints, draft VALIDATION files, milestone-heading mismatch between STATE.md and ROADMAP.md), which cost a late sweep before the milestone close.
- Plan-checker loops needed several revisions per phase for notation and assertion-detail issues.

### Patterns Established
- Post-deploy-only proofs are deferred standing-watch items with a resume command, never end-of-phase gates (PROJECT.md Key Decisions).
- One fail-closed reason helper per gate family, consumed by both `_apply_filters` and `exclusion_reasons`.
- Published schemas are generated from pydantic serialization-mode models; validation mode is never used.
- Unmatched status models are `unknown` and pass health filters; unproven capabilities are excluded.

### Key Lessons
1. Classify every must-have truth as *verifiable now* or *post-deploy* during planning, and encode the second class as deferred verification from the start.
2. A verification step that cannot execute in its environment is a planning defect, not a user decision to be re-asked.
3. Reconcile VALIDATION.md and verification fingerprints at each phase close rather than at the milestone close.

### Cost Observations
- Model mix: single orchestrator model with subagents on the same provider.
- Sessions: 1 autonomous run (server restarted twice mid-run; state resumed from artifacts).
- Notable: phase executors consistently ran the full suite themselves, making post-merge gates cheap confirmations.

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v0.2 | 1 | 6 | Deferred post-deploy verification classification made explicit |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|--------------------|
| v0.2 | 572 passed, 18 skipped | per-phase VALIDATION maps, all COMPLIANT | 0 new runtime deps |

### Top Lessons (Verified Across Milestones)

1. Additive contracts (version numbers unchanged) keep multi-phase milestones migration-free.
2. Emitter-first verification catches imagined shapes before they freeze into a published contract.
