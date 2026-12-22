# Phase 5: Free-Matrix ZDR Fields & Consumer Recipes - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-21
**Phase:** 05-free-matrix-zdr-fields-consumer-recipes
**Areas discussed:** ZDR semantics, Builder & shape, Recipes & docs

---

## ZDR semantics

### Q1: What does `zdr_eligible` mean?

| Option | Description | Selected |
|--------|-------------|----------|
| Tri-state passthrough of `privacy.zdr` | Honest, `null` when unknown, matches the `select(.zdr_eligible == true)` recipe | ✓ (delegated) |
| Composite eligibility | ZDR true AND no training AND no limited regions — stricter but hides why | |
| `--require-zdr` outcome | Fail-closed collapses unknown into false | |

**User's choice:** Resumed with "Resume working" without selecting an alternative → recommendation applied as delegation.
**Notes:** `trains_on_data`, `retention_days`, `limited_regions` stay separate so consumers choose their own policy.

### Q2: What identifies a failed row?

| Option | Description | Selected |
|--------|-------------|----------|
| `model_id: null` + label/flags | Matches "failure rows expose the same keys with null values" | ✓ (delegated) |
| Keep `"Error"` sentinel | Exactly the sentinel class SC2 bans from ZDR fields | |

**User's choice:** Delegated (no override).

---

## Builder & shape

| Option | Description | Selected |
|--------|-------------|----------|
| Typed builder in `scripts/build_free_matrix.py` | Replaces the workflow jq loop; workflow validates output | ✓ (delegated) |
| Keep jq loop, add fields in workflow | Contradicts SC1's typed-builder requirement | |

**User's choice:** Delegated (no override).
**Notes:** Bare array preserved; rows keep label/flags; ZDR from existing catalogue privacy.

---

## Recipes & docs

| Option | Description | Selected |
|--------|-------------|----------|
| Extend `docs/how-to/consume-published-json.md` | Keeps one consumer doc | ✓ (delegated) |
| New `docs/how-to/recipes.md` | Separate page, more discoverable but splits the consumer surface | |

**User's choice:** Delegated (no override).
**Notes:** Exactly the required recipes: fallback chain, ZDR-only, v2 plugin-options form, v1 agent config form; verified verbatim with jq in tests.

---

## Decided autonomously

[auto] [Builder] — Q: "Where does the typed builder live?" → Selected: "scripts/build_free_matrix.py replacing the inline jq loop" (reversible technical — one script)
[auto] [Rows] — Q: "What is one row?" → Selected: "one row per flag combo, preserving label/flags, plus ZDR fields" (reversible technical — row generator)
[auto] [ZDR source] — Q: "Where does ZDR data come from?" → Selected: "existing catalogue privacy per model" (reversible technical — existing fields)
[auto] [Shape] — Q: "Does free-matrix.json change envelope?" → Selected: "no — stays a bare JSON array" (reversible technical — no envelope)
[auto] [Failure rows] — Q: "What happens when select fails?" → Selected: "label/flags kept; ZDR fields and model_id null" (reversible technical — row builder)
[auto] [Recipes] — Q: "How are recipes verified?" → Selected: "copy-paste jq run verbatim in tests against fixture artifacts" (reversible technical — docs tests)

## the agent's Discretion

- Internal structure of `scripts/build_free_matrix.py` and workflow output validation.
- Placement of the v2/v1 config recipes within the consumer doc.
- Whether extra illustrative recipes are included.
- Free-matrix test fixture shape.

## Deferred Ideas

None.
