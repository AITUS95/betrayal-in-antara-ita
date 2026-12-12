"""Rewrite cels of an SCI32 view as uncompressed data and save a patch file (N.v56)."""
import struct
HDR = bytes.fromhex('808400004001c800050006000001202020202020202020000000')  # 0x80,0x84 + 24-byte block copied from the game's own 7709.V56
def set_cel(d, ch, w, h, px):
    """d: bytearray of view; ch: cel header offset; px: bytes w*h (same size as original cel)."""
    ow, oh = struct.unpack_from('<HH', d, ch)
    assert (ow, oh) == (w, h) and len(px) == w * h
    off = len(d); d += bytes(px)
    d[ch + 9] = 0
    struct.pack_into('<III', d, ch + 24, off, 0, 0)
    return d
def save_patch(path, d):
    open(path, 'wb').write(HDR + bytes(d))
PIC_HDR = bytes.fromhex('81810000')  # as in the game's own 10000.P56
def pic_cel_offset(d, i=0):
    """header offset of cel i in a pic (header size u16 at 0, cels of 42 bytes)"""
    return struct.unpack_from('<H', d, 0)[0] + i * 42
def save_pic_patch(path, d):
    open(path, 'wb').write(PIC_HDR + bytes(d))
