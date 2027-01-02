# Developing the devkit

The canonical guide for working on this repository. What the devkit does and how projects use it is in the [README](../README.md).

## Layout

| Path | What it is |
| --- | --- |
| `zepp_devkit/cli.py` | The `zepp-devkit` command: arguments in, one module per subcommand. |
| `zepp_devkit/project.py`, `changelog.py`, `release.py` | Components from `zepp-devkit.json`, changelog sections (and as HTML), release plans, notes and test-build versions. |
| `zepp_devkit/devvariant.py`, `packages.py`, `qr.py`, `store.py` | DEV copies, `.zpk` packages and the watch picker, QR codes, store images. |
| `zepp_devkit/preview/` | The `zeus preview` upload: `zeus_preview.sh`, the login (`zeus_login.sh`) and the hook that prints the QR code's address. |
| `zepp_devkit/emu/` | The emulator tool (`emu.mjs`, Node), its Docker side (`docker.mjs`) and `prepare.py`, which makes the install packages. |
| `preview/`, `preview-check/`, `setup/` | GitHub Actions wrapping the command. |
| `tests/`, `test/` | pytest for the package and the repository's own rules (one version, safe workflows); `preview.test.sh` runs the upload script against a fake Zeus, and `emu.test.sh` the emulators' start against a fake QEMU and a fake Docker. |

## Setup and checks

```bash
pip install -e . -r requirements-dev.txt
pytest -q tests
bash test/preview.test.sh                              # needs node
bash test/emu.test.sh
shellcheck -x zepp_devkit/preview/*.sh test/*.sh
zepp-devkit release-plan --dev                         # the changelog and version check
```

The emulator and a real `zeus preview` need Zepp's servers, so they're checked in a project: pin the commit there on a branch and let its CI run (README, "Updating, and trying devkit changes in a project"). Kestrel and the watch faces both use the devkit, so a change to shared behaviour is tried in one of them before a release.

## Changelog and versions

Every change adds a line under `## [Unreleased]` in `CHANGELOG.md`, written for the projects using the devkit; changes they wouldn't notice go under `### Internal`, last. Versions follow [Semantic Versioning](https://semver.org/): inputs and outputs stay compatible within a major version, and a breaking change says how to migrate. Until 1.0.0, a minor version may tighten a check.

`dev` holds the expected next version, in `pyproject.toml` and `zepp_devkit/__init__.py` (a test keeps them equal). The first change after a release sets it to what that change calls for, and a later change that calls for more raises it.

## Branches and releases

| Branch | What goes there | What a push does |
| --- | --- | --- |
| `main` | One squash-merged commit per release. Never pushed to directly. | Releases the version if it has no tag yet, then resets `dev`. |
| `dev` | Adopted work and Dependabot's updates. Stays releasable. | CI. |
| `try/<topic>` | Experiments and larger changes, from `dev`. | Nothing: open a pull request into `dev` to run CI. |

There are no test builds: a project tries a change by pinning its commit.

Releasing, when the owner asks: rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD` with a fresh empty `## [Unreleased]` above it, check the version fields hold X.Y.Z, and open a pull request into `main` titled "zepp-devkit X.Y.Z" with the section as its description. After the owner squash-merges it, CI tags `X.Y.Z` (releases up to 0.2.0 have a leading "v"), publishes the GitHub release and resets `dev` to `main`. Then the projects move their pins to the new tag.

Repository settings (the owner clicks these):

- **Settings → Rules → Rulesets:** one for `main` (the default branch), Active: no deletion, no force pushes, a pull request before merging, squash only, the `CI passed` status check, CodeQL's code scanning results.
- **Settings → General → Pull Requests:** squash merging only; automatically delete head branches.
- **Settings → Branches → classic rule for `dev`:** nothing required, deletions not allowed, force pushes allowed (`sync-dev` resets `dev` with one). A classic rule, because a ruleset's "Restrict deletions" has been reported not to stop the automatic deletion.

## What CI does

- **`ci.yml`, every push to `dev` and every pull request:** `release-plan` (with `--dev` except on `main` and pull requests into it), shellcheck, the tests on the oldest and newest supported Python, the preview script's tests and the `setup` action. `CI passed` is the one check the ruleset requires.
- **`release.yml`, pushes to `main`:** everything in `ci.yml`, the release once that passed, and `sync-dev`, which resets `dev` when everything on it was released: the files match, or `dev` is part of the pull request just merged.
- **Dependabot:** weekly, into `dev`, for the actions and the Python packages.
