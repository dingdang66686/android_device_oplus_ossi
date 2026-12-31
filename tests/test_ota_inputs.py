# SPDX-License-Identifier: Apache-2.0
"""Full OTA helper unit tests with synthetic bytes only."""
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
ota = runpy.run_path(HERE / "extract-ota.py")
BLOCK = ota["BLOCK"]


class OtaInputs(unittest.TestCase):
    def test_full_transfer(self):
        header = b"4\n4\n0\n0\n"
        spans = ota["transfer"](header + b"erase 2,1,3\nnew 4,4,6,0,1\nzero 2,3,4\n", 6)
        self.assertEqual(spans, [(4, 6), (0, 1)])
        payload = b"a" * (2 * BLOCK) + b"b" * BLOCK
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "sample"
            ota["sparse_image"](image, 6, spans, [payload[:42], payload[42:]])
            self.assertEqual(image.read_bytes(), b"b" * BLOCK + bytes(3 * BLOCK) + b"a" * (2 * BLOCK))

    def test_reject_partial_or_overlapping_transfers(self):
        for body in (
            b"new 2,1,4", b"new 2,0,4\nzero 2,3,4", b"new 2,0,5",
            b"move 2,0,4", b"new 3,0,4", b"new 2,-1,4", b"new 2,0,3\nerase 2,3,4",
        ):
            self.assertRaises(ValueError, ota["transfer"], b"4\n4\n0\n0\n" + body, 4)
        self.assertRaises(ValueError, ota["transfer"], b"4\n4\n1\n1\nnew 2,0,4", 4)

    def test_stream_lengths(self):
        with tempfile.TemporaryDirectory() as tmp:
            for count in (0, BLOCK - 1, BLOCK + 1):
                path = Path(tmp) / str(count)
                self.assertRaises(ValueError, ota["sparse_image"], path, 1, [(0, 1)], [bytes(count)])

    def test_brotli_stream(self):
        compressed = bytes.fromhex("8f048048656c6c6f206f73736903")
        decode = lambda data: b"".join(ota["brotli"](io.BytesIO(data)))
        self.assertEqual(decode(compressed), b"Hello ossi")
        self.assertRaises(ValueError, decode, compressed[:-1])
        self.assertRaises(ValueError, decode, compressed + b"extra")

    def test_reject_before_opening_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "unknown.zip"
            source.write_bytes(b"unverified")
            dest = Path(tmp) / "absent" / "dump"
            self.assertRaisesRegex(ValueError, "SHA-256", ota["extract"], source, dest)
            self.assertFalse(dest.parent.exists())
            self.assertRaisesRegex(ValueError, "fresh", ota["extract"], source, source)
            self.assertRaisesRegex(ValueError, "fresh", ota["extract"], source, HERE / "dump")


if __name__ == "__main__":
    unittest.main()
