#!/usr/bin/env python3
"""Make an emulator install package for an app or watch face: its device.zip with the original PNGs.

`zeus build` converts images to the watch's own compressed format, which the QEMU
emulator can't decode (every image fails to load). The emulator shows plain PNGs, so
we swap the app's source assets back in, each at the size the build gave it: on a screen
other than the one the sources are drawn for, the build scales them, and the code that
places them counts on that. Layout, code and what the build adds to the assets (the
translations, assets/raw/locale/) are unchanged.

  python3 prepare.py <project dir, e.g. watch or faces/sextant> out.zip [--device-source N] [--as-built]

--as-built keeps the build's own images, scaled for that screen: for the Docker emulator, which
can decode them.
"""
import argparse
import io
import json
import struct
import zipfile
from pathlib import Path

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("app", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--device-source", type=int, default=9568512)   # Amazfit Balance 2 (the emulated watch)
ap.add_argument("--as-built", action="store_true")
a = ap.parse_args()


def built_size(data):
    """(width, height) of an image as the build writes it, or None for anything else. It's a TGA
    whose width is padded to a multiple of 16; the real one follows "SOMH" in the ID field."""
    if len(data) < 24 or data[18:22] != b"SOMH":
        return None
    return struct.unpack_from("<H", data, 22)[0], struct.unpack_from("<H", data, 14)[0]


def at_size(png, size):
    """The PNG file's bytes, scaled when the build's image has another size."""
    data = png.read_bytes()
    if size is None:
        return data
    with Image.open(io.BytesIO(data)) as im:
        if im.size == size:
            return data
        scaled = io.BytesIO()
        im.convert("RGBA").resize(size, Image.LANCZOS).save(scaled, "PNG")
    return scaled.getvalue()


zabs = sorted((a.app / "dist").glob("*.zab"))
if len(zabs) != 1:
    raise SystemExit(f"expected one .zab in {a.app}/dist (run zeus build), found {len(zabs)}")
device = None
with zipfile.ZipFile(zabs[0]) as zab:
    screens = {z["name"]: z["platforms"][0]["screenType"] for z in json.loads(zab.read("manifest.json"))["zpks"]}
    for name in zab.namelist():
        if not name.endswith(".zpk"):
            continue
        with zipfile.ZipFile(io.BytesIO(zab.read(name))) as zpk:
            d = zpk.read("device.zip")
        with zipfile.ZipFile(io.BytesIO(d)) as dz:
            if a.device_source in [p.get("deviceSource") for p in json.loads(dz.read("app.json"))["platforms"]]:
                device, square = d, screens.get(name) == "square"
                break
if device is None:
    raise SystemExit(f"no package targets deviceSource {a.device_source}")

if a.as_built:
    a.out.write_bytes(device)
    with zipfile.ZipFile(io.BytesIO(device)) as dz:
        print(json.loads(dz.read("app.json"))["app"]["appId"])
    raise SystemExit

# the asset folder for the screen's shape (assets/<target>.r/ or .s/)
folders = [d for shape in ("sr" if square else "r") for d in sorted((a.app / "assets").glob(f"*.{shape}")) if d.is_dir()]
if not folders:
    raise SystemExit(f"no assets/<target>.{'s' if square else 'r'} folder in {a.app}")
src_assets = folders[0]
sources = {"assets/" + f.relative_to(src_assets).as_posix(): f for f in sorted(src_assets.rglob("*")) if f.is_file()}
with zipfile.ZipFile(io.BytesIO(device)) as dz, zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as out:
    built = {info.filename: info for info in dz.infolist()}
    for name, info in built.items():
        if name not in sources:
            out.writestr(info, dz.read(info))
    for name, f in sources.items():
        out.writestr(name, at_size(f, built_size(dz.read(name)) if name in built else None))
    app_id = json.loads(dz.read("app.json"))["app"]["appId"]
print(app_id)
