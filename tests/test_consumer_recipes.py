"""Executable consumer recipes: every marked bash block in the how-to doc runs verbatim.

A ``<!-- recipe: ... -->`` marker is executable code, not documentation: review a
marked block in a docs-only pull request as carefully as a test change. The harness
only extracts markers from ``consume-published-json.md``.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_DOC = _ROOT / "docs" / "how-to" / "consume-published-json.md"
_FIXTURES = _ROOT / "tests" / "fixtures" / "recipe"
_CONTRACT = _ROOT / "scripts" / "free_matrix_contract.jq"
_RECIPE = re.compile(r"<!-- recipe: (?P<name>[a-z0-9-]+) -->\n```bash\n(?P<code>.*?)```", re.DOTALL)

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="jq not installed")

EXPECTED_RECIPES = {"fallback-chain", "v1-agent-config", "v2-plugin-options", "zdr-only"}


def _recipes() -> dict[str, str]:
    return {
        match["name"]: match["code"] for match in _RECIPE.finditer(_DOC.read_text(encoding="utf-8"))
    }


def _load(name: str) -> dict:
    return json.loads((_FIXTURES / name).read_text(encoding="utf-8"))


def _run(code: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", code], cwd=cwd, capture_output=True, text=True, check=False
    )


def test_required_recipes_present() -> None:
    assert set(_recipes()) >= EXPECTED_RECIPES


def test_free_matrix_fixture_satisfies_contract() -> None:
    """The hand-written fixture the recipes read must keep matching the published gate."""
    result = subprocess.run(
        ["jq", "-e", "-f", str(_CONTRACT), str(_FIXTURES / "free-matrix.json")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("name", sorted(_recipes()))
def test_recipe_runs_verbatim(name: str) -> None:
    # Parametrized over the extracted set, not EXPECTED_RECIPES: a newly marked
    # block is executed automatically instead of silently drifting unexecuted.
    result = _run(_recipes()[name], _FIXTURES)
    assert result.returncode == 0
    assert result.stderr == ""


def test_zdr_only_returns_only_proven_zdr() -> None:
    result = _run(_recipes()["zdr-only"], _FIXTURES)
    assert result.stdout.split() == ["opencode-go/free-a"]


def test_fallback_chain_primary_first() -> None:
    result = _run(_recipes()["fallback-chain"], _FIXTURES)
    chain = json.loads(result.stdout)
    plan = _load("select.json")["plans"]["go"]
    assert chain == plan["fallbacks"]["heavy"]
    assert chain[0] == plan["tiers"]["heavy"]


def test_config_forms_agree() -> None:
    plan = _load("select.json")["plans"]["go"]
    chain = plan["fallbacks"]["heavy"]
    v1 = json.loads(_run(_recipes()["v1-agent-config"], _FIXTURES).stdout)
    v2 = json.loads(_run(_recipes()["v2-plugin-options"], _FIXTURES).stdout)
    assert v1["agent"]["build"]["fallback_models"] == chain
    assert v2["plugins"][0]["options"]["agents"]["build"]["fallback_models"] == chain
    assert v1["agent"]["build"]["model"] == plan["tiers"]["heavy"]


def test_chain_recipe_tolerates_absent_fallbacks(tmp_path: Path) -> None:
    select = _load("select.json")
    del select["plans"]["go"]["fallbacks"]["heavy"]
    (tmp_path / "select.json").write_text(json.dumps(select), encoding="utf-8")
    result = _run(_recipes()["fallback-chain"], tmp_path)
    assert result.stdout.strip() == "[]"
