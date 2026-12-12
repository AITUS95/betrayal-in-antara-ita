#!/usr/bin/env python3
"""Stage 1: find caption text in a chapter movie.
usage: movie_analyze.py MOVIE.VMD OUTDIR
writes OUTDIR/frames.npz (indices, palettes, block idx), OUTDIR/captions.json, OUTDIR/crops/*.png
"""
import sys, os, json, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from vmd import VMD
from PIL import Image

def yellowness(R):
    R = R.astype(np.int16); r, g, b = R[..., 0], R[..., 1], R[..., 2]
    return ((r > 150) & (g > 130) & (b < 0.75 * g) & (g > 0.72 * r)).astype(np.uint8)

def dilate(m, n):
    out = m.copy()
    for _ in range(n):
        o = out.copy()
        o[1:] |= out[:-1]; o[:-1] |= out[1:]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]
        out = o
    return out

def components(m):
    """bounding boxes of 8-connected components (simple flood fill on downsampled rows)"""
    H, W = m.shape; lab = np.zeros((H, W), np.int32); boxes = []; cur = 0
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if lab[y, x]: continue
        cur += 1; stack = [(y, x)]; lab[y, x] = cur; y0 = y1 = y; x0 = x1 = x; n = 0
        while stack:
            cy, cx = stack.pop(); n += 1
            y0 = min(y0, cy); y1 = max(y1, cy); x0 = min(x0, cx); x1 = max(x1, cx)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur; stack.append((ny, nx))
        boxes.append([x0, y0, x1, y1, n])
    return boxes

