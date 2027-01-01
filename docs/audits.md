# Audits

Reviews of the devkit: its code, tests, tooling, docs and CI. Repeat when the owner asks for a full review, and before every release; record each one below, newest first. raetha/zepp-watch-faces and raetha/zepp-kestrel build on this repository, so a full review of one of them looks at what it uses from here.

## Checklist for a full review

The general steps are the owner's `repo-review` skill; this says what each means here.

1. **Open pull requests and outdated parts.** Dependabot's, together in one pull request into `dev`. Beyond what it manages: the default Zeus version (`preview/action.yml`, `setup/action.yml`; `npm view @zeppos/zeus-cli time`, and compare a project's `.zab` before and after, since Zeus installs the newest builder its version allows), Zepp's simulator (`SIM_DEB` in `emu.mjs`) and the device list, the ranges in `pyproject.toml`.
2. **Security.** `pip-audit`, CodeQL (Python, JavaScript, Actions), Dependabot's alerts. How the Zepp login travels: never printed, never an argument, removed with the runner. Workflow rules are in `tests/test_repo.py`.
3. **Correctness.** `pytest`, `test/preview.test.sh`, `test/emu.test.sh`, shellcheck. Then a real run: the emulator and `zeus preview` through a project's CI, pinned to the commit under review.
4. **Tests and tooling match the code.** The fake Zeus prints what the real one prints; the README's commands and outputs are the real ones.
5. **Performance.** Projects run this once per push, so what counts is the time a CI run waits: a command's start (well under a second) and `emu setup`'s download.
6. **Quality bar.** Both users still work: compare the inputs, outputs and commands their workflows use with what this version offers.
7. **Upstream.** Zeus, Zepp's simulator and firmware images, the preview login page, and Zepp's own skills ([zepp-health/zeppos-skills](https://github.com/zepp-health/zeppos-skills); the owner's `zepp-os` skill says what was last compared and how).
8. **Translations.** Not applicable: the output is for developers and CI logs, in English.
9. **Documentation.** README, `docs/`, `CLAUDE.md`, comments; `[Unreleased]` read as release notes for the projects.
10. **Leftovers.** Dead code, and anything both users have stopped needing.
11. **Refactoring.** Anything the projects still each keep a copy of (`docs/backlog.md`).
12. **As users run it.** A fresh machine: `emu setup` on a clean Ubuntu runner, `preview` with no login. Accessibility is not applicable: there is no user interface; the pages are the projects' own.
13. **The current `repo-workflow`,** and the settings the API shows.
14. **Ready for a release?** The version fits the changes, and a project's CI has run on the commit.
15. **Record it.**

## 2026-12-31: full review, before 0.3.0

The first recorded review. Every step, with raetha/zepp-watch-faces reviewed alongside (its own `docs/audits.md`); raetha/zepp-kestrel was reviewed separately the same day and nothing there was changed from here.

1. **Pull requests, outdated parts: fixed.** Dependabot's setup-node 7.2.0 (#7) taken with #8. Zeus's default 1.9.3 → 1.10.3: builds with 1.9.3 have pulled in a newer builder since 2026-11-05 that leaves the intermediate product out of the `.zab` (1.90 MB instead of 4.07 MB for a face); 1.10.3 has it again. Zepp's simulator (2.1.2) and the Balance 2 firmware (1.1.0) are the newest offered.
2. **Security: fixed.** The Zepp login was passed to Python as an argument, readable by other processes on the machine; it goes through a pipe now. `pip-audit`: nothing. CodeQL 2.27.7 (security and quality suites): no security findings, two notes in the tests, fixed. No Dependabot alerts. Code scanning and secret scanning alerts can't be read from a session.
3. **Correctness: fixed.** `release-plan` let an undated section through; `failed` kept only the last failed upload of a step; `notes` ignored a component's tag format; an interrupted emulator download was taken for the whole file. Each has a test, except the download. `emu install` could leave the app list on screen on a slow machine. `dev`'s CI runs since 0.2.0 were all green.
4. **Tests and tooling: fixed.** CI installed whatever pytest was newest; it's pinned in `requirements-dev.txt`. New `tests/test_repo.py` (one version, workflow rules) and `test/emu.test.sh`.
5. **Performance: fine.** A command takes about 0.3 s. `emu setup` downloads about 240 MB and takes about a minute on a GitHub runner.
6. **Quality bar: fine.** Every command, input and output the watch faces' workflow uses exists here; it read an output nothing writes (`preview_failed` instead of `failed`), fixed there. Kestrel pins 0.2.0 and isn't affected until it moves.
7. **Upstream: fixed.** Zepp's current simulator needs `libsdl2-2.0-0`: without it `emu start` waited 100 seconds and pointed at a log that didn't exist. `setup` now fails naming the package, and `start` reports why QEMU stopped.
8. **Translations:** not applicable.
9. **Documentation: fixed.** New guide, contributing page and backlog; the finished plan removed; README's tag example without the "v".
10. **Leftovers: fixed.** An unused helper removed.
11. **Refactoring:** nothing worth doing now. Two things the projects each keep are in the backlog until a second project needs them.
12. **As users run it: fixed** on clean GitHub runners, where both faces were built with Zeus 1.10.3, installed and pictured on the firmware: that's how the missing library and the app list were found. Zepp took both faces' previews built with it (their test build 1.1.1-dev.1).
13. **`repo-workflow`: fixed.** The missing guide, contributing page, audits and pinned test tools; `sync-dev`'s ancestor check; the undated-release check; no wrapped prose. Settings read through the API match (one `main` ruleset, active, squash only; `dev` protected with force pushes allowed). On purpose: no test builds, since projects pin a commit.
14. **Release: ready as 0.3.0,** a minor version because `release-plan` is stricter and tags changed form. The watch faces' CI runs on it.
15. **Recorded** here and in the changelog.
