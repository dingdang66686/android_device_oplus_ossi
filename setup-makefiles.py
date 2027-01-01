#!/usr/bin/env python3
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
"""Check the paired PEYM00 vendor rules and materialize them without overwriting edits."""
import argparse
from pathlib import Path
import re

import ossi_inputs

RULES = ("Android.bp", "Android.mk", "BoardConfigVendor.mk", "ossi-vendor.mk")
TEMPLATES = ossi_inputs.HERE.parent / "android_manifest_ossi/vendor-metadata"


def check_rules():
    rows = ossi_inputs.inputs()
    extra = {d: h for d, (kind, _, h, _) in rows.items() if kind in ("vendor", "device")}
    available = (set(rows) - extra.keys()) | ossi_inputs.profile(extra).keys()
    data = {name: (TEMPLATES / name).read_bytes() for name in RULES}
    refs = set(re.findall(r'"((?:compat_libs|proprietary)/[^"]+)"', data["Android.bp"].decode()))
    copies = set(re.findall(r'vendor/oplus/ossi/((?:compat_libs|proprietary)/[^:\s]+):',
                            data["ossi-vendor.mk"].decode()))
    if not refs or not copies:
        raise ValueError("Review the vendor rule layout")
    missing = {"vendor/oplus/ossi/" + rel for rel in refs | copies} - available
    if missing:
        raise ValueError("Unlisted vendor inputs: " + ", ".join(sorted(missing)))
    print(f"Checked {len(refs)} Soong inputs and {len(copies)} Make copy sources")
    return data


def install(target, data, dry_run):
    dest = target.resolve() / "vendor/oplus/ossi"
    if dest.resolve() != dest:
        raise ValueError("Unexpected vendor output symlink")
    for name, content in data.items():
        path = dest / name
        if path.is_symlink() or (path.exists() and path.read_bytes() != content):
            raise ValueError(f"Conflicting vendor rules: {path}")
    if dry_run:
        return
    dest.mkdir(parents=True, exist_ok=True)
    for name, content in data.items():
        path = dest / name
        if not path.exists():
            with path.open("xb") as output:
                output.write(content)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--target", type=Path, help="Android top directory")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    try:
        data = check_rules()
        if args.target:
            install(args.target, data, args.dry_run)
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
