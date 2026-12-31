# SPDX-License-Identifier: Apache-2.0
"""Pinned private input list and conversions for PEYM00."""
from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import unpack_from
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
DTB_HASH = "b2c867a5846a66ca4356b6f094ca9078866d88329a2cbec0a4b32519d8adefee"


def inputs():
    rows = {}
    counts = Counter()
    for row in (HERE / "inputs.tsv").read_text().splitlines():
        dest, tag, source, digest, mode = row.split("\t")
        kind = tag.split(":")[0]
        if dest in rows or not dest.startswith(("device/oplus/ossi/", "vendor/oplus/ossi/")):
            raise ValueError(f"Unexpected destination: {dest}")
        for rel in (dest, source):
            if Path(rel).is_absolute() or ".." in rel.split("/") or str(Path(rel)) != rel:
                raise ValueError(f"Unsafe path: {rel}")
        if tag != kind and not (kind == "elf" and re.fullmatch("elf:[^:]+:[a-f0-9]{64}", tag)):
            raise ValueError(f"Unexpected tag for {dest}")
        if kind == "elf" and tag == kind:
            raise ValueError(f"Missing ELF fixup for {dest}")
        if kind in ("device", "vendor") and source != dest:
            raise ValueError(f"Review supplement path: {source}")
        if kind in ("stock", "elf") and not source.startswith(("system/", "system_ext/", "vendor/", "odm/")):
            raise ValueError(f"Unexpected partition: {source}")
        if not re.fullmatch("[a-f0-9]{64}", digest) or mode not in ("0o644", "0o755", "0o777"):
            raise ValueError(f"Unexpected hash or mode: {dest}")
        rows[dest] = tag, source, digest, int(mode, 8) & 0o755
        counts[kind] += 1
    if counts != {"stock": 6101, "elf": 20, "device": 36, "vendor": 12}:
        raise ValueError(f"Review inputs.tsv and extraction profile: {counts}")
    return rows


def profile(extras):
    rows = {}
    for line in (HERE / "mali-inputs.tsv").read_text().splitlines():
        dest, kind, src = line.split("\t")
        if dest in rows or dest not in extras:
            raise ValueError(f"Unexpected Mali destination: {dest}")
        if kind == "exclude":
            if src not in {"legacy", "panfrost", "overridden"}:
                raise ValueError(f"Unknown exclusion: {src}")
        elif (not src.startswith(("VENDOR/", "SYSTEM/", "ODM/")) and src != "BOOT/dtb"
              or ".." in src.split("/") or str(Path(src)) != src):
            raise ValueError(f"Unexpected source path: {src}")
        rows[dest] = kind, src
    counts = Counter(kind for kind, src in rows.values())
    if rows.keys() != extras.keys() or counts != {"copy": 25, "convert": 3, "exclude": 20}:
        raise ValueError(f"Review the Mali input list against inputs.tsv: {counts}")
    return {dest: src for dest, (kind, src) in rows.items() if kind != "exclude"}


def stock_compat():
    """Raw ColorOS inputs used to generate extra Mali-profile files."""
    rows = {}
    for line in (HERE / "stock-compat.tsv").read_text().splitlines():
        src, member, digest = line.split("\t")
        if (src in rows or not src.startswith(("vendor/", "system/", "odm/"))
                or ".." in src.split("/") or str(Path(src)) != src
                or not re.fullmatch("[a-f0-9]{64}", digest)):
            raise ValueError(f"Unexpected ColorOS input: {src}")
        rows[src] = member, digest
    if len(rows) != 10:
        raise ValueError("Review stock-compat.tsv")
    return rows


def boot_dtb(path):
    # Legacy Android header v2. Skip the page-aligned kernel and ramdisks.
    with path.open("rb") as f:
        header = f.read(1660)
        if len(header) < 1660 or header[:8] != b"ANDROID!" or unpack_from("<II", header, 36) != (2048, 2):
            raise ValueError(f"Expected PEYM00 boot or recovery header v2 in {path}")
        offset = 2048
        for field in (8, 16, 24, 1632):
            size = unpack_from("<I", header, field)[0]
            offset += (size + 2047) & ~2047
        length = unpack_from("<I", header, 1648)[0]
        if not 64 < length <= 1024 * 1024:
            raise ValueError("Invalid MediaTek DTB table length")
        f.seek(offset)
        return f.read(length)


def read_member(root, archive, member):
    limit = 64 << 20
    if archive:
        if archive.getinfo(member).file_size > limit:
            raise ValueError(f"Archive entry too large: {member}")
        return archive.read(member)
    partition, sep, rel = member.partition("/")
    for name in dict.fromkeys((member, f"{partition.lower()}{sep}{rel}")):
        path = root / name
        if path.is_file() and path.resolve() == path:
            if path.stat().st_size > limit:
                raise ValueError(f"File too large: {path}")
            return path.read_bytes()
    if member == "BOOT/dtb":
        for name in ("boot.img", "recovery.img"):
            path = root / name
            if path.is_file() and path.resolve() == path:
                return boot_dtb(path)
        raise ValueError("Provide BOOT/dtb, boot.img or recovery.img alongside the extracted partitions")
    raise FileNotFoundError(root / partition.lower() / rel)


def source_bytes(member, data):
    if member == "BOOT/dtb":
        if sha256(data).hexdigest() != DTB_HASH:
            raise ValueError("Unexpected PEYM00 DTB table, check your Lineage images")
        return subprocess.check_output(["dtc", "-q", "-I", "dtb", "-O", "dts"],
                                       input=data[64:], stderr=subprocess.DEVNULL)
    if member == "SYSTEM/priv-app/ImsService/ImsService.apk":
        return subprocess.check_output(["java", HERE / "tools/RepackIms.java"], input=data)
    if member == "SYSTEM/framework/oplus-ims-aidl.jar":
        # Reproduce the original unsigned single-dex input, before Android's jar packaging.
        buf = BytesIO()
        with ZipFile(BytesIO(data)) as src, ZipFile(buf, "w") as dst:
            info = ZipInfo("classes.dex", (2026, 10, 6, 1, 0, 12))
            if src.getinfo(info.filename).file_size > 65536:
                raise ValueError("Unexpected IMS AIDL dex size")
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            dst.writestr(info, src.read(info.filename), compress_type=ZIP_DEFLATED)
        return buf.getvalue()
    return data


def collect(root, tmp, mapping, extras):
    if not root.exists():
        raise FileNotFoundError(root)
    with (ZipFile(root) if root.is_file() else nullcontext()) as archive:
        for dest, member in mapping.items():
            data = source_bytes(member, read_member(root, archive, member))
            if sha256(data).hexdigest() != extras[dest]:
                raise ValueError(f"Unexpected {member} or conversion result for {dest}")
            out = tmp / dest
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
