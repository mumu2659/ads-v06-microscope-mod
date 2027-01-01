"""Run with python3 -I -B test_build.py. ADS_FACTORY enables the local build test."""
import os
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch as substitute

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bcl
import build

MARKER = b"\x9b"


def stream(body, size):
    return pack(">4sHHII", b"BCL1", 0, 9, size, len(body) + 1) + MARKER + body


class Codec(unittest.TestCase):
    def test_variable_lengths(self):
        for n in (0, 1, 127, 128, 16383, 16384, 0x6094e8):
            encoded = bcl.encode(n)
            self.assertEqual(bcl.number(encoded, 0), (n, len(encoded)))
        for encoded in (b"", b"\x80", b"\x81" * 6):
            with self.assertRaises(ValueError):
                bcl.number(encoded, 0)

    def test_escaped_marker_and_overlap(self):
        body = b"x" + MARKER + b"\0" + MARKER + b"\x06\x02"
        self.assertEqual(bcl.unpack(stream(body, 8), 8), (b"x" + MARKER) * 4)

    def test_declared_length_and_distance(self):
        for data in (b"", stream(b"X", 3), stream(b"abcd", 3),
                     stream(MARKER + b"\x03\x01", 3), stream(b"X" + MARKER + b"\x02\0", 3)):
            with self.assertRaises(ValueError):
                bcl.unpack(data, 3)

    def test_repack_with_changed_literals_and_matches(self):
        stock = stream(b"xxxx" + MARKER + b"\x04\x04", 8)
        new = b"abcdabcd"
        for plan in ("", "0 8 4:4:4"):
            data = bcl.repack(stock, new, plan)
            self.assertEqual(bcl.unpack(data, 8), new)
            self.assertEqual(bcl.checksum(data), 0)
        with self.assertRaisesRegex(ValueError, "does not match"):
            bcl.repack(stock, b"abcdwxyz", "")
        with self.assertRaisesRegex(ValueError, "odd checksum length"):
            bcl.repack(stock, b"abcdwxyz", "4 4")

    def test_layout_validation(self):
        for text in ("2 3\n4 2", "2 4 0:2:3", "0 4 3:2:1", "4 0", "5 2", "0 6 1:4:1 3:1:1"):
            with self.assertRaises(ValueError):
                list(bcl.layout(text, 6))
        with self.assertRaisesRegex(ValueError, "inside a match"):
            bcl.repack(stream(b"xxx" + MARKER + b"\x03\x03", 6), b"abcabc", "4 1")

    def test_plan(self):
        data = (build.patch.SRC / "layout.txt").read_bytes()
        bcl.identify(data, build.LAYOUT_SHA, "layout")
        self.assertEqual(len(list(bcl.layout(data.decode("ascii"), build.APP_SIZE))), 1860)


class Guards(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_truncated_and_unknown(self):
        path = self.root / "unknown.bin"
        path.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "4194304"):
            build.factory(path)
        with path.open("wb") as f:
            f.truncate(build.FLASH_SIZE)
        with self.assertRaisesRegex(ValueError, "loader"):
            build.factory(path)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            build.verify(bytes(build.PACKAGE_SIZE))

    def test_never_replace(self):
        for name in (build.TRIAL, "FWADS.BIN", "result", "image.bin"):
            with self.assertRaisesRegex(ValueError, "bcl1"):
                build.destination(self.root / name)
        original = self.root / "result.bcl1"
        original.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "already exists"):
            build.export(b"bad", original)
        self.assertEqual(original.read_bytes(), b"keep")
        link = self.root / "dangling.bcl1"
        link.symlink_to(self.root / "missing")
        with self.assertRaisesRegex(ValueError, "already exists"):
            build.destination(link)

    def test_failed_export_leaves_nothing(self):
        with self.assertRaises(ValueError):
            build.export(bytes(build.PACKAGE_SIZE), self.root / "failed.bcl1")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_root_names_and_symlinks(self):
        trial = self.root / build.TRIAL
        with self.assertRaisesRegex(ValueError, "exactly one"):
            build.check_root(self.root)
        trial.write_bytes(b"bad")
        for name in ("FWADS.BIN", "ldads.bin", "other.BiN", "._FW96655T.BIN"):
            other = self.root / name
            other.touch()
            with self.assertRaisesRegex(ValueError, "exactly one"):
                build.check_root(self.root)
            other.unlink()
        with self.assertRaisesRegex(ValueError, "3162880"):
            build.check_root(self.root)
        trial.unlink()
        trial.symlink_to(self.root / "missing")
        with self.assertRaisesRegex(ValueError, "symlinks"):
            build.check_root(self.root)


@unittest.skipUnless(os.environ.get("ADS_FACTORY"), "set ADS_FACTORY for factory integration tests")
class LocalFactory(unittest.TestCase):
    def setUp(self):
        self.path = Path(os.environ["ADS_FACTORY"])

    def test_reject_changed_regions(self):
        prefix = build.read_regular(self.path, build.FLASH_SIZE, 0x309000)
        for offset, reason in ((0, "loader"), (0x4010, "factory BCL1"),
                               (0x308232, "padding"), (0x308300, "padding")):
            edited = bytearray(prefix)
            edited[offset] ^= 1
            with substitute.object(build, "read_regular", return_value=bytes(edited)):
                with self.assertRaisesRegex(ValueError, reason):
                    build.factory(self.path)

    def test_build_and_tail_independence(self):
        stock, app = build.factory(self.path)
        result = build.build(stock, app)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Synthetic tail only. No device-specific data is copied.
            sample = root / "synthetic.img"
            prefix = build.read_regular(self.path, build.FLASH_SIZE, 0x309000)
            sample.write_bytes(prefix + b"\x55" * (build.FLASH_SIZE - len(prefix)))
            self.assertEqual(build.factory(sample), (stock, app))
            out = build.export(result, root / "local.bcl1")
            self.assertEqual(out.read_bytes(), result)
            out.rename(root / build.TRIAL)
            build.check_root(root)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                build.verify(result[:-1] + bytes([result[-1] ^ 1]))


if __name__ == "__main__":
    unittest.main()
