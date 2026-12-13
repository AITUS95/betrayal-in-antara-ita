#!/usr/bin/env python3
"""Decode / replace the 8-bit PCM audio track of a Sierra VMD (flags 0x1, slices)."""
import sys, struct, numpy as np
sys.path.insert(0, '/home/aitus/betrayal-in-antara-ita/strumenti')
from vmd import VMD, write

def info(v):
    freq, slc, cnt, fl = struct.unpack_from('<hhhH', v.data, 804); return freq, slc, cnt, fl

def slots(v):
    """list of (block, chunk, kind, nslices) in play order. kind: 'multi' (mask + data), 'one', 'empty'"""
    freq, slc, cnt, fl = info(v); out = []
    for bi, (r6, chunks) in enumerate(v.blocks):
        for ci, (rec, p) in enumerate(chunks):
            if rec[0] != 1: continue
            sub = rec[6]
            if sub == 2: out.append((bi, ci, 'multi', (len(p) - 4) // slc + bin(struct.unpack_from('<I', p, 0)[0]).count('1')))
            elif len(p): out.append((bi, ci, 'one', 1))
            else: out.append((bi, ci, 'empty', 1))
    return out

def decode(v):
    freq, slc, cnt, fl = info(v); pcm = []
    for bi, ci, kind, n in slots(v):
        rec, p = v.blocks[bi][1][ci]
        if kind == 'multi':
            mask = struct.unpack_from('<I', p, 0)[0]; q = 4
            for s in range(n):
                if mask >> s & 1: pcm.append(np.full(slc, 128, np.uint8))
                else: pcm.append(np.frombuffer(p[q:q + slc], np.uint8)); q += slc
        elif kind == 'one': pcm.append(np.frombuffer(p[:slc], np.uint8))
        else: pcm.append(np.full(slc, 128, np.uint8))
    a = (np.concatenate(pcm).astype(np.float32) - 128) / 128
    return a, freq

def replace(v, new, path):
    """new: float array (-1..1) same length as decode(); writes a new VMD with the audio replaced."""
    freq, slc, cnt, fl = info(v)
    u8 = np.clip(np.round(new * 128 + 128), 0, 255).astype(np.uint8).tobytes(); pos = 0
    blocks = [(r6, list(ch)) for r6, ch in v.blocks]
    for bi, ci, kind, n in slots(v):
        rec, p = blocks[bi][1][ci]; rec = bytearray(rec)
        if kind == 'multi':
            rec[6] = 2; p = struct.pack('<I', 0) + u8[pos:pos + n * slc]
        else:
            rec[6] = 1; p = u8[pos:pos + slc]
        pos += n * slc; blocks[bi][1][ci] = (bytes(rec), p)
    write(v, blocks, path)
