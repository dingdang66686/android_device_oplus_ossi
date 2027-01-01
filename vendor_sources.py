#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Inspect, acquire or verify only the four external PEYM00 build inputs."""
import argparse
from dataclasses import dataclass
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import ossi_inputs as oi

IMS = "mt6893-development/proprietary_vendor_oplus_mt6893-common/8fe449a1b6aad2b3c6db675c2131b590a7584cf3"
GPU = "exerprjkt/vendor_xiaomi_agate/db7fa5e41426e34ad4175aa0cf4845b928afa2bc"


@dataclass(frozen=True)
class Input:
    source: str
    local: str
    size: int
    sha1: str
    original: str = ""

    @property
    def url(self):
        return "https://raw.githubusercontent.com/" + self.source


FILES = {
    oi.IMS_APK: Input(IMS + "/proprietary/priv-app/ImsService/ImsService.apk",
                      "ImsService.apk", 4549548, "755cbe94aab80d1c5b98b13a047487d382bfa449"),
}
for rel, size, digest, original in (
    ("lib64/egl/mt6893/libGLES_mali.so", 53741297, "f8d60322fbeef907eaf670e346341001bb702fc0",
     "cbd71e841f6196eace7138c76fa8a3a950ef94bd"),
    ("lib64/hw/mt6893/vulkan.mali.so", 133416, "6a23d68e967b7584245b4b51e50bc342733fe8bb", ""),
    ("lib64/libgpud.so", 330168, "e63bf16aed3d6df02a907415ed45be23dd226e86", ""),
):
    FILES[oi.AGATE[rel]] = Input(GPU + "/proprietary/vendor/" + rel, "agate/" + rel,
                                 size, digest, original)


def pins():
    extras = {d: h for d, (t, _, h, _) in oi.inputs().items() if t in ("device", "vendor")}
    mapping = oi.profile(extras)
    selected = {m: (d, extras[d]) for d, m in mapping.items() if m in FILES}
    if set(selected) != {oi.IMS_APK, *oi.AGATE.values()} or len(selected) != len(FILES):
        raise ValueError("Review the external source set against mali-inputs.tsv")
    return selected


def listing():
    print("# Reference pins only. See docs/vendor.md for supplier trees and SHA-256 verification.")
    for member, item in FILES.items():
        if member == oi.IMS_APK:
            print("\n## IMS - from RMX2156_11_F.15")
        elif item.original:
            print("\n## Mali r49p1 - from lyriq via agate")
        path = item.source.split("/proprietary/")[1]
        print("|".join(filter(None, (path, item.original, item.sha1))))


def verify(root, selected):
    for member, item in FILES.items():
        path = root / item.local
        if path.resolve() != path or not path.is_file() or path.stat().st_size != item.size:
            raise ValueError(f"Missing, linked or wrong size: {path}")
        with path.open("rb") as data:
            if hashlib.file_digest(data, "sha256").hexdigest() != selected[member][1]:
                raise ValueError(f"SHA-256 mismatch: {path}")
        with path.open("rb") as data:
            if hashlib.file_digest(data, "sha1").hexdigest() != item.sha1:
                raise ValueError(f"Supplier SHA-1 mismatch: {path}")


def fetch(dest, selected):
    if any((p / ".git").exists() or p == oi.HERE for p in (dest, *dest.parents)):
        raise ValueError("Keep the private cache outside source repositories")
    if dest.exists() or dest.is_symlink():
        raise ValueError("Choose a new cache directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "inputs"
        for item in FILES.values():
            path = stage / item.local
            path.parent.mkdir(parents=True, exist_ok=True)
            print(f"Fetching {item.local}", flush=True)
            with urlopen(item.url, timeout=60) as response, path.open("xb") as out:
                remaining = item.size
                while block := response.read(min(remaining + 1, 1024 * 1024)):
                    remaining -= len(block)
                    if remaining < 0:
                        raise ValueError(f"Oversized download: {item.local}")
                    out.write(block)
        verify(stage, selected)
        stage.rename(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true", help="List upstream pins offline")
    action.add_argument("--plan", action="store_true", help="Show URLs, sizes and expected SHA-256 offline")
    action.add_argument("--verify", type=Path, help="Check an existing cache offline")
    action.add_argument("--fetch", type=Path, help="Fetch authorized files into a new private cache")
    args = parser.parse_args()
    selected = pins()
    if args.list:
        listing()
    elif args.plan:
        for member, item in FILES.items():
            print(f"{item.local}\t{item.size}\t{selected[member][1]}\t{item.url}")
    else:
        if args.fetch:
            fetch(args.fetch.parent.resolve() / args.fetch.name, selected)
        else:
            verify(args.verify.resolve(), selected)
        print("Verified four external inputs (SHA-256 and upstream pins)")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
