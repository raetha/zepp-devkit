# Notes for Claude sessions

Shared tooling for the owner's Zepp OS projects (raetha/zepp-kestrel, raetha/zepp-watch-faces, more later): GitHub Actions and scripts for building, test builds, Zepp previews, releases and the emulator. Read `README.md` and `docs/development.md` (the canonical guide) first.

**Load the owner's `zepp-os` skill too.** It holds what every Zepp OS project shares: API levels, the platform's surprises, how we test, the Zepp login's rules, Zepp's store rules, and where we differ from Zepp's own advice. This repository holds the tools, and its README how each command works. A fact about the platform goes into the skill (its first section says how), one about a command stays here. Without the skill, the README here and each project's `docs/development.md` have what the tools need.

## How we work

- **Branches:** Claude runs `dev`: small, settled changes go straight to it, anything else through a `try/<topic>` branch and pull request that Claude squash-merges once CI is green. `dev` must stay releasable: after every push to it, check that its CI run went green (`gh api "repos/raetha/zepp-devkit/actions/runs?branch=dev&per_page=3"`) before moving on. Never push to `main`.
- **Releases** are one squash-merged pull request from `dev` into `main`, opened only when the owner asks, which dates the changelog section. CI then tags, publishes and resets `dev`. A full review (`docs/audits.md`) comes first.
- **Versions:** `dev` holds the expected next version (`pyproject.toml` and `zepp_devkit/__init__.py`). With the first change after a release, set it to what that change calls for under semver, and raise it when a later change calls for more; say what and why in a line.
- Record each change under `## [Unreleased]` in `CHANGELOG.md`, written for the projects using it. Never date the changelog without being asked.
- Markdown prose is one line per paragraph or list item. Licence: MIT.

## Validate

`pip install -e . -r requirements-dev.txt`, then `pytest -q tests`, `bash test/preview.test.sh`, `bash test/emu.test.sh` and shellcheck. The emulator and real previews need Zepp's servers: try those through a project's CI.

## Hard-won facts

- **Behaviour changes reach every project.** Keep inputs and outputs backwards compatible within a major version; a breaking change is a new major version, with the migration in the changelog. Test with the fake Zeus (`test/`), and then in a project's CI before releasing.
- **Outputs are a contract too:** `preview --github` writes `url`, `expires` and `failed`, and a workflow that reads another name gets an empty string, not an error. GitHub keeps only the last value written under a name.
- **Security:** the Zepp login is in each project's secrets, never here. Never print it, the Zepp app's log, or `zeus bridge` output, and never take it into a chat or a sandbox. Actions pinned to commits; `contents: read` unless a job needs more; `persist-credentials: false` on every checkout except in jobs that `git push`; no `${{ }}` inside `run:` (`tests/test_repo.py` checks these).
- Project-specific things (page layouts and wording, app IDs, which watches, the HA component) stay in each project, passed in as inputs.
