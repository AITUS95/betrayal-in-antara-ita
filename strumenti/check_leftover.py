#!/usr/bin/env python3
"""Flag frames where an English caption is visible in the original and left unchanged in the Italian VMD."""
import sys, json, glob, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from vmd import VMD
from PIL import Image
def run(m):
    d = f'movies/{m}'; it = json.load(open(f'{d}/it.json')); caps = json.load(open(f'{d}/captions.json'))
    z = np.load(f'{d}/frames.npz'); idx, pals = z['idx'], z['pals']
    C = np.asarray(Image.open(f'{d}/clean.png').convert('RGB'), np.float32)
    v = VMD(open(f'{d}/{m}.VMD', 'rb').read()); W, H = v.width, v.height
    new = [np.frombuffer(f, np.uint8).reshape(H, W).copy() for _, f, _ in v.decode()]
    tr = {int(k) for k, x in it.items() if not k.startswith('_') and (isinstance(x, str) or 'it' in x)}
    out = []
    for c in caps:
        if c['id'] not in tr: continue
        x0, y0, x1, y1 = c['box']; b = c['best']
        D = pals[b][idx[b]][y0:y1 + 1, x0:x1 + 1].astype(np.float32) - C[y0:y1 + 1, x0:x1 + 1]
        y = (D - D.mean((0, 1))).reshape(-1)
        for k in range(len(new)):
            same = (new[k][y0:y1 + 1, x0:x1 + 1] == idx[k][y0:y1 + 1, x0:x1 + 1]).mean()
            if same < 0.9: continue
            F = pals[k][idx[k]][y0:y1 + 1, x0:x1 + 1].astype(np.float32) - C[y0:y1 + 1, x0:x1 + 1]
            xx = (F - F.mean((0, 1))).reshape(-1)
            corr = float((xx * y).sum() / (np.sqrt((xx * xx).sum() * (y * y).sum()) + 1e-6))
            if corr > 0.45: out.append((k, c['id'], round(corr, 2)))
    return out
for m in sys.argv[1:] or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob('movies/*/it.json')):
    if not (os.path.exists(f'movies/{m}/captions.json') and os.path.exists(f'movies/{m}/{m}.VMD')): continue
    r = run(m); print(m, len(r), r[:40], flush=True)
