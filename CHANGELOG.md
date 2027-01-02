# Changelog

All notable changes to the Zepp devkit. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). Projects pin a commit of a release (`uses: raetha/zepp-devkit/preview@<sha> # X.Y.Z`), and Dependabot proposes updates.

## [Unreleased]

### Internal

- A release waits until the tests on `main` have passed: both are in one workflow, `build.yml`.

## [0.4.0] - 2027-01-01

### Added

- `emu setup --docker` and `emu start --docker`: Zepp's second emulator, next to the one there was. It boots in about 10 seconds and has what API levels 4.4 and 5.0 add, and the other `emu` commands, except `save-base`, work on it until `emu stop`. `--screen` picks a screen size, and `emu install --as-built` keeps a build's own images. It doesn't replace the first one, because test values don't reach a face's sensors on it: [the README](https://github.com/raetha/zepp-devkit/blob/main/README.md#the-docker-emulator) compares them. Without `--docker` you get the first one, as before.

### Changed

- `emu setup` downloads Zepp's simulator 2.1.4 (was 2.1.2). The emulator inside is the same file, so nothing behaves differently, and a project's existing `tools/.emu/` needs no new setup. `ZEPP_SIM_DEB` still picks another version.

### Fixed

- `emu install` keeps a project's translations. It dropped them with the compressed pictures, so `getText` gave back its key and no language could be checked on the emulator.
- `emu install` scales the source PNGs to the size the build gave them, on a watch with another screen than they're drawn for. On the 466x466 Active 2 a 480x480 face's pictures were too big, and the previews in its editor's boxes stayed empty. A square watch gets the pictures of `assets/<target>.s`; it got the round ones.
- The QEMU emulator's port is open to this machine only; anyone on the same network could reach it.
- `dev-variant` refuses a destination that is the project itself or a folder around it. It deleted the project first.
- `emu help` works without the `ws` package, and no longer exits as if it failed.

### Internal

- After a release, `dev` is reset only if nobody pushed to it in the meantime.

## [0.3.0] - 2026-12-31

### Added

- `dev-version <component> --last <version>`: the next test build's version. Test builds are counted per version (`1.2.0-dev.1`, `-dev.2`, then `1.3.0-dev.1`) instead of taking the workflow's run number, and sort above the installed release. `dev-variant --version` takes it; `--build` stays the app's version code.
- `release-plan`, `changelog` and `notes` work for a Python package: a component's `manifest` can be a `pyproject.toml`.

### Changed

- `release-plan` is stricter: a version about to be released needs a dated section (`## [X.Y.Z] - YYYY-MM-DD`; a placeholder date passed before), and every changelog needs an `[Unreleased]` section.
- Release tags no longer start with "v": a component's default tag is `<name>-<version>` (was `<name>-v<version>`), and this package's own releases are tagged `X.Y.Z` (pin `@0.3.0`, not `@v0.3.0`). A version that already has the older `v` tag counts as released, so nothing is released twice; a project with its own `tag` format gets the same check for that format with a "v" before the version.
- Python 3.11 or newer (was 3.10).
- The `preview` and `setup` actions install Zeus 1.10.3 by default (was 1.9.3). A project that pins its own Zeus keeps it, but look at what it builds: since November, installing 1.9.3 brings a newer builder that leaves the intermediate product out of the store's `.zab`; 1.10.3 puts it back.

### Fixed

- `preview --github`: when one step uploads several projects, `failed` names every upload that failed, not only the last.
- `notes --install`: `{tag}` follows the component's own `tag` format; it was always `<name>-<version>`.
- `emu setup` recovers from an interrupted download; it took the partial file for the whole one and failed until that was deleted by hand.
- `emu setup` fails, naming the package, when the emulator lacks a library, and `emu start` says at once why QEMU stopped; it used to wait 100 seconds and point at a log that didn't exist. Zepp's current emulator also needs `libsdl2-2.0-0`: add it to the `apt install` line.
- `emu install` leaves a watch face on screen on a slow machine too. The watch opens its app list a moment after an install, sometimes after the check for it, and the next tap then opened Settings.

### Security

- The preview upload no longer passes the Zepp login as a command argument, which other processes on the same machine could read.

### Internal

- The license names the copyright holder as Elias Hunt (raetha).
- CI runs the tests on the oldest and newest supported Python and checks the changelog before a release; `dev` is reset after a release whose changelog was dated on a release branch too. New guides: `docs/development.md`, `CONTRIBUTING.md`, and the review records in `docs/audits.md`.

## [0.2.0] - 2026-11-03

### Added

- `release-plan --dev`: on a `dev` branch that holds the expected next version, an `[Unreleased]` changelog section is enough; without `--dev` (on `main` and pull requests into it) the version still needs its own section.
- Components that ship together under one version: `same_version` in `zepp-devkit.json` lists other version files (Zeus `app.json` or Home Assistant `manifest.json`) that must hold the component's version, and `tag` sets the tag format (for example `v{version}`, one tag and GitHub release for the whole project).

### Internal

- CI hardening: a single `CI passed` check gates releases, and no job keeps the workflow token on disk unless it pushes with git (`persist-credentials: false`).

## [0.1.0] - 2026-11-01

### Added

- `zepp-devkit`, a Python package and command, pinned once in a project's requirements:
  - `dev-variant`: a side-by-side DEV copy with a registered DEV app ID, the version `X.Y.Z-dev.N` and, optionally, that version stamped into other files.
  - `preview` and `preview-check`: upload with the real `zeus preview`, so the iPhone Zepp app lists the build under Developer Mode (and gives an app its Settings page); fail scheduled runs whose uploads failed, so an expired Zepp login gets noticed.
  - `release-plan`, `changelog` and `notes`: releases from Keep a Changelog files, for the components listed in `zepp-devkit.json`, and dev pre-release notes; `to_html()` for install pages.
  - `extract-zpk`, `packages` and `qr`: one watch's `.zpk`, one `.zpk` per screen with `packages.json`, `zpkd1://` QR codes; `picker()` for an install page's watch list.
  - `store-images`: the Zepp store's 360×360 screenshots (round or square) and 240×240 icon.
  - `emu`: the Zepp OS emulator for apps and watch faces.
- GitHub Actions wrapping it: `preview`, `preview-check` and `setup`.

Moved from raetha/zepp-kestrel and raetha/zepp-watch-faces, taking the better of each version.
