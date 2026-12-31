"""Releases from changelogs: which components need one, their notes, and test-build versions.

A component is released when its version has no tag yet (`<name>-<version>` unless it sets
its own format, or the older `<name>-v<version>` form). Its changelog always has an
`[Unreleased]` section, a released version has its own, and a version about to be released
has a dated one (`## [X.Y.Z] - YYYY-MM-DD`), so a release without notes, or with a
placeholder for its date, fails CI. With `dev`, for a branch that holds the expected next
version, the undated `[Unreleased]` section is enough: the release pull request names and
dates the version's section, and CI on it (and on `main`) runs without `dev`.
"""
import json
import os
import re
import subprocess

from .changelog import dated, section
from .project import component, components


def _tags(root):
    return set(subprocess.run(["git", "tag", "-l"], capture_output=True, text=True, cwd=root, check=True).stdout.split())


def _released(c, tags):
    return c.tag in tags or c.legacy_tag in tags


def plan(root=".", dev=False):
    """-> (releases, problems, lines): releases as dicts for CI, problems that must fail it."""
    tags = _tags(root)
    releases, problems, lines = [], [], []
    for c in components(root):
        if c.draft:
            lines.append(f"{c.name}: draft, not released")
            continue
        for path, version in c.others.items():
            if version != c.version:
                problems.append(f"{path} has version {version}, but {c.name}'s version is {c.version}: they must match")
        new = not _released(c, tags)
        if section(c.changelog, "Unreleased") is None:
            problems.append(f"{c.changelog} needs a '## [Unreleased]' section")
        if not new and section(c.changelog, c.version) is None:
            problems.append(f"{c.changelog} needs a '## [{c.version}]' section (that version is released)")
        if new and not dev and not dated(c.changelog, c.version):
            problems.append(f"{c.changelog} needs a dated '## [{c.version}] - YYYY-MM-DD' section to release {c.version}")
        if new:
            releases.append({"component": c.name, "version": c.version, "tag": c.tag, "title": c.title})
        lines.append(f"{c.name}: version {c.version} -> {'RELEASE ' + c.tag if new else 'already released'}")
    return releases, problems, lines


def write_github_output(releases):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"releases={json.dumps(releases)}\n")


def notes(changelog, version, install="", test_build=None, test_intro=""):
    """Release notes: the changelog section, then the install text (markdown) after a rule.
    With test_build: a dev pre-release's notes (the section is usually "Unreleased")."""
    body = section(changelog, version)
    if body is None:
        raise SystemExit(f"{changelog} has no section for [{version}]")
    if test_build is not None:
        body = body or "Nothing new since the last release yet."
        intro = test_intro or f"**Test build {test_build}**, for trying what's coming."
        return f"{intro}\n\n## Changes since the last release\n\n{body}"
    return f"{body}\n\n---\n\n{install.strip()}" if install.strip() else body


def dev_version(version, released, last=""):
    """A test build's version, `X.Y.Z-dev.N`. X.Y.Z is the expected next version (`version`), or
    the next patch while dev still holds a released one, so the test build sorts above the
    release. N counts the test builds of that version: one past `last` (the last published
    test build, with or without a component name or a "v" in front), and 1 for a new version."""
    if released:
        major, minor, patch = version.split(".")
        version = f"{major}.{minor}.{int(patch) + 1}"
    m = re.search(rf"(?:^|[-v]){re.escape(version)}-dev\.(\d+)$", last)
    return f"{version}-dev.{int(m.group(1)) + 1 if m else 1}"


def component_dev_version(name, last="", root="."):
    """dev_version() for a component of zepp-devkit.json, released or not by its tags."""
    c = component(name, root)
    return dev_version(c.version, _released(c, _tags(root)), last)
