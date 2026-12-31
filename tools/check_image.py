#!/usr/bin/env python3
"""Prueft ein RS353-Image vor dem Flashen. Exit 0 = alle Pruefungen bestanden.

Aufruf: check_image.py [--initramfs] <image>
"""
import lzma
import struct
import sys
import zlib

HDR = struct.Struct(">23sIBIIIIII")     # BOSS-Header, 52 Byte, big-endian
MAGIC = b"TELDAT ClosedEyeVisual\0"
CEV = bytes.fromhex("10000002000000004345560000000000")
ERASE = 0x20000
FIRMWARE_SIZE = 0x1F40000               # Partition "firmware"
KERNEL_LOAD = 0x80002000
RAM_END = 0x88000000                    # 128 MiB


def loader_address(code):
    """Link-Adresse des lzma-Loaders: haeufigster lui-Operand im Startcode."""
    hits = {}
    for (w,) in struct.iter_unpack(">I", code[:0x400]):
        if w >> 26 == 0x0F and 0x8000 <= w & 0xFFFF < 0x8800:
            hits[w & 0xFFFF] = hits.get(w & 0xFFFF, 0) + 1
    return max(hits, key=hits.get) << 16 if hits else None


def unpacked_kernel(blob):
    """Den in den Loader eingebetteten LZMA-Kernel finden und entpacken."""
    for props in (0x6D, 0x5D):
        pos = blob.find(bytes([props, 0, 0]))
        while pos >= 0:
            size = struct.unpack_from("<Q", blob, pos + 5)[0] if pos + 13 <= len(blob) else 0
            if 0x100000 < size < 0x8000000:
                try:
                    out = lzma.LZMADecompressor(lzma.FORMAT_ALONE).decompress(blob[pos:], size)
                    if len(out) == size:
                        return out
                except lzma.LZMAError:
                    pass
            pos = blob.find(bytes([props, 0, 0]), pos + 1)
    return None


def check(data, initramfs=False):
    """Liefert Liste (ok, text)."""
    res = []

    def add(ok, text):
        res.append((bool(ok), text))
        return ok

    if not add(len(data) > HDR.size, "Datei groesser als Header"):
        return res
    magic, _, itype, _, length, _, _, crc, _ = HDR.unpack_from(data)
    if not add(magic == MAGIC and itype == 0, "BOSS-Header: Magic und Typ"):
        return res
    end = HDR.size + length
    if not add(end <= len(data), "image_length %d passt in die Datei" % length):
        return res
    payload = data[HDR.size:end]
    add(zlib.crc32(payload) == crc, "CRC32 ueber image_length: %08x" % crc)
    add(len(data) <= FIRMWARE_SIZE, "Groesse %d <= %d" % (len(data), FIRMWARE_SIZE))
    add(end % ERASE == 0, "Kernel endet auf Erase-Block-Grenze (0x%x)" % end)
    add(payload[3] & 8 and payload[10:19] == b"boss.bin\0", 'gzip-Dateiname "boss.bin"')
    try:
        raw = zlib.decompressobj(31).decompress(payload)
    except zlib.error as e:
        add(False, "gzip entpackbar: %s" % e)
        return res
    add(raw[:16] == CEV, "CEV-Header")
    code = raw[16:]
    addr = loader_address(code)
    kernel = unpacked_kernel(code)
    if add(addr and kernel, "lzma-Loader und Kernel erkannt"):
        top = KERNEL_LOAD + len(kernel)
        add(top <= addr, "Kernel (%d Byte, Ende 0x%x) liegt unter Loader 0x%x"
            % (len(kernel), top, addr))
        add(addr + len(code) < RAM_END, "Loader samt Nutzlast liegt im RAM")
        add(b"bintec,rs353\0" in kernel, "Device-Tree bintec,rs353 enthalten")
    if initramfs:
        add(end == len(data), "Initramfs: ganze Datei vom BOSS-Header abgedeckt")
    else:
        add(data[end:end + 4] == b"hsqs", "SquashFS direkt hinter dem Kernel")
    return res


def main(argv):
    initramfs = "--initramfs" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) != 1:
        print(__doc__)
        return 2
    with open(paths[0], "rb") as f:
        res = check(f.read(), initramfs)
    for ok, text in res:
        print("%s %s" % ("OK    " if ok else "FEHLER", text))
    good = all(ok for ok, _ in res)
    print("ERGEBNIS: " + ("bestanden" if good else "NICHT FLASHEN"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
