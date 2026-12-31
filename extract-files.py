#!/usr/bin/env python3
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
"""Copy only the PEYM00 firmware inputs from an authorized Android device.

This read-only collector uses public device paths and the current ADB permissions.
Use restore-inputs.py to verify and install the collected files.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

import ims_aidl
import ossi_inputs


def sources(system, with_hal=False, with_compat=False):
    rows = ossi_inputs.inputs()
    files = {}
    if system == "stock":
        if with_compat:
            files[ims_aidl.FRAMEWORK] = ims_aidl.STOCK
            files.update({src: digest for src, (_, digest) in ossi_inputs.stock_compat().items()})
        if with_hal:
            # The source HWC build extracts a pressed icon from this file.
            files["system_ext/priv-app/SystemUI/SystemUI.apk"] = (
                "97dca84a2b8c569e0d7ae1021bc4c8d4af6dc41d541469a6bc4ec27e48ef4769"
            )
        for tag, src, digest, _ in rows.values():
            if tag in ("vendor", "device"):
                continue
            if tag.startswith("elf:"):
                digest = tag.split(":")[2]
            if files.setdefault(src, digest) != digest:
                raise ValueError(f"Conflicting digests for {src}")
    else:
        extras = {d: h for d, (tag, _, h, _) in rows.items() if tag in ("device", "vendor")}
        for dest, src in ossi_inputs.profile(extras).items():
            if src == "BOOT/dtb":
                continue
            part, rel = src.split("/", 1)
            # Android re-signs the IMS APK and repackages the framework jar.
            # restore-inputs checks their hashes after converting to source format.
            files[f"{part.lower()}/{rel}"] = None if part == "SYSTEM" and rel.endswith(
                ("/ImsService.apk", "/oplus-ims-aidl.jar")) else extras[dest]
    return files


def receive(stream, files, root):
    missing = set(files)
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for member in archive:
            rel = member.name
            if rel not in missing or not member.isreg() or member.size > 128 << 20:
                raise ValueError(f"Unexpected or repeated entry: {rel}")
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            if files[rel]:
                with path.open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() != files[rel]:
                        raise ValueError(f"Firmware revision mismatch: {rel}")
            missing.remove(rel)
    if missing:
        raise ValueError(f"{len(missing)} files missing, including {min(missing)}. Try an offline dump.")


def pull(serial, dest, files):
    if dest.resolve().is_relative_to(ossi_inputs.HERE):
        raise ValueError("Keep the private dump outside the device repository")
    if dest.exists() or dest.is_symlink():
        raise ValueError("Choose a fresh output directory outside your source repositories")
    adb = ["adb", "-s", serial, "shell", "-T"]
    if subprocess.check_output(adb + ["getprop", "ro.boot.prjname"], text=True).strip() != "21061":
        raise ValueError("Expected project 21061")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp, tempfile.TemporaryFile() as names:
        root = Path(tmp) / "dump"
        root.mkdir(mode=0o700)
        names.write(("\n".join(sorted(files)) + "\n").encode())
        names.seek(0)
        with subprocess.Popen(adb + ["cd / && toybox tar -cf - -T -"], stdin=names,
                              stdout=subprocess.PIPE) as proc:
            try:
                receive(proc.stdout, files, root)
                # Consume any tar block padding so the sender can finish.
                if proc.stdout.read(32768).strip(b"\0") or proc.stdout.read(1):
                    raise ValueError("Unexpected trailing data after firmware files")
                if proc.wait():
                    raise ValueError("Could not read firmware with current ADB permissions")
            finally:
                if proc.poll() is None:
                    proc.terminate()
        root.rename(dest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", choices=["stock", "lineage"], help="PEYM00 ColorOS or ossi A317r4")
    p.add_argument("--with-hal", action="store_true", help="Include ColorOS SystemUI for the optional HWC rebuild")
    p.add_argument("--with-compat", action="store_true", help="Include ColorOS files for recover-extras.py")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="Show required paths without using ADB")
    group.add_argument("--serial", help="Authorized Android serial, as shown by adb devices")
    p.add_argument("--output", type=Path, help="New private output directory")
    args = p.parse_args()
    if bool(args.output) != bool(args.serial):
        p.error("Use --serial together with --output")
    if (args.with_hal or args.with_compat) and args.source != "stock":
        p.error("Use --with-hal and --with-compat only with stock")
    try:
        inputs = sources(args.source, args.with_hal, args.with_compat)
        if args.list:
            print(*sorted(inputs), sep="\n")
        else:
            pull(args.serial, args.output, inputs)
            print(f"Collected {len(inputs)} files. Run restore-inputs.py for full verification.")
            if args.source == "lineage":
                print("Also provide the matching boot.img, recovery.img or BOOT/dtb.")
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as err:
        raise SystemExit(str(err))
