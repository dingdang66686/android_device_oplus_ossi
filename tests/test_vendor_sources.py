# SPDX-License-Identifier: Apache-2.0
"""Offline tests. No vendor files required."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import vendor_sources as vs


class Sources(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(vs.pins()), 4)
        for item in vs.FILES.values():
            self.assertRegex(item.url, r"^https://raw\.githubusercontent\.com/[^/]+/[^/]+/[a-f0-9]{40}/")
            self.assertFalse(Path(item.local).is_absolute() or ".." in Path(item.local).parts)
        listing = subprocess.check_output([sys.executable, HERE / "vendor_sources.py", "--list"], text=True)
        self.assertEqual(listing, (HERE / "proprietary-files-extra.txt").read_text())

    def test_cache(self):
        item = vs.Input("pinned", "agate/lib", 3, hashlib.sha1(b"abc").hexdigest())
        selected = {"test": ("lib", hashlib.sha256(b"abc").hexdigest())}
        with tempfile.TemporaryDirectory() as tmp, patch.object(vs, "FILES", {"test": item}), \
                patch.object(vs, "urlopen") as download, patch("builtins.print"):
            dest = Path(tmp).resolve() / "cache"
            for content in (b"a", b"aaa", b"abcd"):
                download.return_value = io.BytesIO(content)
                self.assertRaises(ValueError, vs.fetch, dest, selected)
                self.assertFalse(dest.exists())
            download.return_value = io.BytesIO(b"abc")
            vs.fetch(dest, selected)
            self.assertEqual((dest / item.local).read_bytes(), b"abc")
            self.assertRaises(ValueError, vs.fetch, dest, selected)
            (dest / item.local).rename(dest / "unexpected")
            (dest / item.local).symlink_to(dest / "unexpected")
            self.assertRaises(ValueError, vs.verify, dest, selected)
            self.assertRaises(ValueError, vs.fetch, HERE / "cache", selected)
            self.assertEqual(download.call_count, 4)

    def test_mali_still_requires_private_pin(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, OSSI_GPU="mali"):
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(["git", "-C", tmp, "-c", "user.name=test", "-c", "user.email=test@example.org",
                            "commit", "--allow-empty", "-qm", "wrong revision"], check=True)
            proc = subprocess.run([sys.executable, HERE / "restore-inputs.py", tmp,
                                   "--mali", "--vendor-repo", tmp, "--dry-run"],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Expected proprietary_vendor_oplus_ossi", proc.stderr)
