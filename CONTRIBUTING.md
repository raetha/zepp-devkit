# Contributing

Bug reports and ideas are welcome as issues. Say which project and command you ran, and leave out your Zepp login: the `ZEPP_*` values and `~/.zepp/.zeus` work like a password.

- **Pull requests:** open them against `dev`, not `main` (`main` only receives releases).
- **Run the checks first:** `pytest -q tests`, `bash test/preview.test.sh`, `bash test/emu.test.sh` and shellcheck ([docs/development.md](docs/development.md) has the setup).
- **Add a changelog line** under `## [Unreleased]` in `CHANGELOG.md`, written for the projects that use the devkit. Don't change the version or date a section: that's the release step.
- **Keep it shared.** What only one project needs (its page layouts, wording, app IDs) stays in that project and is passed in. [docs/backlog.md](docs/backlog.md) lists ideas already set aside, and why.
