#!/usr/bin/env python3
"""Encode int16 mono PCM to a Sierra SOL resource (DPCM16, as in RESOURCE.AUD) and write audio36 patch files."""
import struct, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sol import TABLE
TAB = np.array(TABLE, np.int64)

def dpcm16(pcm):
    out = bytearray(len(pcm)); s = 0
    for i, x in enumerate(pcm.astype(np.int64)):
        d = int(x) - s
        if d >= 0: j = int(np.searchsorted(TAB, d)); cands = [j-1, j] ; sign = 0
        else: j = int(np.searchsorted(TAB, -d)); cands = [j-1, j]; sign = 1
        best = None
        for c in cands:
            if 0 <= c < 128:
                ns = s - TAB[c] if sign else s + TAB[c]
                ns = max(-32768, min(32767, ns))
                if best is None or abs(ns - x) < abs(best[1] - x): best = (c, ns)
        out[i] = best[0] | (0x80 if sign else 0); s = best[1]
    return bytes(out)

def sol(pcm, rate=22050):
    data = dpcm16(np.asarray(pcm, np.int16))
    hdr = bytes([0x0D, 0x0C]) + b'SOL\x00' + struct.pack('<HBI', rate, 0x0D, len(data)) + b'\x00'  # same layout as RESOURCE.AUD
    return hdr + data

def b36(n, w):
    s = ''
    for _ in range(w): c = n % 36; s = (chr(c + 48) if c < 10 else chr(c + 55)) + s; n //= 36
    return s

def patch_name(module, noun, verb, cond, seq):
    return '@' + b36(module, 3) + b36(noun, 2) + b36(verb, 2) + '.' + b36(cond, 2) + b36(seq, 1)