def main(path, out):
    os.makedirs(f'{out}/crops', exist_ok=True)
    v = VMD(open(path, 'rb').read()); W, H = v.width, v.height
    idx, pals, bis = [], [], []
    for bi, fr, pal in v.decode():
        idx.append(np.frombuffer(fr, np.uint8).reshape(H, W)); pals.append(np.array(pal, np.uint8)); bis.append(bi)
    idx = np.stack(idx); pals = np.stack(pals); bis = np.array(bis)
    np.savez_compressed(f'{out}/frames.npz', idx=idx, pals=pals, bis=bis)
    RGB = np.stack([pals[k][idx[k]] for k in range(len(idx))])
    bright = RGB.reshape(len(RGB), -1).mean(1)
    good = bright > 0.6 * np.median(bright)
    C = np.median(RGB[good], axis=0).astype(np.uint8)
    Image.fromarray(C).save(f'{out}/clean.png')
    Yc = yellowness(C)
    dets = []   # (k, box, mask)
    for k in range(len(RGB)):
        Y = yellowness(RGB[k]) & (1 - Yc)
        if Y.sum() < 20: continue
        # horizontal smear to make text lines
        L = Y.copy()
        for _ in range(4): L[:, 1:] |= L[:, :-1].copy(); L[:, :-1] |= L[:, 1:].copy()
        L[1:] |= Y[:-1]
        lines = []
        for x0, y0, x1, y1, n in components(L):
            h = y1 - y0 + 1; w = x1 - x0 + 1
            if not (5 <= h <= 40 and w >= 10): continue
            yc = Y[y0:y1 + 1, x0:x1 + 1].sum()
            if yc < 0.08 * w * h or yc < 12: continue
            lines.append([x0, y0, x1, y1])
        lines.sort(key=lambda b: b[1])
        groups = []
        for b in lines:
            for g in groups:
                gb = g['box']
                if b[1] - gb[3] <= 9 and min(b[2], gb[2]) - max(b[0], gb[0]) > -20:
                    g['box'] = [min(gb[0], b[0]), min(gb[1], b[1]), max(gb[2], b[2]), max(gb[3], b[3])]; g['n'] += 1; break
            else:
                groups.append({'box': list(b), 'n': 1})
        for g in groups:
            x0, y0, x1, y1 = g['box']
            if (x1 - x0) < 14: continue
            m = Y[y0:y1 + 1, x0:x1 + 1]
            R = RGB[k][y0:y1 + 1, x0:x1 + 1].astype(int)
            crisp = ((R[..., 0] > 205) & (R[..., 1] > 185))[m.astype(bool)].mean() if m.any() else 0
            dets.append((k, [int(x0), int(y0), int(x1), int(y1)], m, int(m.sum()), float(crisp)))
    # cluster detections into unique captions by mask similarity
    def sim(a, b):
        ba, ma = a[1], a[2]; bb, mb = b[1], b[2]
        X0, Y0, X1, Y1 = min(ba[0], bb[0]), min(ba[1], bb[1]), max(ba[2], bb[2]), max(ba[3], bb[3])
        A = np.zeros((Y1 - Y0 + 1, X1 - X0 + 1), np.uint8); B = A.copy()
        A[ba[1] - Y0:ba[3] - Y0 + 1, ba[0] - X0:ba[2] - X0 + 1] = ma
        B[bb[1] - Y0:bb[3] - Y0 + 1, bb[0] - X0:bb[2] - X0 + 1] = mb
        inter = (A & B).sum(); return inter / max(1, max(A.sum(), B.sum()))
    clusters = []
    for d in sorted(dets, key=lambda d: -d[3] * (0.2 + d[4])):
        for c in clusters:
            if abs(d[0] - c['best'][0]) < 60 and sim(d, c['best']) > 0.6:
                c['members'].append(d); break
        else:
            clusters.append({'best': d, 'members': [d]})
    final = []
    for c in clusters:
        k, box, m, n, crisp = c['best']
        c_crisp = crisp
        if n < 40: continue
        x0, y0, x1, y1 = box
        T = RGB[k][y0:y1 + 1, x0:x1 + 1].astype(float); Cb = C[y0:y1 + 1, x0:x1 + 1].astype(float)
        D = (T - Cb)[m.astype(bool)]; den = (D * D).sum()
        alphas = {}
        for j in range(max(0, k - 40), min(len(RGB), k + 40)):
            Fj = RGB[j][y0:y1 + 1, x0:x1 + 1].astype(float)
            r = (yellowness(RGB[j][y0:y1 + 1, x0:x1 + 1]) & m).sum() / max(1, m.sum())
            a = float(((Fj - Cb)[m.astype(bool)] * D).sum() / max(den, 1))
            if r > 0.3 and a > 0.05: alphas[j] = (round(min(max(a, 0.1), 1.0), 3), r)
        ks = sorted(alphas); run = [k]
        for j in range(k - 1, -1, -1):
            if j in alphas: run.append(j)
            else: break
        for j in range(k + 1, len(RGB)):
            if j in alphas: run.append(j)
            else: break
        # core = contiguous frames with strong overlap; then extend by up to 2 weaker frames each side
        core = [j for j in sorted(run) if alphas[j][1] > 0.6]
        lo, hi = (min(core), max(core)) if core else (k, k)
        lo2, hi2 = lo, hi
        while lo2 - 1 in alphas and lo - lo2 < 2: lo2 -= 1
        while hi2 + 1 in alphas and hi2 - hi < 2: hi2 += 1
        alphas = {j: alphas[j][0] for j in range(lo2, hi2 + 1) if j in alphas}; alphas[k] = 1.0
        ring = np.abs(RGB[k][max(0,y0-4):y1+5, max(0,x0-4):x1+5].astype(int) - C[max(0,y0-4):y1+5, max(0,x0-4):x1+5].astype(int)).sum(2)
        over_pic = bool((ring > 60).mean() > 0.45)
        final.append({'box': box, 'best': int(k), 'frames': alphas, 'over_pic': over_pic, 'mask': m, 'crisp': round(c_crisp, 3)})
    final.sort(key=lambda c: (min(c['frames']) if c['frames'] else c['best'], c['box'][1]))
    for i, c in enumerate(final):
        best = c['best']; np.save(f"{out}/crops/m{i:03d}.npy", c.pop('mask'))
        x0, y0, x1, y1 = c['box']
        crop = RGB[best][max(0, y0 - 2):y1 + 3, max(0, x0 - 2):x1 + 3]
        Y = yellowness(crop); im = Image.fromarray(((1 - Y) * 255).astype(np.uint8))
        im = im.resize((im.width * 4, im.height * 4), Image.LANCZOS)
        p = f'{out}/crops/c{i:03d}.png'; im.save(p)
        Image.fromarray(crop).resize((crop.shape[1] * 2, crop.shape[0] * 2), Image.NEAREST).save(f'{out}/crops/c{i:03d}_rgb.png')
        try:
            t = subprocess.run(['tesseract', p, '-', '--psm', '6', '-l', 'eng'], capture_output=True, text=True, timeout=60).stdout
        except Exception:
            t = ''
        c['ocr'] = ' '.join(t.split()); c['frames'] = {str(k): v for k, v in c['frames'].items()}
        c['id'] = i
    json.dump(final, open(f'{out}/captions.json', 'w'), indent=1)
    print(len(final), 'captions;', sum(c['over_pic'] for c in final), 'over pictures')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
