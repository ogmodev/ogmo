"""Executable consumer recipes: every marked bash block in the how-to doc runs verbatim."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_DOC = _ROOT / "docs" / "how-to" / "consume-published-json.md"
_FIXTURES = _ROOT / "tests" / "fixtures" / "recipe"
_RECIPE = re.compile(r"<!-- recipe: (?P<name>[a-z0-9-]+) -->\n```bash\n(?P<code>.*?)```", re.DOTALL)

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")

EXPECTED_RECIPES = {"zdr-only"}


def _recipes() -> dict[str, str]:
    return {
        match["name"]: match["code"]
        for match in _RECIPE.finditer(_DOC.read_text(encoding="utf-8"))
    }


def _run(code: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", code], cwd=cwd, capture_output=True, text=True, check=False
    )


def test_required_recipes_present() -> None:
    assert EXPECTED_RECIPES <= set(_recipes())


@pytest.mark.parametrize("name", sorted(EXPECTED_RECIPES))
def test_recipe_runs_verbatim(name: str) -> None:
    result = _run(_recipes()[name], _FIXTURES)
    assert result.returncode == 0
    assert result.stderr == ""


def test_zdr_only_returns_only_proven_zdr() -> None:
    result = _run(_recipes()["zdr-only"], _FIXTURES)
    assert result.stdout.split() == ["opencode-go/free-a"]
