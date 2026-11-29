#!/usr/bin/env python3
"""Stage the experimental KS overlay in a prepared Kukui Lineage tree."""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

KUKUI_REVISION = "815516f7deb81f0694cc34e4fd8e836bbd19a5c3"
APK_SHA256 = "e8d1c5c97ed711c57b85fd561a3bc536e3eac76325526560c73988be99b3ac7d"
PROJECT = Path(__file__).resolve().parent
INCLUDE = "\n$(call inherit-product, vendor/kodama-ks/kiosk.mk)\n"


def fail(message):
    raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git(kukui, *args):
    return subprocess.check_output(
        ["git", "-C", str(kukui), *args], text=True, stderr=subprocess.PIPE
    ).strip()


def stage(lineage, kukui, apk):
    lineage = lineage.resolve(strict=True)
    kukui = kukui.resolve(strict=True)
    apk = apk.resolve(strict=True)
    if git(kukui, "rev-parse", "HEAD") != KUKUI_REVISION:
        fail(f"Kukui checkout must be at {KUKUI_REVISION}")
    if git(kukui, "status", "--porcelain", "--untracked-files=no"):
        fail("Kukui checkout has tracked modifications")
    if digest(apk) != APK_SHA256:
        fail("APK SHA-256 does not match the pinned official release")

    original = kukui / "device/google/kukui/lineage_kukui.mk"
    product = lineage / "device/google/kukui/lineage_kukui.mk"
    expected = original.read_text() + INCLUDE
    if product.is_symlink():
        if product.resolve(strict=True) != original:
            fail(f"{product} does not link to the specified Kukui checkout")
    elif not product.is_file() or product.read_text() != expected:
        fail(f"{product} is not the expected upstream link or staged product")

    if not (lineage / "hardware/interfaces/audio/aidl/default/include/core-impl/KukuiMixer.h").is_file():
        fail("Kukui patches are not applied; run upstream apply-patches.sh first")

    vendor = lineage / "vendor/kodama-ks"
    files = {
        "Android.bp": PROJECT / "overlay/Android.bp",
        "kiosk.mk": PROJECT / "overlay/kiosk.mk",
        "kiosk-satellite.apk": apk,
    }
    if vendor.exists() or vendor.is_symlink():
        if vendor.is_symlink() or not vendor.is_dir():
            fail(f"refusing to overwrite {vendor}")
        if {p.name for p in vendor.iterdir()} != set(files):
            fail(f"unexpected contents in {vendor}; refusing to overwrite")
        for name, source in files.items():
            dest = vendor / name
            if dest.is_symlink() or not dest.is_file() or digest(dest) != digest(source):
                fail(f"{dest} differs; refusing to overwrite")
    else:
        vendor.mkdir(parents=True)
        for name, source in files.items():
            shutil.copyfile(source, vendor / name)

    if product.is_symlink():
        product.unlink()
        product.write_text(expected)
    print(f"Staged KS in {lineage}; upstream Kukui checkout was not modified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lineage", required=True, type=Path)
    parser.add_argument("--kukui", required=True, type=Path)
    parser.add_argument("--apk", required=True, type=Path)
    args = parser.parse_args()
    try:
        stage(args.lineage, args.kukui, args.apk)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
