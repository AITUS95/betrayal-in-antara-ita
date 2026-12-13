#!/usr/bin/env python3
"""Parse SCI32 audio36 maps (type 16) of a disc -> list of (module, noun, verb, cond, seq, offset in RESOURCE.AUD)."""
import sys, struct
sys.argv = ['x']
exec(open('/home/aitus/betrayal-in-antara-ita/strumenti/sci.py').read().split('def parse_msg')[0])
def maps(disc):
    D = f'/home/aitus/antara-ita/discs/disc{disc}'
    res = read_map(f'{D}/RESMAP.00{disc}'); vol = open(f'{D}/RESSCI.00{disc}', 'rb').read()
    out = []
    for (t, n) in sorted(res):
        if t != 16 or n == 65535: continue
        d = load(16, n, res, vol); off = struct.unpack_from('<I', d, 0)[0]; i = 4
        while i + 7 <= len(d) and d[i:i + 4] != b'\xff\xff\xff\xff':
            no, ve, co, se = d[i:i + 4]; delta = d[i + 4] | d[i + 5] << 8 | d[i + 6] << 16; i += 7
            off += delta
            if se & 0x80:  # sync data present
                i += 2
            if se & 0x40: i += 2
            out.append((n, no, ve, co, se & 0x3f, off))
    return out
