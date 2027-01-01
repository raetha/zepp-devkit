# Zepp devkit

Shared build, test-build and publishing tooling for Zepp OS projects (Amazfit watches), so the projects that use it behave the same and don't drift apart. MIT licensed.

Used by [zepp-kestrel](https://github.com/raetha/zepp-kestrel) and [zepp-watch-faces](https://github.com/raetha/zepp-watch-faces).

## What's here

| Path | What it is |
| --- | --- |
| `zepp_devkit/` | The Python package and its `zepp-devkit` command: DEV variants, Zepp previews, release plans, test-build versions and notes from changelogs, packages and QR codes, store images, and the emulator (`zepp_devkit/emu/`, Node). |
| `preview/`, `preview-check/`, `setup/` | GitHub Actions wrapping the command, for projects that would rather `uses:` them. |
| `tests/`, `test/` | Tests: the package (pytest), the preview script against a fake Zeus and the emulator's start (no network, no login). |
| `docs/` | [Developing the devkit](docs/development.md), [ideas set aside](docs/backlog.md) and [review records](docs/audits.md). |

## Using it

**Pin it once, in the project's Python requirements** (`tools/requirements.txt`), so CI and local sessions run the same commit:

```
zepp-devkit @ git+https://github.com/raetha/zepp-devkit@<commit or tag>
```

`pip install -r tools/requirements.txt` then gives the `zepp-devkit` command. Run it from the project's folder:

```
zepp-devkit dev-version <component> [--last X.Y.Z-dev.N]
zepp-devkit dev-variant <src> <dst> --app-id N --build N [--version V] [--sha S] [--ignore P ...] [--stamp FILE ...]
zepp-devkit preview <project> <out> --watches "Amazfit Balance 3,Amazfit Balance 3 Ti" [--label L] [--color C] [--github]
zepp-devkit preview-check --build-result R [--failed TEXT] [--repositories TEXT]
zepp-devkit release-plan [--dev] [--github]
zepp-devkit changelog <component|CHANGELOG.md> <version> [--html]
zepp-devkit notes <component|CHANGELOG.md> <version> [--install FILE] [--test-build N [--intro TEXT]]
zepp-devkit extract-zpk <dist> <out.zpk> [--device-source N] [--device-zip out.zip]
zepp-devkit packages <dist> <out dir> --prefix NAME
zepp-devkit qr <out.png> <url> [--color #RRGGBB]
zepp-devkit store-images <raw dir> <out dir> [--shape round|square] [--icon logo.png]
zepp-devkit emu <setup|start|stop|install <dir>|apps|shot|tap|swipe|key|set|face|enable-aod|save-base|reset|rest> ...
```

Python code can import it too (`from zepp_devkit.changelog import section, to_html`, `from zepp_devkit.packages import picker`), for the parts that stay in each project: its pages and install texts.

**`zepp-devkit.json`** at the project's root lists its releasable components, for `release-plan`, `changelog` and `notes` (see `zepp_devkit/project.py`):

```json
{"components": [
  {"name": "kestrel", "app": "watch/app.json", "same_version": ["custom_components/kestrel/manifest.json"],
   "changelog": "CHANGELOG.md", "draft": "DRAFT", "tag": "{version}", "title": "{app_name} {version}"},
  {"each": "faces/*/app.json", "skip": ["*-dev"], "changelog": "{dir}/CHANGELOG.md", "draft": "{dir}/DRAFT", "title": "{app_name} {version}"}
]}
```

Tags are `<name>-<version>`, or the component's `tag` format; a version that has the older tag with a "v" before the version (`<name>-v<version>`) counts as released too. Parts that ship together under one version (a watch app and its Home Assistant integration) are one component: `same_version` lists the other version files, which must match. A component whose draft file exists is never released. For every other component `release-plan` fails unless its changelog has an `[Unreleased]` section, a section for its version once that's released, and, for a version about to be released, a dated one (`## [X.Y.Z] - YYYY-MM-DD`). With `--dev` (for a `dev` branch that holds the expected next version) the dated section isn't asked for, so run it without `--dev` on `main` and on pull requests into `main`.

**Test-build versions.** `dev-version <component> --last <the last published test build>` prints the next one: `X.Y.Z-dev.N`, where X.Y.Z is the expected next version from `dev` (or the next patch while `dev` still holds a released one, so the test build sorts above the release) and N counts the test builds of that version, starting again at 1 for a new one. Pass it to `dev-variant --version`. `--build` is the app's version code, which has to rise with every build whatever the version says: the workflow's run number does.

### In GitHub Actions

With the requirements pinned, CI runs the command after `pip install -r tools/requirements.txt`:

```yaml
on:
  push:
    branches: [main, dev]
  schedule:
    - cron: "17 9 */3 * *"   # previews expire after 7 days: every 3, so one run can fail

jobs:
  build:
    outputs:
      preview_failed: ${{ steps.preview.outputs.failed }}
    steps:
      # ... pip install -r tools/requirements.txt; zepp-devkit dev-variant ... ; zeus build ...
      - id: preview
        env:
          ZEPP_APPTOKEN: ${{ secrets.ZEPP_APPTOKEN }}
          ZEPP_USERID: ${{ secrets.ZEPP_USERID }}
          ZEPP_CNAME: ${{ secrets.ZEPP_CNAME }}
        run: zepp-devkit preview watch-dev out-dev/watch --watches "Amazfit Balance 3,Amazfit Balance 3 Ti" --github

  preview-check:
    needs: [build]
    if: always() && github.event_name == 'schedule'
    runs-on: ubuntu-24.04
    steps:
      # ... checkout and pip install -r tools/requirements.txt
      - env:
          BUILD: ${{ needs.build.result }}
          FAILED: ${{ needs.build.outputs.preview_failed }}
        run: zepp-devkit preview-check --build-result "$BUILD" --failed "$FAILED"
```

`preview --github` writes `url`, `expires` and `failed` to the step's outputs and never fails the step: when no preview was made (no login, an expired login, Zeus gave no QR code) `failed` says why, with an annotation, and the project's page falls back to its own codes. When one step uploads several projects (one per watch face), `failed` names every one that failed. `preview-check` then fails scheduled runs, so an expired login gets noticed. Schedules run the default branch's copy of a workflow.

Projects that would rather not install it can use the actions, pinned to a commit: `raetha/zepp-devkit/preview@<sha>` (inputs `project`, `out`, `watches`, `label`, `qr-color`; outputs `url`, `expires`, `failed`), `raetha/zepp-devkit/preview-check@<sha>` (`failed`, `build-result`, `repositories`), and `raetha/zepp-devkit/setup@<sha>` (installs the command at that commit).

### The emulator

`zepp-devkit emu` runs Zepp's QEMU emulator with the real firmware (the Balance 2 image, API level 4.2), headless. It keeps its files in `<project>/tools/.emu/` (ignore it in git), needs the `ws` npm package in the project, and, on Linux x86_64, `libvte-2.91-0`, `libaio1t64`, `libsdl2-2.0-0`, `xvfb`, `xdotool` and Zeus. `zepp-devkit emu setup` downloads it (about 240 MB, from `*.zepp.com` and `*.huami.com`), `start` boots it, `install <dir>` builds and installs an app or watch face (a folder with `app.json`, or its name one level down, as in `faces/<face>`), and `shot`, `tap`, `swipe`, `key`, `set` drive it. Zepp's images can't be decoded by the emulator, so `install` swaps the source PNGs back in, at the size the build gave them. Each project documents its own quirks (screen timeout, buttons, which sensors are fed).

### The Docker emulator

Zepp's simulator has had a second emulator since 2.1.4, off by default in Zepp's own app. Use both: this one for a quick look and for anything above API level 4.2, the QEMU one for test values, a particular watch and an older level.

```bash
zepp-devkit emu setup --docker                          # about a minute, 470 MB to download; 2 GB on disk per screen size
zepp-devkit emu start --docker --time 2026-10-15T10:08:00   # about 10 seconds
zepp-devkit emu install <dir>                           # and shot, tap, swipe, key, set, face, apps, rest, enable-aod
zepp-devkit emu stop                                    # the commands go to the QEMU emulator again
```

It needs Docker, `xdotool`, Zeus and the `ws` package, and downloads from `upload-cdn.zepp.com` and, for the clock, Ubuntu's package servers. Its files are in `tools/.emu/docker/`, the firmware's log in `logs/simulator.log` there, and `reset` puts the watch back to its factory state. For a newer one from Zepp, delete that folder, run `docker image rm zepp-devkit-emu zepp-devkit-emu:zepp` and set it up again. `--screen` takes `480x480` (the default), `466x466`, `390x450`, `432x514` or `lyon` (the Balance 2).

| | QEMU (default) | Docker |
| --- | --- | --- |
| Start | about 40 s | about 10 s |
| API level | the watch's own: 4.2 on the Balance 2, 4.4 on the Bip Max | 5.0. Zepp's app lets you pick a lower one, which changes nothing: newer features stay there |
| Watches | one image per model | one generic watch per screen size |
| Test values (`set`) in widgets bound to a data type | yes | yes, but heart rate turned to "--" |
| Test values in code (`@zos/sensor`) | steps, calories, heart rate, battery | none: steps, calories and heart rate read 0, battery 50 |
| Values of its own | sleep, blood oxygen | those, and training load, VO2 max and recovery time |
| The build's own images | not decoded, so `install` swaps the PNGs in | decoded, but dark blues came out green, so `install` swaps the PNGs in here too; `--as-built` keeps them |
| An installed app | open it from the app list | opens by itself |

`key backspace` opens the app list from the face here, and `key home` does nothing. From the always-on screen, `key backspace` or `key ret` wakes the watch; a tap and `face` don't.

### What the preview does, and why

- Only a real `zeus preview` upload makes the iPhone Zepp app list a test build under Developer Mode, and give an app its Settings page. Our own `.zpk` QR codes (`zpkd1://…`) and a copy of Zeus's upload request (a normal all-watch build cut to one package) never did, under any app ID. `zeus preview` builds in preview mode for the chosen watches, without intermediate products.
- Give test builds their own app ID, registered in the [Zepp Console](https://console.zepp.com/) (a "<Name> DEV" app), not a made-up one.
- Zeus draws the QR code in the terminal but never prints its URL: `zepp_devkit/preview/zeus_preview_hook.cjs`, preloaded with `NODE_OPTIONS=--require`, prints it. A comma-separated `-t` list needs `-s`; Zeus runs with `</dev/null` and a timeout, since an expired login waits for a browser forever.
- A preview's QR code is valid for 7 days; each upload makes a new one. Install it in the Zepp app: Profile → your watch → Developer Mode → + → Scan.
- On an iPhone, the Zepp app keeps the phone side (side service and settings page) of the first build it installed for an app ID, through later previews; only reinstalling the Zepp app replaces it. Watch faces have no phone side.

### Updating, and trying devkit changes in a project

Projects pin a release tag (`@X.Y.Z`; `@vX.Y.Z` up to 0.2.0). To update, change the pin in `tools/requirements.txt` (Dependabot may propose it). To try a devkit change before it's released, push it to this repository's `dev` and, on a branch of the project, pin that commit (`@<sha>`); the project's pull request then runs its CI against it. Projects don't follow this repository's `dev` branch directly: a moving reference would change their builds without a commit of their own, and a broken devkit `dev` would break every project at once.

## The Zepp login

The actions need a Zepp developer login, as three repository secrets (**Settings → Secrets and variables → Actions**) in each repository that uses them: `ZEPP_APPTOKEN`, `ZEPP_USERID`, `ZEPP_CNAME`. One login serves every repository; when it expires, update them all. To get it, from any browser including a phone:

1. Open https://user.zepp.com/universalLogin/index.html#/login?project_name=zeppos_zeus_cli&platform_app=com.huami.webapp&project_redirect_uri=http%3A%2F%2Flocalhost%3A8765%2Flogin%2Fcallback and sign in with the Zepp developer account.
2. The browser then tries to open `http://localhost:8765/login/callback?apptoken=…&userid=…&cname=…` and fails to connect. That's expected: the address bar holds the values. Copy them into the three secrets (`apptoken` → `ZEPP_APPTOKEN`, `userid` → `ZEPP_USERID`, `cname` → `ZEPP_CNAME`; still URL-encoded is fine).

`cname` is a comma-separated list of the account's regional hosts; uploads go to the `api-mifit` one. When the token expires, runs say so ("Zepp refused the login"), and scheduled runs fail.

**Treat the token like a password.** In CI: `zepp_devkit/preview/zeus_login.sh` writes it into Zeus's own login file (`~/.zepp/.zeus`, keys `____user_zepp_com__token`, `…__userid`, `…__cname`, after a newline, since Zeus writes that file without a final one) only while Zeus runs, and puts the file back after; the decoded values are masked in logs (`::add-mask::`); GitHub never gives secrets to pull requests from forks. Never paste the token into a chat or a sandbox. Never print the Zepp app's own log anywhere public (it holds apps' stored settings, tokens included), and never run `zeus bridge` in CI: once connected, it streams that log.

## Developing

See [docs/development.md](docs/development.md), and [CONTRIBUTING.md](CONTRIBUTING.md) for issues and pull requests.
