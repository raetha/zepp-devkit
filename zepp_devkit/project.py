"""A project's releasable components, from `zepp-devkit.json` at its root.

    {"components": [
      {"name": "watch", "app": "watch/app.json", "changelog": "watch/CHANGELOG.md",
       "draft": "watch/DRAFT", "title": "{app_name} watch app"},
      {"name": "ha", "manifest": "custom_components/kestrel/manifest.json",
       "changelog": "ha/CHANGELOG.md", "draft": "ha/DRAFT", "title": "{app_name} Home Assistant component"},
      {"each": "faces/*/app.json", "skip": ["*-dev"], "changelog": "{dir}/CHANGELOG.md",
       "draft": "{dir}/DRAFT", "title": "{app_name} {version}"}
    ]}

A component's version comes from "app", a Zeus `app.json` (app.version.name, name app.appName),
or from "manifest", a Home Assistant `manifest.json` or a Python package's `pyproject.toml`
(version, name). With "each", every matching app.json is a component named after its folder
({dir} is that folder, {name} its name). Tags are `<name>-<version>`, or the component's "tag"
format (e.g. "{version}"). A version also counts as released when it has the older tag with a
"v" before the version (`<name>-v<version>`, `v<version>`), so projects that tagged that way
don't release a version twice. A component whose draft file exists is never released.

Parts that ship together under one version are one component: its "app" or "manifest" gives
the version, and "same_version" lists the other version files (app.json or manifest.json),
which must hold the same version:

    {"components": [
      {"name": "kestrel", "app": "watch/app.json",
       "same_version": ["custom_components/kestrel/manifest.json"],
       "changelog": "CHANGELOG.md", "draft": "DRAFT", "tag": "{version}", "title": "{app_name} {version}"}
    ]}
"""
import fnmatch
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG = "zepp-devkit.json"


@dataclass
class Component:
    name: str
    version: str
    app_name: str
    changelog: Path
    draft: bool
    title: str
    tag_format: str = "{name}-{version}"
    others: dict = field(default_factory=dict)  # same_version: path -> the version it holds

    def tag_of(self, version):
        """The tag of any version of this component."""
        return self.tag_format.format(name=self.name, version=version, app_name=self.app_name)

    @property
    def tag(self):
        return self.tag_of(self.version)

    @property
    def legacy_tag(self):
        """The tag with a "v" before the version, as earlier releases were tagged."""
        return self.tag_of(f"v{self.version}")


def _version(root, path):
    """-> (version, app name) from a Zeus app.json, a Home Assistant manifest.json or a pyproject.toml."""
    text = (root / path).read_text()
    if str(path).endswith(".toml"):
        project = tomllib.loads(text)["project"]
        return project["version"], project["name"]
    data = json.loads(text)
    if "app" in data:  # Zeus app.json
        return data["app"]["version"]["name"], data["app"]["appName"]
    return data["version"], data["name"]  # Home Assistant manifest.json


def _read(root, spec, path, name=None, folder=None):
    version, app_name = _version(root, path)
    name = name or spec["name"]
    fields = {"name": name, "dir": folder or "", "version": version, "app_name": app_name}

    def fmt(key, default=""):
        return str(spec.get(key, default)).format(**fields)

    draft = fmt("draft")
    return Component(
        name=name,
        version=version,
        app_name=app_name,
        changelog=root / fmt("changelog"),
        draft=bool(draft) and (root / draft).exists(),
        title=fmt("title", "{app_name} {version}"),
        tag_format=spec.get("tag", "{name}-{version}"),
        others={p: _version(root, p)[0] for p in spec.get("same_version", [])},
    )


def components(root="."):
    root = Path(root)
    spec = json.loads((root / CONFIG).read_text())
    out = []
    for c in spec["components"]:
        if "each" in c:
            for app in sorted(root.glob(c["each"])):
                folder = app.parent
                if any(fnmatch.fnmatch(folder.name, s) for s in c.get("skip", [])):
                    continue
                out.append(_read(root, c, app.relative_to(root), name=folder.name, folder=str(folder.relative_to(root))))
        else:
            out.append(_read(root, c, c.get("app") or c["manifest"]))
    return out


def component(name, root="."):
    for c in components(root):
        if c.name == name:
            return c
    raise SystemExit(f"no component {name!r} in {CONFIG}")
