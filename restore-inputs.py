#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Restore the pinned PEYM00 inputs or verify an existing tree. Requires Python 3.11+."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import BadZipFile

import ossi_inputs

here = Path(__file__).resolve().parent


def check(path, digest):
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Hash mismatch: {path}")


def child(root, rel):
    path = root / rel
    if not path.resolve().is_relative_to(root) or path.is_symlink():
        raise ValueError(f"Unexpected path: {path}")
    return path


def fixup(ready, operation):
    def edit(*args):
        subprocess.run(["patchelf", *args, ready], check=True)
    if operation == "base-first":
        edit("--remove-needed", "libbase.so")
        edit("--add-needed", "libbase_compat.so")
        edit("--add-needed", "libbase.so")
    elif operation == "libwpa_sk_dup_compat.so":
        edit("--add-needed", operation)
    elif operation in ("libc++_shared.so", "libc++_shared.so+libprocessgroup_compat.so"):
        edit("--replace-needed", "libc++.so", "libc++_shared.so")
        if operation.endswith("libprocessgroup_compat.so"):
            edit("--add-needed", "libprocessgroup_compat.so")
    else:
        raise ValueError(operation)


def restore(args, tmp):
    target = args.target.resolve()
    stock = args.stock and args.stock.resolve()
    supplement = args.supplement and args.supplement.resolve()
    vendor = args.vendor_repo and args.vendor_repo.resolve()
    if vendor:
        revision = (here / "vendor-revision").read_text().strip()
        head = subprocess.check_output(["git", "-C", vendor, "rev-parse", "HEAD"], text=True).strip()
        if head != revision:
            raise ValueError(f"Expected proprietary_vendor_oplus_ossi at {revision}")
    rows = ossi_inputs.inputs()
    extras = {dest: digest for dest, (tag, _, digest, _) in rows.items() if tag in ("device", "vendor")}
    if args.mali:
        mapping = ossi_inputs.profile(extras)
        for dest in extras.keys() - mapping.keys():
            del rows[dest]
        if args.lineage:
            supplement = tmp / "supplement"
            ossi_inputs.collect(args.lineage.resolve(), supplement, mapping, extras)
    if args.save_from:
        supplement = args.save_from.resolve()
        rows = {dest: rows[dest] for dest in extras}
    pending = []
    errors = []
    for dest, (tag, source, digest, mode) in rows.items():
        path = child(target, dest)
        try:
            if args.verify or path.exists():
                check(path, digest)
                if (path.stat().st_mode & 0o111) != (mode & 0o111):
                    raise ValueError(f"Executable bits differ: {dest}")
                if not args.dry_run or args.verify:
                    continue
            if vendor:
                # These are final, already fixed-up files.
                src = child(vendor, dest)
            elif tag.startswith("elf:"):
                _, operation, original = tag.split(":")
                src = child(stock, source)
                check(src, original)
                # Check every conversion before installing any destination.
                ready = tmp / digest
                shutil.copyfile(src, ready)
                fixup(ready, operation)
                src = ready
            else:
                src = child(stock if tag == "stock" else supplement, source)
            check(src, digest)
            pending.append((src, path, mode, digest))
        except (OSError, ValueError) as err:
            errors.append(str(err))
    if errors:
        raise ValueError("\n".join(errors[:20]) + f"\n{len(errors)} invalid inputs. No files installed.")
    if args.dry_run:
        print(f"Verified {len(rows)} source files. Dry run, no files installed.")
        return
    for src, path, mode, digest in pending:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent) as out:
            with src.open("rb") as stream:
                shutil.copyfileobj(stream, out, 1024 * 1024)
            out.flush()
            ready = Path(out.name)
            check(ready, digest)
            ready.chmod(mode)
            path.hardlink_to(ready)
    print(f"Verified {len(rows)} files, installed {len(pending)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", type=Path, help="LineageOS top directory")
    p.add_argument("--stock", type=Path, help="Extracted ColorOS system, vendor, odm and system_ext")
    p.add_argument("--mali", action="store_true", help="Only the 6,125 inputs for the default Mali configuration")
    p.add_argument("--dry-run", action="store_true", help="Check all sources and conversions without installing")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--supplement", type=Path, help="Private supplement in device and vendor directory layout")
    group.add_argument("--lineage", type=Path, help="A317r4 partition dump or target-files archive for --mali")
    group.add_argument("--vendor-repo", type=Path, help="Pinned proprietary_vendor_oplus_ossi checkout")
    group.add_argument("--verify", action="store_true", help="Check the installed inputs")
    group.add_argument("--save-from", type=Path, help="Export the 39 local extras from a matching Lineage tree")
    args = p.parse_args()
    if bool(args.stock) != bool(args.supplement or args.lineage):
        p.error("Use --stock with --supplement or --lineage only")
    if not (args.verify or args.vendor_repo) and args.mali != bool(args.lineage):
        p.error("Use --mali with --stock and --lineage, --vendor-repo or --verify")
    if args.mali and os.environ.get("OSSI_GPU", "mali") != "mali":
        p.error("Select the default Mali GPU when using --mali")
    if args.verify and args.dry_run:
        p.error("--verify already checks installed files without writing")
    try:
        with tempfile.TemporaryDirectory(prefix="ossi-inputs-") as stage:
            restore(args, Path(stage))
    except (OSError, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as err:
        raise SystemExit(str(err))
