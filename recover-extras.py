#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct an optional private input directory for restore-inputs.py --mali --lineage.

Only read authorized local files. Each supplied source group must verify in
full. Without --lineage the result may be partial and lists missing inputs.
"""
import argparse
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

import ims_aidl
import ossi_inputs

HERE = ossi_inputs.HERE
HARDWARE = HERE.parent / "android_hardware_oplus_ossi"

# Left column is a path relative to the directory provided by the user.
HALS = {
    "composer/hwcomposer.mt6893.so": "VENDOR/lib64/hw/hwcomposer.mt6893.so",
    "a308/ossi-audio.so": "VENDOR/lib/hw/audio.primary.ossi.so",
    "a296-hal/ossi-scp.so": "VENDOR/lib64/egl/ossi-sensors.so",
    "board140/ossi-thermal": "VENDOR/bin/hw/android.hardware.thermal@2.0-service.mtk",
    "stock-vib/vibrator": "ODM/bin/hw/vendor.oplus.hardware.vibrator-service",
    "stock-vib/tfavib_platform.config": "ODM/etc/tfavib_platform.config",
}
AGATE = {
    "lib64/egl/mt6893/libGLES_mali.so": "VENDOR/lib64/egl/libGLES_mali.so",
    "lib64/hw/mt6893/vulkan.mali.so": "VENDOR/lib64/hw/vulkan.mali.so",
    "lib64/libgpud.so": "VENDOR/lib64/libgpud.so",
}
REGDB = {name: f"VENDOR/firmware/{name}" for name in ("regulatory.db", "regulatory.db.p7s")}
SHIM = "VENDOR/lib64/egl/libgpud_shim.so"


def config(name, data):
    # The caller verifies the exact source revision before these edits.
    if name == "occe_create.rc":
        lines = data.splitlines(keepends=True)
        header = b"".join(b"#" + lines[i][2:] for i in (1, 3))
        return (header
                + b"# A17 init parser only accepts '#' comments; the original C-style block comment\n"
                + b'# was rejected by host_init_verifier ("Invalid section keyword found").\n'
                + b"".join(lines[13:]))
    if name == "vendor.oplus.hardware.cryptoeng@1.0-service_FDE.rc":
        return data.replace(b"0770 system system\n", b"0770 system system encryption=None\n", 1)
    if name == "vendor.oplus.hardware.gameopt-service.rc":
        return data.replace(b"IGameOptHalService/default", b"IGameOptHalService default")
    if name == "manifest_sedsnfc_sn100t.xml":
        # The SIM instances belong to the separate single and dual SIM manifests.
        lines = data.splitlines(keepends=True)
        comment = b"""        <!-- SIM1/SIM2 are declared in manifest_dsds.xml / manifest_ss.xml.
             Declaring them again here makes VINTF fail to assemble the whole
             device manifest (Conflicting FqInstance), which makes
             hwservicemanager report "Device is missing device manifest".
             Keep only the embedded SE instance here. -->
