# Deferred Items

Out-of-scope findings recorded by executors, not fixed in the discovering plan.

- [format-check] `.planning/phases/02-capabilities-end-to-end/02-PATTERNS.md` and
  `02-RESEARCH.md` fail `uv run ruff format --check .` (Python code fences inside planning
  Markdown). Pre-existing before plan 02-04 and untouched by it; every code file is formatted.
  Left alone per the executor scope boundary.
