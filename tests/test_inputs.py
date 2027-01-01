# SPDX-License-Identifier: Apache-2.0
"""Offline extraction tests. No vendor data, connected device or Android build required."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import ossi_inputs

extract = runpy.run_path(HERE / "extract-files.py")
restore = runpy.run_path(HERE / "restore-inputs.py")
recover = runpy.run_path(HERE / "recover-extras.py")
rules = runpy.run_path(HERE / "setup-makefiles.py")


def archive(names):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as tar:
        for name in names:
            entry = tarfile.TarInfo(name)
            entry.size = 3
            tar.addfile(entry, io.BytesIO(b"abc"))
    data.seek(0)
    return data


class Inputs(unittest.TestCase):
    def test_lists(self):
        rows = ossi_inputs.inputs()
        extras = {d: h for d, (tag, _, h, _) in rows.items() if tag in ("device", "vendor")}
        self.assertEqual(len(rows), 6145)
        self.assertEqual(len(rows) - len(extras) + len(ossi_inputs.profile(extras)), 6125)
        self.assertEqual(len(extract["sources"]("stock")), 6065)
        self.assertEqual(len(extract["sources"]("stock", with_hal=True)), 6066)
        self.assertEqual(len(extract["sources"]("lineage")), 18)
        self.assertRegex((HERE / "vendor-revision").read_text().strip(), r"^[a-f0-9]{40}$")

    def test_fresh_recipe(self):
        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.run") as run:
            work = Path(tmp).resolve()
            top = work / "los/lineage-24"
            args = [str(top), "--stock", "stock", "--ims-apk", "service", "--agate-vendor", "agate"]
            extract["install"](args + ["--dry-run"])
            calls = [c.args[0] for c in run.call_args_list]
            self.assertEqual([Path(c[1]).name for c in calls], [
                "setup-makefiles.py", "prepare-board.py", "assemble.py",
                "recover-extras.py", "restore-inputs.py"])
            self.assertEqual(calls[1][1], work / "scripts/ossi-ack/prepare-board.py")
            self.assertEqual(calls[2][-1], calls[3][calls[3].index("--dtb") + 1])
            self.assertIn(top / "prebuilts/r8/r8.jar", calls[3])
            self.assertIn(top / "external/wireless-regdb", calls[3])
            self.assertEqual(calls[3][3], calls[4][calls[4].index("--lineage") + 1])
            self.assertTrue(all("--dry-run" in calls[i] for i in (0, 1, 4)))
            run.reset_mock()
            extract["install"](args)
            calls = [c.args[0] for c in run.call_args_list]
            self.assertEqual(calls[-2:], [calls[0][:-1], calls[1][:-1]])
            self.assertFalse(top.exists())

    def test_check_sources_never_builds(self):
        with patch("subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "Missing or linked"):
                extract["install"](["unused", "--stock", "/missing-ossi-stock",
                                    "--ims-apk", "ims", "--agate-vendor", "agate", "--check-sources"])
            run.assert_not_called()

    def test_roomservice(self):
        deps = json.loads((HERE / "lineage.dependencies").read_text())
        self.assertEqual([(d["repository"], d["target_path"], d["branch"]) for d in deps],
                         [("android_hardware_oplus", "hardware/oplus", "lineage-21")])

    def test_vendor_metadata(self):
        data = {"Android.bp": b"example", "Android.mk": b"make"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "vendor/oplus/ossi"
            rules["install"](root, data, True)
            self.assertFalse(dest.exists())
            rules["install"](root, data, False)
            rules["install"](root, data, False)
            (dest / "Android.bp").unlink()
            (dest / "Android.mk").write_bytes(b"local edits")
            self.assertRaisesRegex(ValueError, "Conflicting", rules["install"], root, data, False)
            self.assertFalse((dest / "Android.bp").exists())
            self.assertEqual((dest / "Android.mk").read_bytes(), b"local edits")

    def test_blob_policy(self):
        for name in ("ODM/a.lic", "libmegface_rt_bokeh.so", "libmgbeautyX.so",
                     "libstblur_api.so", "libstfd_mobile_api.so", "libFDClite.so"):
            self.assertTrue(ossi_inputs.blob_policy.excluded(name))
        for name in ("LICENSE.txt", "libstagefright.so", "libcamera_core_hwi.so"):
            self.assertFalse(ossi_inputs.blob_policy.excluded(name))

    def test_stock_list(self):
        expected = extract["proprietary_list"](extract["sources"]("stock", True, True))
        self.assertEqual((HERE / "proprietary-files.txt").read_text(), expected)

    def test_extra_sources(self):
        files = extract["sources"]("stock", with_hal=True, with_compat=True)
        self.assertEqual(len(files), 6076)
        ims = recover["ims_aidl"]
        self.assertEqual(files[ims.FRAMEWORK], ims.STOCK)
        self.assertRaises(ValueError, ims.rebuild, b"wrong version", Path("missing"))
        self.assertRaises(ValueError, ims.canonical_dex, b"unknown dex")
        candidates = {"BOOT/dtb", ims.MEMBER, ossi_inputs.IMS_APK}
        candidates.update(ossi_inputs.AGATE.values())
        candidates.update(recover["REGDB"].values())
        for src, (member, digest) in ossi_inputs.stock_compat().items():
            self.assertEqual(files[src], digest)
            candidates.add(member)
        extras = {d: h for d, (tag, _, h, _) in ossi_inputs.inputs().items() if tag in ("device", "vendor")}
        self.assertEqual(len(candidates), 19)
        self.assertEqual(set(ossi_inputs.profile(extras).values()), candidates)
        self.assertFalse(any(dest.endswith("/libtinyxml2.so") for dest in extras))

    def test_ims_inputs(self):
        data = b"input apk"
        digest = hashlib.sha256(data).hexdigest()
        with patch("subprocess.check_output", return_value=data) as repack:
            self.assertEqual(ossi_inputs.source_bytes(ossi_inputs.IMS_APK, data, digest), data)
            repack.assert_not_called()
            self.assertEqual(ossi_inputs.source_bytes(ossi_inputs.IMS_APK, b"installed apk", digest), data)
            repack.assert_called_once()

    def test_extra_source_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "dump"
            args = argparse.Namespace(output=out, ims_apk=None, dtb=None, stock=None, regdb=root,
                                      agate_vendor=None, lineage=None)
            (root / "regulatory.db").write_bytes(b"invalid")
            self.assertRaisesRegex(ValueError, "Unexpected or duplicate", recover["recover"], args)
            self.assertFalse(out.exists())
            (root / "regulatory.db").unlink()
            (root / "regulatory.db").symlink_to(root / "other")
            (root / "other").write_bytes(b"invalid")
            self.assertRaises(FileNotFoundError, recover["recover"], args)
            self.assertFalse(out.exists())
            args.ims_apk = root / "other"
            with patch("subprocess.check_output") as repack:
                self.assertRaisesRegex(ValueError, "pinned MT6893", recover["recover"], args)
                repack.assert_not_called()
            self.assertFalse(out.exists())
            args.ims_apk = None
            args.dtb = root / "other"
            self.assertRaisesRegex(ValueError, "DTB table", recover["recover"], args)
            self.assertFalse(out.exists())
            out.mkdir()
            self.assertRaisesRegex(ValueError, "new private", recover["recover"], args)
            args.output = HERE / "private-dump"
            self.assertRaisesRegex(ValueError, "outside", recover["recover"], args)

    def test_no_private_paths_tracked(self):
        # A source archive need not have a .git directory.
        if not (HERE / ".git").exists():
            self.skipTest("Requires the device Git checkout")
        files = {d.removeprefix("device/oplus/ossi/") for d in ossi_inputs.inputs() if d.startswith("device/")}
        ignored = subprocess.check_output(["git", "-C", HERE, "check-ignore", "--stdin"],
                                          input="\n".join(sorted(files)) + "\n", text=True)
        self.assertEqual(set(ignored.splitlines()), files)

    def test_unexpected_paths(self):
        sample = "vendor/oplus/ossi/../oops\tstock\tvendor/test\t" + "0" * 64 + "\t0o644\n"
        with patch.object(Path, "read_text", return_value=sample):
            self.assertRaisesRegex(ValueError, "Unsafe path", ossi_inputs.inputs)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "alias").symlink_to(root.parent)
            self.assertRaises(ValueError, restore["child"], root, "alias/out")

    def test_archive_allowlist(self):
        src = "system/lib/libfake.so"
        files = {src: hashlib.sha256(b"abc").hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            extract["receive"](archive([src]), files, root)
            self.assertEqual((root / src).read_bytes(), b"abc")
            for names in ([], ["../escape"], ["vendor/unexpected"], [src, src]):
                self.assertRaises(ValueError, extract["receive"], archive(names), files,
                                  root / str(len(names)))
            self.assertRaises(ValueError, extract["receive"], archive([src]), {src: "0" * 64},
                              root / "wrong")

    def test_boot_header_v2(self):
        image = bytearray(2048 * 6)
        image[:8] = b"ANDROID!"
        for offset, size in ((8, 2050), (16, 1), (24, 0), (36, 2048), (40, 2), (1632, 2), (1648, 256)):
            struct.pack_into("<I", image, offset, size)
        image[2048 * 5:2048 * 5 + 256] = b"d" * 256
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "recovery.img"
            path.write_bytes(image)
            table = ossi_inputs.read_member(path.parent, None, "BOOT/dtb")
            self.assertEqual(table, b"d" * 256)
            self.assertRaisesRegex(ValueError, "DTB", ossi_inputs.source_bytes, "BOOT/dtb", table)
            path.write_bytes(b"oops")
            self.assertRaisesRegex(ValueError, "header", ossi_inputs.boot_dtb, path)

    def test_profile_restrictions(self):
        for args in [
            ["--mali", "--vendor-repo", "."],
            ["--mali", "--stock", ".", "--supplement", "."],
            ["--stock", ".", "--lineage", "."],
            ["--verify", "--stock", "."],
            ["--verify", "--dry-run"],
        ]:
            cmd = [sys.executable, "-B", HERE / "restore-inputs.py", ".", *args]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
