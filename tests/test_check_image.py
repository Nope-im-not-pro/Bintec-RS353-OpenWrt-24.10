"""Host-Tests fuer tools/check_image.py mit synthetischen Images."""
import gzip
import io
import lzma
import os
import struct
import sys
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import check_image as ci  # noqa: E402


def image(loader=0x82000000, kernel_size=11_000_000, name="boss.bin", cover_rootfs=False):
    kernel = b"bintec,rs353\0".ljust(kernel_size, b"\0")
    filt = [{"id": lzma.FILTER_LZMA1, "dict_size": 1 << 16, "lc": 1, "lp": 2, "pb": 2}]
    packed = bytearray(lzma.compress(kernel, lzma.FORMAT_ALONE, filters=filt))
    packed[5:13] = struct.pack("<Q", kernel_size)
    code = struct.pack(">I", 0x3C080000 | loader >> 16) * 4 + bytes(0x400) + bytes(packed)
    buf = io.BytesIO()
    with gzip.GzipFile(name, "wb", fileobj=buf, mtime=0) as g:
        g.write(ci.CEV + code)
    body = buf.getvalue()
    body += bytes(-(len(body) + 52) % ci.ERASE)
    rootfs = b"hsqs".ljust(ci.ERASE, b"\xff")
    covered = body + rootfs if cover_rootfs else body
    hdr = ci.HDR.pack(ci.MAGIC, 0x2A0000, 0, 0, len(covered), 0xFA0524, 0, zlib.crc32(covered), 0)
    return hdr + body + rootfs


class CheckImage(unittest.TestCase):
    def failed(self, data, **kw):
        return [t for ok, t in ci.check(data, **kw) if not ok]

    def test_good(self):
        self.assertEqual(self.failed(image()), [])

    def test_old_kit_loader_overlap(self):
        """Fehler des alten Kits: Loader 0x80a00000, Kernel > 10477568 Byte."""
        bad = self.failed(image(loader=0x80A00000))
        self.assertEqual(len(bad), 1)
        self.assertIn("unter Loader", bad[0])

    def test_old_kit_crc_covers_rootfs(self):
        self.assertTrue(self.failed(image(cover_rootfs=True)))

    def test_bitflip(self):
        data = bytearray(image())
        data[2000] ^= 1
        self.assertTrue(any("CRC32" in t for t in self.failed(bytes(data))))

    def test_gzip_name(self):
        self.assertTrue(any("boss.bin" in t for t in self.failed(image(name="x.bin"))))

    def test_factory_is_no_initramfs(self):
        self.assertTrue(any("Initramfs" in t for t in self.failed(image(), initramfs=True)))


if __name__ == "__main__":
    unittest.main()