"""
        return b"".join(lines[:27]) + comment + b"".join(lines[29:])
    if name == "android.hardware.keymaster@4.1-service.trustonic.rc":
        return data + b"    stdio_to_kmsg\n"
    raise ValueError(f"Unknown configuration file {name}")


def stock_files(root, tmp):
    src = tmp / "source.so"
    for rel, (member, digest) in ossi_inputs.stock_compat().items():
        data = ossi_inputs.read_member(root.resolve(), None, rel)
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected ColorOS revision for {rel}")
        name = Path(rel).name
        if name.endswith((".rc", ".xml")):
            yield member, config(name, data)
            continue
        src.write_bytes(data)
        if name == "libmtkutils.so":
            ril = HARDWARE / "device/rild_compat"
            out = tmp / name
            subprocess.run([sys.executable, "-B", ril / "patch_libmtkutils.py", src,
                            ril / "conflict_syms.txt", out], check=True)
            yield member, out.read_bytes()
        elif name == "libpowerhal.so":
            # A317r4 uses a no-op libpowerhal_Init on 64-bit PEYM00.
            # The exact stock ELF digest above fixes its file offset. Only
            # reconstruct the local input. Check the final digest in add().
            entry = 0x2EBE0
            stub = bytes.fromhex("00008052 c0035fd6")  # AArch64 mov w0, #0 and ret
            yield member, data[:entry] + stub + data[entry + len(stub):]
        elif name == "libbase.so":
            subprocess.run(["patchelf", "--set-soname", "libbase_compat.so", src], check=True)
            yield member, src.read_bytes()
        elif name == "libsf_cpupolicy.so":
            # Preserve the historical ELF layout. The final DT_NEEDED omits the shim.
            for action in ("--add-needed", "--remove-needed"):
                subprocess.run(["patchelf", action, "libprocessgroup_compat.so", src], check=True)
            yield member, src.read_bytes()
        else:
            raise ValueError(f"Unknown compatibility library {name}")


def generate(args, tmp):
    if args.ims_apk:
        apk = args.ims_apk
        yield ossi_inputs.IMS_APK, ossi_inputs.read_member(apk.parent.resolve(), None, apk.name)
    if args.dtb:
        # The kernel repository generates exactly the same MTK header plus FDT.
        yield "BOOT/dtb", ossi_inputs.read_member(args.dtb.parent.resolve(), None, args.dtb.name)
    if args.stock:
        yield from stock_files(args.stock, tmp)
        if args.r8:
            framework = ossi_inputs.read_member(args.stock.resolve(), None, ims_aidl.FRAMEWORK)
            yield ims_aidl.MEMBER, ims_aidl.rebuild(framework, args.r8, tmp)
    for root, group in ((args.regdb, REGDB), (args.hal_build, HALS), (args.agate_vendor, AGATE)):
        if root:
            for rel, member in group.items():
                yield member, ossi_inputs.read_member(root.resolve(), None, rel)
    if args.shim_from:
        out = tmp / "libgpud_shim.so"
        tool = HARDWARE / "scripts/ossi-ack/graphics/build-gpud-shim.sh"
        subprocess.run(["bash", tool, args.shim_from, HERE / "inputs.tsv", out], check=True)
        yield SHIM, out.read_bytes()


def recover(args):
    target = args.output
    if target.exists() or target.is_symlink():
        raise ValueError("Choose a new private output directory")
    if any(target.resolve().is_relative_to(repo.resolve()) for repo in (HERE, HARDWARE)):
        raise ValueError("Keep generated files outside the source repositories")
    extras = {d: h for d, (t, _, h, _) in ossi_inputs.inputs().items() if t in ("device", "vendor")}
    todo = {src: extras[d] for d, src in ossi_inputs.profile(extras).items()}
    total = len(todo)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as stage:
        tmp = Path(stage)
        root = tmp / "dump"
        root.mkdir(mode=0o700)

        def add(member, data):
            expected = todo.get(member)
            if member == ossi_inputs.IMS_APK and args.ims_apk:
                if sha256(data).hexdigest() != expected:
                    raise ValueError("Expected the pinned MT6893 ImsService.apk for --ims-apk")
            elif not expected or sha256(ossi_inputs.source_bytes(member, data)).hexdigest() != expected:
                raise ValueError(f"Unexpected or duplicate input for {member}")
            path = root / member
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
            del todo[member]

        for member, data in generate(args, tmp):
            add(member, data)
        print(f"Verified {total - len(todo)} of {total} inputs from alternative sources.")
        if args.lineage:
            # Keep installed IMS archives and BOOT/dtb in the normal extract format.
            src = args.lineage.resolve()
            with (ZipFile(src) if src.is_file() else nullcontext()) as archive:
                for member in sorted(todo):
                    add(member, ossi_inputs.read_member(src, archive, member))
        root.rename(target)
    if todo:
        print("Partial directory. Remaining A317r4 inputs:")
        print(*sorted(todo), sep="\n")
    else:
        print(f"All {total} inputs verified. Pass this directory to restore-inputs.py --mali --lineage.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True, help="New private directory")
    p.add_argument("--ims-apk", type=Path, help="Pinned MT6893 SDK 31 ImsService.apk before platform signing")
    p.add_argument("--dtb", type=Path, help="MTK table generated by the kernel board/assemble.py script")
    p.add_argument("--stock", type=Path, help="ColorOS dump with the files listed in stock-compat.tsv")
    p.add_argument("--r8", type=Path, help="Matching prebuilts/r8/r8.jar to rebuild IMS AIDL with --stock")
    p.add_argument("--regdb", type=Path, help="Lineage external/wireless-regdb")
    p.add_argument("--hal-build", type=Path, help="Workspace tmp/ossi-ack after rebuilding the board HALs")
    p.add_argument("--agate-vendor", type=Path, help="Private r49p1 vendor directory with mt6893 subdirectories")
    p.add_argument("--shim-from", type=Path, help="LineageOS top with matching Android build intermediates")
    p.add_argument("--lineage", type=Path, help="Fill all remaining files from a dump or target-files ZIP")
    args = p.parse_args()
    if args.r8 and not args.stock:
        p.error("--r8 requires --stock")
    if not any((args.ims_apk, args.dtb, args.stock, args.regdb, args.hal_build, args.agate_vendor, args.shim_from)):
        p.error("Choose at least one alternative source group")
    try:
        recover(args)
    except (OSError, ValueError, KeyError, BadZipFile, subprocess.SubprocessError) as err:
        raise SystemExit(str(err))
