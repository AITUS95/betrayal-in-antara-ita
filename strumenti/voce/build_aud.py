#!/usr/bin/env python3
"""Build ITA/RESOURCE.AUD (all speech, Italian where available) + ITA/<module>.map patches.
Usage: build_aud.py OUTDIR [module ...]"""
import sys, os, struct, json, glob, soundfile as sf
ARGV = sys.argv[:]
sys.path.insert(0, os.path.dirname(__file__))
from audmap import read_map, load
from solenc import sol
out = ARGV[1]; only = set(int(x) for x in ARGV[2:])
os.makedirs(out, exist_ok=True)
# collect map entries per module (union over discs), keep original order of first disc that has it
mods = {}; src = {}
for disc in (1, 2, 3):
    D = f'discs/disc{disc}'; res = read_map(f'{D}/RESMAP.00{disc}'); vol = open(f'{D}/RESSCI.00{disc}', 'rb').read()
    for (t, n) in sorted(res):
        if t != 16 or n == 65535 or (only and n not in only): continue
        d = load(16, n, res, vol); off = struct.unpack_from('<I', d, 0)[0]; i = 4; ents = []
        while d[i:i + 4] != b'\xff\xff\xff\xff':
            no, ve, co, se = d[i:i + 4]; off += d[i + 4] | d[i + 5] << 8 | d[i + 6] << 16; i += 7
            ents.append((no, ve, co, se)); src.setdefault((n, no, ve, co, se), (disc, off))
        lst = mods.setdefault(n, [])
        for e in ents:
            if e not in lst: lst.append(e)
def orig_bytes(disc, off):
    f = open(f'discs/disc{disc}/RESOURCE.AUD', 'rb'); f.seek(off); h = f.read(16)
    if h[2:5] == b'SOL': n = h[1] + 2 + struct.unpack_from('<I', h, 9)[0]
    else: n = struct.unpack_from('<I', h, 4)[0] + 8
    f.seek(off); return f.read(n)
aud = open(f'{out}/RESOURCE.AUD', 'wb'); stats = [0, 0]
for n in sorted(mods):
    m = bytearray(); base = aud.tell(); m += struct.pack('<I', base); prev = base
    for (no, ve, co, se) in mods[n]:
        k = f'{n}:{no}:{ve}:{co}:{se & 0x3f}'; wav = f"audio/it/{k.replace(':', '_')}.wav"
        if os.path.exists(wav):
            a, r = sf.read(wav, dtype='int16'); data = sol(a, r); stats[0] += 1
        else:
            data = orig_bytes(*src[(n, no, ve, co, se)]); stats[1] += 1
        pos = aud.tell(); delta = pos - prev; prev = pos
        assert delta < 1 << 24
        m += bytes([no, ve, co, se]) + bytes([delta & 255, delta >> 8 & 255, delta >> 16])
        aud.write(data)
        if aud.tell() & 1: aud.write(b'\0')
    m += b'\xff\xff\xff\xff'
    open(f'{out}/{n}.map', 'wb').write(bytes([16, 0]) + bytes(m))
print('moduli', len(mods), 'italiano', stats[0], 'originali', stats[1], 'MB', aud.tell() >> 20)
