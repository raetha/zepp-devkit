#!/usr/bin/env python3
"""Make an emulator install package for an app or watch face: its device.zip with the original PNGs.

`zeus build` converts images to the watch's own compressed format, which the QEMU
emulator can't decode (every image fails to load). The emulator shows plain PNGs, so
we swap the app's source assets back in. Layout, code and what the build adds to the
assets (the translations, assets/raw/locale/) are unchanged.

  python3 prepare.py <project dir, e.g. watch or faces/sextant> out.zip [--device-source N] [--as-built]

--as-built keeps the build's own images, scaled for that screen: for the Docker emulator, which
can decode them.
"""
import argparse
import io
import json
import zipfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("app", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--device-source", type=int, default=9568512)   # Amazfit Balance 2 (the emulated watch)
ap.add_argument("--as-built", action="store_true")
a = ap.parse_args()

zabs = sorted((a.app / "dist").glob("*.zab"))
if len(zabs) != 1:
    raise SystemExit(f"expected one .zab in {a.app}/dist (run zeus build), found {len(zabs)}")
device = None
with zipfile.ZipFile(zabs[0]) as zab:
    for name in zab.namelist():
        if not name.endswith(".zpk"):
            continue
        with zipfile.ZipFile(io.BytesIO(zab.read(name))) as zpk:
            d = zpk.read("device.zip")
        with zipfile.ZipFile(io.BytesIO(d)) as dz:
            if a.device_source in [p.get("deviceSource") for p in json.loads(dz.read("app.json"))["platforms"]]:
                device = d
                break
if device is None:
    raise SystemExit(f"no package targets deviceSource {a.device_source}")

if a.as_built:
    a.out.write_bytes(device)
    with zipfile.ZipFile(io.BytesIO(device)) as dz:
        print(json.loads(dz.read("app.json"))["app"]["appId"])
    raise SystemExit

# the round-screen asset folder (assets/<target>.r/)
src_assets = next((d for d in sorted((a.app / "assets").glob("*.r")) if d.is_dir()), None)
if src_assets is None:
    raise SystemExit(f"no assets/<target>.r folder in {a.app}")
sources = {"assets/" + f.relative_to(src_assets).as_posix(): f for f in sorted(src_assets.rglob("*")) if f.is_file()}
with zipfile.ZipFile(io.BytesIO(device)) as dz, zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as out:
    for info in dz.infolist():
        if info.filename not in sources:
            out.writestr(info, dz.read(info))
    for name, f in sources.items():
        out.write(f, name)
    app_id = json.loads(dz.read("app.json"))["app"]["appId"]
print(app_id)
