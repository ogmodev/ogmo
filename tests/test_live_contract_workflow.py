"""Offline structural locks for the live-contract CI path (REQ-001, D-01..D-08).

The live-tests failure semantics are load-bearing for publishing: a persistent
live failure must render the job red while the workflow conclusion stays
``success`` (job-level ``continue-on-error``), so ``publish-pages.yml`` still
deploys the last-good site. The live dispatches recorded in the phase
SUMMARYs proved the semantics once on GitHub Actions; these assertions keep the
wiring from silently regressing in between dispatches (Nyquist gap fill: the
existing docsify assertion would still pass if only the step-level tolerance
remained).
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "run-optimizer.yml"


def _workflow_text() -> str:
    return WORKFLOW_PATH.read_text(encoding="utf-8")


def _job_block(name: str) -> str:
    """Return one job's YAML block (body after ``  <name>:`` up to the next job)."""
    match = re.search(
        rf"\n  {re.escape(name)}:\n(.*?)(?=\n  [A-Za-z0-9_-]+:\n|\Z)",
        _workflow_text(),
        re.DOTALL,
    )
    assert match, f"job {name!r} not found in {WORKFLOW_PATH.name}"
    return match.group(1)


def _job_level_key(block: str, key: str) -> str | None:
    """Value of a key at job indent (4 spaces), ignoring step-level occurrences."""
    match = re.search(rf"^    {re.escape(key)}:(.*)$", block, re.MULTILINE)
    return match.group(1).strip() if match else None


def test_live_tests_job_is_red_but_non_blocking() -> None:
    block = _job_block("live-tests")

    # D-08: the tolerance lives on the JOB, not only on the pytest step.
    assert _job_level_key(block, "continue-on-error") == "true"
    assert _job_level_key(block, "timeout-minutes")

    # The monitor keys off explicit outputs, never needs-result semantics (P4).
    outputs = re.search(r"^    outputs:\n((?:      .*\n)+)", block, re.MULTILINE)
    assert outputs, "live-tests job has no outputs block"
    assert "live_status: ${{ steps.live.outputs.live_status }}" in outputs.group(1)
    assert "live_failures: ${{ steps.live.outputs.live_failures }}" in outputs.group(1)


def test_live_tests_runs_the_exact_command_with_one_retry() -> None:
    block = _job_block("live-tests")

    # D-05: the exact live command, executed twice (first attempt + one retry).
    assert block.count("uv run pytest tests/live -m live") == 2
    assert "-rf" in block  # failure report flags on the command
    assert 'OCGO_LIVE: "1"' in block

    # P1: the captured status is pytest's own exit code, not the tee pipeline's.
    assert block.count("status=${PIPESTATUS[0]}") == 2


def test_live_tests_uploads_the_log_before_the_terminal_fail_step() -> None:
    block = _job_block("live-tests")

    upload = block.index("Upload live contract test log")
    terminal_fail = block.index("Fail if the live contract tests failed")
    assert upload < terminal_fail, "artifact must upload before the job is failed (P2)"

    upload_block = block[upload:terminal_fail]
    assert "if: always() && hashFiles('out/live-tests.txt') != ''" in upload_block
    assert "name: live-tests-log" in upload_block
    assert "path: out/live-tests.txt" in upload_block
    assert "retention-days: 7" in upload_block

    fail_block = block[terminal_fail:]
    assert "if: steps.live.outcome != 'success'" in fail_block
    assert "exit 1" in fail_block


def test_monitor_live_is_wired_to_the_job_outputs() -> None:
    block = _job_block("monitor-live")

    assert _job_level_key(block, "needs") == "live-tests"
    assert "issues: write" in block
    assert "contents: read" in block
    assert "MONITOR_MODE: live" in block
    assert "LIVE_STATUS: ${{ needs.live-tests.outputs.live_status }}" in block
    assert "LIVE_FAILURES: ${{ needs.live-tests.outputs.live_failures }}" in block
    assert "RUN_URL:" in block
    assert "GH_TOKEN: ${{ github.token }}" in block
    assert "python3 scripts/aa_failure_issue.py" in block

    # P3/D-06: main-only and schedule/dispatch-only; push never reaches it.
    assert "github.ref == 'refs/heads/main'" in block
    assert "github.event_name == 'schedule'" in block
    assert "github.event_name == 'workflow_dispatch'" in block
    assert "push" not in block


def test_optimize_never_depends_on_live_tests() -> None:
    block = _job_block("optimize")
    assert _job_level_key(block, "needs") == "test"
