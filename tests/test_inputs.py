# SPDX-License-Identifier: Apache-2.0
"""Offline extraction tests. No vendor data, connected device or Android build required."""
import hashlib
import io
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
        self.assertEqual(len(rows), 6169)
        self.assertEqual(len(rows) - len(extras) + len(ossi_inputs.profile(extras)), 6149)
        self.assertEqual(len(extract["sources"]("stock")), 6080)
        self.assertEqual(len(extract["sources"]("stock", with_hal=True)), 6081)
        self.assertEqual(len(extract["sources"]("lineage")), 27)
        self.assertRegex((HERE / "vendor-revision").read_text().strip(), r"^[a-f0-9]{40}$")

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
