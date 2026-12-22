# Deferred Items

Out-of-scope findings recorded by executors, not fixed in the discovering plan.

## Pre-existing ruff format failures in planning markdown

- **Status:** resolved
- **Note:** 2026-12-22 — ruff now excludes `.planning` in pyproject.toml; no format failures remain
- `.planning/phases/02-capabilities-end-to-end/02-PATTERNS.md` and `02-RESEARCH.md` failed `uv run ruff format --check .` (Python code fences inside planning Markdown). Pre-existing before plan 02-04 and untouched by it; every code file is formatted.
