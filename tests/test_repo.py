"""The repository's own rules: one version everywhere, and safe workflows."""
import re
import tomllib
from pathlib import Path

import pytest

from zepp_devkit import __version__, changelog

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
ACTIONS = sorted(ROOT.glob("*/action.yml"))


def test_one_version():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert version == __version__
    assert changelog.section(ROOT / "CHANGELOG.md", "Unreleased") is not None


@pytest.mark.parametrize("path", WORKFLOWS + ACTIONS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_workflow_rules(path):
    text = path.read_text()
    for use in re.findall(r"uses: (\S+)", text):
        assert use.startswith("./") or re.search(r"@[0-9a-f]{40}([0-9a-f]{24})?$", use), f"{use}: pin a full commit SHA"
    runs = re.findall(r"^( *)(?:- )?run: (.*\n(?:\1 {2,}.*\n|\n)*)", text + "\n", re.M)
    assert runs, "no run: step found"
    for _, body in runs:
        assert "${{" not in body, "pass expressions through env:, not into the script"


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_workflow_permissions(path):
    text = path.read_text()
    assert re.search(r"^permissions:\n  contents: read$", text, re.M)
    # a checkout keeps its token only in a job that pushes with git
    for job in re.split(r"^  (?=\w[\w-]*:\n)", text.split("\njobs:\n")[1], flags=re.M)[1:]:
        if "actions/checkout@" in job and "git push" not in job:
            assert "persist-credentials: false" in job, job.splitlines()[0]


def test_a_release_waits_for_the_checks():
    """A job can only wait for jobs of its own workflow, so release.yml runs ci.yml itself."""
    text = (ROOT / ".github" / "workflows" / "release.yml").read_text()
    assert "\n  checks:\n    name: CI\n    uses: ./.github/workflows/ci.yml\n" in text
    assert "\n  release:\n    needs: [checks]\n" in text
