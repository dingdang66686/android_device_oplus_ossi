#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read the 28 Mali-profile inputs from the pinned full A317r4 OTA on Linux."""
import argparse
import ctypes as c
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import BadZipFile, ZipFile

import ossi_inputs

OTA_SHA256 = "d844891cb0d10cce606852f6135a9306a47498983da88fbbce819390156c290d"
BLOCK = 4096
MIB = 1 << 20
# Logical sizes from the signed package. Only new blocks need physical storage.
PARTITIONS = {"odm": 786432, "system": 786432, "vendor": 393216}


def transfer(data, blocks):
    """Parse full-image v4 transfers, retaining new ranges in stream order."""
    lines = data.decode("ascii").splitlines()
    if len(lines) < 5 or lines[0] != "4" or lines[2:4] != ["0", "0"]:
        raise ValueError("Expected a full, stash-free Android transfer list v4")
    spans, new = [], []
    written = 0
    for line in lines[4:]:
        op, ranges = line.split()
        count, *points = map(int, ranges.split(","))
        if op not in ("new", "zero", "erase") or not count or count != len(points) or count % 2:
            raise ValueError(f"Unsupported transfer or malformed ranges: {op}")
        for start, end in zip(points[::2], points[1::2]):
            if not 0 <= start < end <= blocks:
                raise ValueError("Out-of-bounds transfer")
            spans.append((start, end))
            if op != "erase":
                written += end - start
            if op == "new":
                new.append((start, end))
    cursor = 0
    for start, end in sorted(spans):
        if start != cursor:
            raise ValueError("Overlapping or missing transfer blocks")
        cursor = end
    if cursor != blocks or written != int(lines[1]) or not new:
        raise ValueError("Unexpected transfer totals")
    if sum(end - start for start, end in new) * BLOCK > 2200 * MIB:
        raise ValueError("Unexpected image allocation")
    return new


def brotli(src):
    """Stream from a ZIP member through the Linux Brotli decoder with bounded buffers."""
    lib = c.CDLL("libbrotlidec.so.1")
    size_p, char_pp = c.POINTER(c.c_size_t), c.POINTER(c.c_char_p)
    lib.BrotliDecoderCreateInstance.argtypes = [c.c_void_p] * 3
    lib.BrotliDecoderCreateInstance.restype = c.c_void_p
    lib.BrotliDecoderDestroyInstance.argtypes = [c.c_void_p]
    lib.BrotliDecoderDestroyInstance.restype = None
    decode = lib.BrotliDecoderDecompressStream
    decode.argtypes = [c.c_void_p, size_p, char_pp, size_p, char_pp, size_p]
    decode.restype = c.c_int
    success, need_input, need_output = 1, 2, 3
    buf = c.create_string_buffer(MIB)
    state = lib.BrotliDecoderCreateInstance(None, None, None)
    if not state:
        raise MemoryError("Failed to allocate Brotli decoder")
    try:
        result = need_input
        while result != success:
            if result == need_input:
                chunk = src.read(MIB)
                if not chunk:
                    raise ValueError("Truncated Brotli stream")
                available, at = c.c_size_t(len(chunk)), c.c_char_p(chunk)
            space, out = c.c_size_t(MIB), c.cast(buf, c.c_char_p)
            result = decode(state, c.byref(available), c.byref(at), c.byref(space), c.byref(out), None)
            if result not in (success, need_input, need_output):
                raise ValueError("Invalid Brotli stream")
            if space.value < MIB:
                yield buf[:MIB - space.value]
        if available.value or src.read(1):
            raise ValueError("Trailing Brotli data")
    finally:
        lib.BrotliDecoderDestroyInstance(state)


def sparse_image(path, blocks, ranges, chunks):
    # A fresh sparse file already reads as zero in every zero/erase range.
    with path.open("xb") as image:
        remaining = 0
        spans = iter(ranges)
        for chunk in chunks:
            data = memoryview(chunk)
            while data:
                if not remaining:
                    span = next(spans, None)
                    if span is None:
                        raise ValueError("Extra decompressed blocks")
                    start, end = span
                    image.seek(start * BLOCK)
                    remaining = (end - start) * BLOCK
                n = min(remaining, len(data))
                image.write(data[:n])
                remaining -= n
                data = data[n:]
        if remaining or next(spans, None) is not None:
            raise ValueError("Missing decompressed blocks")
        image.truncate(blocks * BLOCK)
        image.flush()
        os.fsync(image.fileno())
    return path.stat().st_blocks * 512


def dump_file(image, root, member):
    partition, rel = member.split("/", 1)
    if not re.fullmatch(r"[A-Za-z0-9_.@+/-]+", rel) or ".." in rel.split("/") or rel.startswith("/"):
        raise ValueError(f"Unexpected partition path: {rel}")
    dst = root / member
    dst.parent.mkdir(parents=True, exist_ok=True)
    # system-as-root images place the files under /system inside the image.
    for prefix in (("/system/", "/") if partition == "SYSTEM" else ("/",)):
        result = subprocess.run(["debugfs", "-R", f"dump {prefix}{rel} {dst.name}", image],
                                cwd=dst.parent, capture_output=True, text=True, check=True)
        if dst.is_file() and dst.stat().st_size:
            return
    raise ValueError(f"Cannot extract {member}: {result.stderr.strip()}")


def extract(ota, target):
    if not ota.is_file():
        raise FileNotFoundError(ota)
    if target.exists() or target.is_symlink() or target.resolve().is_relative_to(ossi_inputs.HERE):
        raise ValueError("Choose a fresh private output directory outside the repository")
    extras = {d: h for d, (tag, _, h, _) in ossi_inputs.inputs().items() if tag in ("vendor", "device")}
    expected = {src: extras[d] for d, src in ossi_inputs.profile(extras).items()}
    with ota.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != OTA_SHA256:
            raise ValueError("Expected the exact signed A317r4 full OTA. SHA-256 mismatch.")
        print("Full OTA SHA-256 verified.", flush=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(target.parent).free < 2560 * MIB:
            raise ValueError("At least 2.5 GiB free space is required beside the output")
        with ZipFile(source) as archive, tempfile.TemporaryDirectory(dir=target.parent) as temp:
            work = Path(temp).resolve()
            with (work / "probe").open("xb") as probe:
                probe.truncate(16 * MIB)
                if os.fstat(probe.fileno()).st_blocks * 512 > MIB:
                    raise ValueError("A sparse-file capable Linux filesystem is required")
            root = work / "dump"
            root.mkdir(mode=0o700)
            boot = work / "boot.img"
            with archive.open("boot.img") as src, boot.open("xb") as dst:
                shutil.copyfileobj(src, dst, MIB)
            (root / "BOOT").mkdir()
            (root / "BOOT/dtb").write_bytes(ossi_inputs.boot_dtb(boot))
            boot.unlink()
            for part, blocks in PARTITIONS.items():
                ranges = transfer(archive.read(f"{part}.transfer.list"), blocks)
                image = work / f"{part}.img"
                with archive.open(f"{part}.new.dat.br") as src:
                    allocated = sparse_image(image, blocks, ranges, brotli(src))
                for member in expected:
                    if member.startswith(part.upper() + "/"):
                        dump_file(image, root, member)
                image.unlink()
                print(f"{part} extracted. Temporary image used {allocated / MIB:.1f} MiB.", flush=True)
            for member, digest in expected.items():
                data = ossi_inputs.read_member(root, None, member)
                if hashlib.sha256(ossi_inputs.source_bytes(member, data)).hexdigest() != digest:
                    raise ValueError(f"Unexpected conversion result for {member}")
            root.rename(target)
    print(f"Verified {len(expected)} inputs. Use the output directory with --mali --lineage.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ota", type=Path, help="Verified A317r4 full OTA ZIP")
    parser.add_argument("--output", type=Path, required=True, help="New private extraction directory")
    args = parser.parse_args()
    try:
        extract(args.ota, args.output)
    except (OSError, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as err:
        raise SystemExit(str(err))
