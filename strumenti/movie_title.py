#!/usr/bin/env python3
"""Translate the dark gothic title page ("Chapter One", "Prologue", ...) at the start of a chapter movie.

usage:
  python3 -I tools/movie_title.py N [--rebuild] [--sheet]
    N          movie number (500, 630, 1000, ... 8500)
    --rebuild  rebuild movies/N/title/ (BestIT png + frames/a_k) from the original frames (movies/N/frames.npz)
               otherwise the saved data in movies/N/title/ is reused (built automatically if missing)
    --sheet    also write control images in movies/N/title/check_*.png

The title is (re)applied to the CURRENT movies/N/N.VMD (the Italian movie with the yellow captions already
rendered by movie_render.py), so after re-rendering captions just run this script again.
Only the pixels of the title frames where the title changes are touched; they are recomputed from the original
frames (frames.npz), so applying twice gives the same result.

Method: BestIT = best title frame with the English letters erased (parchment copied from an empty zone lower on
the same page, brightness matched) and Italian letters pasted (glyphs cut from the original titles as "darkness"
maps D = 1 - ink/parchment, so they adapt to the local parchment).  For every other title frame k:
F'_k = F_k + a_k * (BestIT - Best), with a_k least-squares fitted (F_k ~ a*Best + b*End) on the title zone,
then the changed pixels are quantized to the palette of frame k.
"""
import sys, os, json, struct
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmd import VMD, encode_chunk, write

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --------------------------------------------------------------------------------------------- glyph sources
# (movie, line) -> frame, y band, reference letter for the baseline, letter bins (name, x0, x1: core-component
# centroid x range).  Positions measured on the original best frames.
SRC = {
    (500, 1): dict(f=3, band=(80, 116), ref='o2', bins=[('r', 301, 313), ('o', 314, 329), ('l', 330, 336), ('o2', 337, 352),
                                                        ('g', 353, 369), ('u', 370, 384), ('e', 385, 400)]),
    (630, 1): dict(f=0, band=(80, 116), ref='o', bins=[('p', 297, 312), ('i', 313, 318), ('l', 319, 326), ('o', 327, 341),
                                                       ('g', 342, 358), ('u', 359, 374), ('e', 375, 390)]),
    (1000, 2): dict(f=0, band=(122, 166), ref='n', bins=[('O', 290, 316), ('n', 317, 331), ('e', 332, 348)]),
    (2000, 2): dict(f=0, band=(122, 166), ref='o', bins=[('T', 290, 317), ('w', 318, 339), ('o', 340, 358)]),
    (3000, 2): dict(f=0, band=(122, 166), ref='r', bins=[('T', 282, 302), ('h', 303, 320), ('r', 321, 331), ('e', 332, 343),
                                                         ('e2', 344, 358)]),
    (4000, 2): dict(f=1, band=(122, 166), ref='o', bins=[('F', 288, 313), ('o', 314, 329), ('u', 330, 345), ('r', 346, 358)]),
    (5000, 2): dict(f=0, band=(122, 166), ref='e', bins=[('F', 286, 307), ('i', 308, 314), ('v', 315, 332), ('e', 333, 348)]),
    (6000, 2): dict(f=0, band=(122, 166), ref='i', bins=[('S', 300, 329), ('i', 330, 336), ('x', 337, 354)]),
    (7000, 2): dict(f=0, band=(122, 166), ref='e', bins=[('S', 268, 295), ('e', 296, 309), ('v', 310, 330), ('e2', 331, 345),
                                                         ('n', 346, 366)]),
    (8200, 2): dict(f=0, band=(122, 166), ref='i', bins=[('E', 278, 303), ('i', 304, 310), ('g', 311, 328), ('h', 329, 344),
                                                         ('t', 345, 358)]),
    (8500, 2): dict(f=0, band=(122, 166), ref='e', bins=[('N', 296, 324), ('i', 325, 331), ('n', 332, 346), ('e', 347, 364)]),
}
CHAPTER_BINS = [('h', 309, 325), ('a', 326, 338), ('p', 339, 354), ('t', 355, 363), ('e', 364, 376), ('r', 377, 392)]
BEST = {500: 3, 630: 0, 1000: 0, 2000: 0, 3000: 0, 4000: 1, 5000: 0, 6000: 0, 7000: 0, 8200: 0, 8500: 0}
for _n in (1000, 2000, 3000, 4000, 5000, 6000, 7000, 8200, 8500):
    SRC[(_n, 1)] = dict(f=BEST[_n], band=(80, 116), ref='a', bins=CHAPTER_BINS)

# --------------------------------------------------------------------------------------------- targets
# erase: list of (line, letter names) to remove; words: list of (line, glyph list, placement)
#   glyph = 'movie.line.name' or a constructed one '*X'; placement = ('left', x) start of first core / ('after', name)
#   ('center', None) = same centre as the erased English word of that line.
LINE1 = ['@.1.a', '@.1.p', '630.1.i', '@.1.t', '630.1.o', '630.1.l', '630.1.o']
CFG = {
    500: dict(end=14, erase=[(1, ['u', 'e'])], words=[(1, ['500.1.o'], ('after', 'g'))]),
    630: dict(end=4, tail=[4, 5], erase=[(1, ['u', 'e'])], words=[(1, ['630.1.o'], ('after', 'g'))]),
    1000: dict(end=1, words=[(2, ['*U', '1000.2.n', '4000.2.o'], 'center')]),
    2000: dict(end=6, words=[(2, ['*D', '4000.2.u', '2000.1.e'], 'center')]),
    3000: dict(end=12, words=[(2, ['3000.2.T', '3000.2.r', '3000.2.e'], 'center')]),
    4000: dict(end=15, words=[(2, ['*Q', '4000.2.u', '4000.1.a', '4000.1.t', '4000.1.t', '4000.2.r', '4000.2.o'], 'center')]),
    5000: dict(end=1, words=[(2, ['*C', '5000.2.i', '8500.2.n', '*q', '4000.2.u', '5000.2.e'], 'center')]),
    6000: dict(end=10, words=[(2, ['6000.2.S', '6000.1.e', '6000.2.i'], 'center')]),
    7000: dict(end=15, words=[(2, ['7000.2.S', '7000.2.e', '7000.1.t', '7000.1.t', '7000.2.e2'], 'center')]),
    8200: dict(end=8, words=[(2, ['1000.2.O', '8200.2.t', '8200.2.t', '4000.2.o'], 'center')]),
    8500: dict(end=8, words=[(2, ['8500.2.N', '4000.2.o', '5000.2.v', '8500.2.e'], 'center')]),
}
for _n in (1000, 2000, 3000, 4000, 5000, 6000, 7000, 8200, 8500):
    CFG[_n]['erase'] = [(1, [b[0] for b in CHAPTER_BINS]), (2, [b[0] for b in SRC[(_n, 2)]['bins']])]
    CFG[_n]['words'].insert(0, (1, [g.replace('@', str(_n)) for g in LINE1], ('left_of', 'h')))
GAP = 3          # blank columns between the cores of two letters (measured on the originals: 2..4)
PAIR_GAP = {}    # optional ('x','y') -> gap

# --------------------------------------------------------------------------------------------- helpers
_frames = {}
def frames(n):
    if n not in _frames:
        z = np.load(f'{ROOT}/movies/{n}/frames.npz'); _frames[n] = (z['idx'], z['pals'], z['bis'])
    return _frames[n]

def rgb(n, k):
    idx, pals, _ = frames(n); return pals[k][idx[k]].astype(np.float32)

def lum(f): return f[..., 0] * 0.5 + f[..., 1] * 0.4 + f[..., 2] * 0.1

def dil(m, n=1):
    for _ in range(n):
        o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
        o[1:, 1:] |= m[:-1, :-1]; o[:-1, :-1] |= m[1:, 1:]; o[1:, :-1] |= m[:-1, 1:]; o[:-1, 1:] |= m[1:, :-1]; m = o
    return m

def gblur(a, s):
    r = int(3 * s + 1); x = np.arange(-r, r + 1); k = np.exp(-x * x / (2 * s * s)); k /= k.sum()
    out = a.astype(np.float32)
    for ax in (0, 1):
        pad = [(0, 0)] * out.ndim; pad[ax] = (r, r)
        p = np.pad(out, pad, mode='edge'); acc = np.zeros_like(out)
        for i, kv in enumerate(k):
            sl = [slice(None)] * out.ndim; sl[ax] = slice(i, i + out.shape[ax]); acc += kv * p[tuple(sl)]
        out = acc
    return out

def nblur(img, valid, s):
    """normalized blur of img using only valid pixels"""
    v = valid.astype(np.float32)
    num = gblur(img * (v[..., None] if img.ndim == 3 else v), s)
    den = gblur(v, s)
    return num / np.maximum(den, 1e-4)[..., None] if img.ndim == 3 else num / np.maximum(den, 1e-4)

def median_filter(L, r):
    """median of a (2r+1)^2 window (numpy, edge padded)"""
    H, W = L.shape; p = np.pad(L, r, mode='edge')
    st = np.stack([p[dy:dy + H, dx:dx + W] for dy in range(2 * r + 1) for dx in range(2 * r + 1)], 0)
    return np.median(st, 0)

def label(m):
    H, W = m.shape; lab = np.zeros((H, W), np.int32); n = 0
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n
        while st:
            cy, cx = st.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n; st.append((yy, xx))
    return lab, n

def quantize(rgbv, pal):
    p = pal.astype(np.int32); r = rgbv.reshape(-1, 3).astype(np.int32)
    out = np.empty(len(r), np.uint8)
    for i in range(0, len(r), 4096):
        d = ((r[i:i + 4096, None, :] - p[None, :, :]) ** 2).sum(2)
        out[i:i + 4096] = d.argmin(1)
    return out

# --------------------------------------------------------------------------------------------- ink analysis
_ink = {}
def ink(n, k):
    """per frame: lumratio (L / local parchment), core ink mask, parchment estimate (RGB)"""
    if (n, k) not in _ink:
        f = rgb(n, k); L = lum(f)
        bg = median_filter(L, 5)
        rat = L / (bg + 1)
        core = rat < 0.6
        lab, c = label(core)
        sizes = np.bincount(lab.ravel())
        small = sizes < 6; small[0] = False
        core &= ~small[lab]
        # hysteresis: lighter ink (hairlines) connected to the solid strokes, at most 3 px away
        weak = (rat < 0.82) & dil(core, 3)
        lab2, c2 = label(weak)
        ids = np.unique(lab2[core]); ids = ids[ids > 0]
        ext = np.isin(lab2, ids) | core
        ext = ext | (dil(ext, 1) & (rat < 0.92))
        par = nblur(f, ~dil(core, 2), 2.5)
        _ink[(n, k)] = (rat, core, ext, par)
    return _ink[(n, k)]

_letters = {}
def letters(n, line):
    """dict name -> dict(core mask, ext mask) full-frame, plus baseline"""
    key = (n, line)
    if key in _letters: return _letters[key]
    s = SRC[key]; k = s['f']; rat, core, ext, par = ink(n, k)
    y0, y1 = s['band']
    band = np.zeros_like(core); band[y0:y1, 240:420] = True
    lab, c = label(core & band)
    out = {}
    for name, x0, x1 in s['bins']:
        out[name] = dict(core=np.zeros_like(core))
    for i in range(1, c + 1):
        ys, xs = np.nonzero(lab == i); cx = xs.mean()
        if len(ys) < 12 and ys.min() > y1 - 12: continue      # paper specks under the line
        for name, x0, x1 in s['bins']:
            if x0 <= cx <= x1: out[name]['core'][lab == i] = True
    # extended (light) pixels go to the nearest letter core
    allc = np.zeros(core.shape, np.int32)
    for i, name in enumerate(out): allc[out[name]['core']] = i + 1
    ey, ex = np.nonzero(ext & band & (allc == 0))
    cy, cx_ = np.nonzero(allc)
    owner = np.zeros(len(ey), np.int32)
    for j in range(len(ey)):
        d = (cy - ey[j]) ** 2 + (cx_ - ex[j]) ** 2; m = d.argmin()
        owner[j] = allc[cy[m], cx_[m]] if d[m] <= 16 else 0
    names = list(out)
    for i, name in enumerate(names):
        e = out[name]['core'].copy(); sel = owner == i + 1; e[ey[sel], ex[sel]] = True
        out[name]['ext'] = e
        ys, xs = np.nonzero(out[name]['core'])
        out[name]['box'] = (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None
    out['_base'] = out[s['ref']]['box'][3]
    _letters[key] = out
    return out

def glyph(spec):
    """'movie.line.name' -> dict(D darkness HxWx3, core, x0 (core left, local), base (local row))"""
    n, line, name = spec.split('.'); n = int(n); line = int(line)
    L = letters(n, line); g = L[name]; k = SRC[(n, line)]['f']
    f = rgb(n, k); rat, core, ext, par = ink(n, k)
    e = g['ext']; ys, xs = np.nonzero(e)
    Y0, Y1, X0, X1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    r = np.clip(f[Y0:Y1, X0:X1] / (par[Y0:Y1, X0:X1] + 1), 0, 1.3)
    lr = rat[Y0:Y1, X0:X1]
    w = np.where(g['core'][Y0:Y1, X0:X1], 1.0, np.clip((0.92 - lr) / 0.3, 0, 1)) * e[Y0:Y1, X0:X1]
    D = w[..., None] * (1 - r)
    cm = g['core'][Y0:Y1, X0:X1]
    cx = np.nonzero(cm.any(0))[0]
    return dict(D=D.astype(np.float32), core=cm, x0=int(cx.min()), x1=int(cx.max()), base=int(L['_base'] - Y0), src=spec)

# --------------------------------------------------------------------------------------------- constructed capitals
def ink_sampler(g, rng):
    """returns function(n) giving n darkness vectors sampled from the core pixels of glyph g"""
    vals = g['D'][g['core']]
    return lambda m: vals[rng.integers(0, len(vals), m)]

def resample(g, sy, sx, rng):
    """scale a glyph (darkness map) by sy, sx; redraw the solid part with ink sampled from the original"""
    D = g['D']; h, w = D.shape[:2]
    H2, W2 = int(round(h * sy)), int(round(w * sx))
    chans = [np.asarray(Image.fromarray(D[..., c]).resize((W2, H2), Image.BILINEAR), np.float32) for c in range(3)]
    D2 = np.stack(chans, 2)
    dm = D2.mean(2); full = g['D'][g['core']].mean()
    core = dm > 0.5 * full
    # solid pixels: original-like ink (two-tone dither of the font); edge: keep the soft value
    samp = ink_sampler(g, rng)
    D2[core] = samp(core.sum())
    D2[~core] = np.clip(D2[~core] * 0.9, 0, None)
    cx = np.nonzero(core.any(0))[0]
    return dict(D=D2, core=core, x0=int(cx.min()), x1=int(cx.max()), base=int(round((g['base'] + 0.5) * sy - 0.5)), src=g['src'] + '*')

def blank(h, w, base):
    return dict(D=np.zeros((h, w, 3), np.float32), core=np.zeros((h, w), bool), x0=0, x1=w - 1, base=base)

def finish(g):
    cm = g['D'].mean(2) > 0.3
    g['core'] = cm; cx = np.nonzero(cm.any(0))[0]; g['x0'] = int(cx.min()); g['x1'] = int(cx.max()); return g

def paint(g, mask, samp):
    """set solid ink on mask (bool, glyph coords) and a soft 1px edge"""
    D = g['D']; D[mask] = samp(mask.sum())
    edge = dil(mask, 1) & ~mask & (D.mean(2) < 0.15)
    D[edge] = np.maximum(D[edge], samp(edge.sum()) * 0.35)

def make_C(rng):
    """C from the O of 'One': keep the left/upper bowl, cut the right side of the bowl and the inner hairline"""
    O = glyph('1000.2.O'); D = O['D'].copy(); h, w = D.shape[:2]
    cm = O['core']; cols = np.nonzero(cm.any(0))[0]; c0, c1 = cols.min(), cols.max()
    cut = c0 + int(round((c1 - c0) * 0.62))
    rows = np.nonzero(cm.any(1))[0]; r0, r1 = rows.min(), rows.max()
    keep = np.zeros((h, w), bool); keep[:, :cut] = True
    # keep the top-right and bottom-right terminals of the bowl (short arms of the C)
    keep[r0:r0 + 4, :cut + 3] = True
    keep[r1 - 2:r1 + 1, :cut + 2] = True
    D[~keep] = 0
    # remove the interior hairline (pixels inside the bowl, away from the outer stroke)
    g = finish(dict(D=D, base=O['base'], src='C<O'))
    return g, O

def make_D(rng):
    """D = O with a straight vertical stem on the left (stem cut from the T of 'Three')"""
    O = glyph('1000.2.O'); D = O['D'].copy(); h, w = D.shape[:2]
    cm = O['core']; samp = ink_sampler(O, rng)
    cols = np.nonzero(cm.any(0))[0]; rows = np.nonzero(cm.any(1))[0]
    c0 = cols.min(); r0, r1 = rows.min(), rows.max()
    # erase the left part of the bowl and replace by a straight 3px stem with small serifs
    D[:, :c0 + 4] = 0
    m = np.zeros((h, w), bool)
    m[r0 + 1:r1 + 1, c0 + 1:c0 + 4] = True          # stem
    m[r0:r0 + 2, c0:c0 + 6] = True                  # top serif joining the bowl
    m[r1 - 1:r1 + 1, c0:c0 + 6] = True              # foot
    g = dict(D=D, base=O['base'], src='D<O')
    paint(g, m, samp)
    return finish(g), O

def make_U(rng):
    """U = lowercase u of 'Four' enlarged to capital height"""
    u = glyph('4000.2.u'); O = glyph('1000.2.O')
    capH = (O['base'] - np.nonzero(O['core'].any(1))[0].min() + 1)
    xh = (u['base'] - np.nonzero(u['core'].any(1))[0].min() + 1)
    sy = capH / xh
    g = resample(u, sy, 1.15, rng); g['src'] = 'U<u'
    return g, u

def make_Q(rng):
    """Q = O + a tail going down-right from the bottom of the bowl"""
    O = glyph('1000.2.O'); D = O['D']; h, w = D.shape[:2]
    samp = ink_sampler(O, rng)
    g = dict(D=np.concatenate([D, np.zeros((5, w, 3), np.float32)], 0).copy(), base=O['base'], src='Q<O')
    g['D'] = np.concatenate([g['D'], np.zeros((h + 5, 4, 3), np.float32)], 1)
    cm = O['core']; cols = np.nonzero(cm.any(0))[0]; rows = np.nonzero(cm.any(1))[0]
    cx = (cols.min() + cols.max()) // 2; r1 = rows.max()
    m = np.zeros(g['D'].shape[:2], bool)
    for i in range(6):                     # diagonal 2-3 px thick stroke, thinning at the end
        y = r1 - 1 + i; x = cx + 1 + int(i * 1.3)
        m[y, x:x + (3 if i < 4 else 2)] = True
    paint(g, m, samp)
    return finish(g), O

def make_q(rng):
    """q = a of 'Chapter' with its right stem continued downward like the descender of p"""
    a = glyph('5000.1.a'); p = glyph('5000.1.p'); h, w = a['D'].shape[:2]
    pd = p['D']; ph = pd.shape[0]
    desc = ph - 1 - p['base']                    # descender length of p (below baseline)
    g = dict(D=np.concatenate([a['D'], np.zeros((desc, w, 3), np.float32)], 0).copy(), base=a['base'], src='q<a+p')
    # p stem columns: leftmost solid columns of p below its baseline
    below = p['core'][p['base'] + 1:]
    pcols = np.nonzero(below.any(0))[0]
    stem = pd[p['base'] + 1:, pcols.min():pcols.max() + 1]
    # a stem columns: rightmost solid columns of a in its lower half
    acore = a['core']; low = acore[a['base'] - 3:a['base'] + 1]
    acols = np.nonzero(low.any(0))[0]; ar = acols.max(); sw = stem.shape[1]
    x0 = ar - sw + 1
    # cut the little foot/tail of the a to the right of the stem
    g['D'][a['base'] - 1:a['base'] + 1, ar + 1:] = 0
    reg = g['D'][a['base'] + 1:a['base'] + 1 + stem.shape[0], x0:x0 + sw]
    g['D'][a['base'] + 1:a['base'] + 1 + stem.shape[0], x0:x0 + sw] = np.maximum(reg, stem[:, :reg.shape[1]])
    return finish(g), a

MAKERS = {'*C': make_C, '*D': make_D, '*U': make_U, '*Q': make_Q, '*q': make_q}

def get_glyph(spec, rng):
    if spec.startswith('*'): return MAKERS[spec](rng)[0]
    return glyph(spec)

# --------------------------------------------------------------------------------------------- build BestIT
def build(n):
    cfg = CFG[n]; k = BEST[n]; rng = np.random.default_rng(n)
    best = rgb(n, k); H, W = best.shape[:2]
    rat, core, ext, par = ink(n, k)
    # 1. erase mask
    emask = np.zeros((H, W), bool); spans = {}
    for line, names in cfg['erase']:
        L = letters(n, line)
        for nm in names:
            emask |= dil(L[nm]['core'], 2) | dil(L[nm]['ext'], 1)
        boxes = [L[nm]['box'] for nm in names]
        spans[line] = (min(b[0] for b in boxes), max(b[2] for b in boxes))
    # 2. clean: parchment copied from below (same x), brightness matched with low-frequency gain
    clean = best.copy()
    for line, names in cfg['erase']:
        y0, y1 = SRC[(n, line)]['band']
        m = np.zeros((H, W), bool); m[y0:y1] = emask[y0:y1]
        dy = 82 if line == 1 else 48
        if n in (500, 630): dy = 70
        shifted = np.zeros_like(best); shifted[:H - dy] = best[dy:]
        sh_ink = np.zeros((H, W), bool); sh_ink[:H - dy] = dil(core, 1)[dy:]
        assert not (sh_ink & m).any(), f'source zone for line {line} contains ink'
        valid_t = ~dil(core, 2)
        lo_t = nblur(best, valid_t, 6); lo_s = nblur(shifted, ~sh_ink, 6)
        gain = lo_t / np.maximum(lo_s, 1)
        fill = shifted * gain
        # final per-line colour match of the fill with the parchment just around the erased letters
        ring = dil(m, 5) & ~dil(m, 1) & ~dil(core, 1); ring[:y0] = False; ring[y1:] = False
        fill = fill * (best[ring].mean(0) / np.maximum(fill[m].mean(0), 1))
        soft = gblur(m.astype(np.float32), 0.7); soft = np.maximum(soft, m)
        soft = np.clip(soft * 1.3, 0, 1)
        clean = clean * (1 - soft[..., None]) + fill * soft[..., None]
    # 3. paste Italian words; ink darkness matched to the English letters of this frame
    tcore = core & emask
    Dt = (1 - np.clip(best / (par + 1), 0, 1.3))[tcore].mean(0)
    out = clean.copy(); placed = []
    for line, specs, place in cfg['words']:
        L = letters(n, line); base = L['_base']
        gl = [get_glyph(s, rng) for s in specs]
        widths = [g['x1'] - g['x0'] + 1 for g in gl]
        total = sum(widths) + GAP * (len(gl) - 1)
        if place == 'center':
            a, b = spans[line]; x = int(round((a + b + 1) / 2 - total / 2))
        elif place[0] == 'after':
            x = L[place[1]]['box'][2] + 1 + GAP
        elif place[0] == 'left_of':
            x = L[place[1]]['box'][0]
        for g, wdt in zip(gl, widths):
            Ds = g['D'][g['core']].mean(0)
            D = g['D'] * np.clip(Dt / np.maximum(Ds, 1e-3), 0.8, 1.25); h, w = D.shape[:2]
            ox = x - g['x0']; oy = base - g['base']
            sl = (slice(oy, oy + h), slice(ox, ox + w))
            reg = out[sl]
            out[sl] = reg * (1 - np.clip(D, 0, 0.95))
            placed.append((g.get('src'), ox, oy, w, h))
            x += wdt + GAP
    return out, best, emask, placed

# --------------------------------------------------------------------------------------------- fit a_k
def proj(n, k, zone):
    """title strength in frame k without a reference frame: projection of the local detail of F_k on the
    local detail of Best over the English letters (used for frames after 'end' still holding a faint title)"""
    k0 = BEST[n]; rat, core, ext, par = ink(n, k0)
    z = dil(zone, 2); B = rgb(n, k0); S = (B - par)[z].ravel()
    def p(kk):
        F = rgb(n, kk); Fb = nblur(F, ~dil(zone, 3), 2.5); R = (F - Fb)[z].ravel()
        return (R * S).sum() / (S * S).sum()
    return p(k) / p(k0)

def fit(n, best_f, bestit, zone):
    """a_k: F_k ~ a*Best + b*End on the title zone (End = cfg end frame, first frame without title;
    if End itself still holds a faint title of strength t (cfg tail), a_k += b*t)"""
    idx, pals, _ = frames(n); cfg = CFG[n]; k0 = BEST[n]; E = cfg['end']
    Ef = rgb(n, E) if E < len(idx) else np.zeros_like(best_f)
    eng = np.zeros(zone.shape, bool)
    for line, names in cfg['erase']:
        L = letters(n, line)
        for nm in names: eng |= L[nm]['core']
    tail = {k: float(proj(n, k, eng)) for k in cfg.get('tail', [])}
    tE = tail.get(E, 0.0)
    res = []
    B = best_f[zone].ravel(); Ev = Ef[zone].ravel()
    for k in range(0, E):
        if k == k0: res.append((k, 1.0, 0.0)); continue
        F = rgb(n, k)[zone].ravel()
        A = np.stack([B, Ev], 1)
        a, b = np.linalg.lstsq(A, F, rcond=None)[0]
        res.append((k, float(a + b * tE), float(b)))
    for k, t in tail.items(): res.append((k, t, 0.0))
    return res

# --------------------------------------------------------------------------------------------- VMD
def apply(n, check=False):
    wd = f'{ROOT}/movies/{n}'; td = f'{wd}/title'
    params = json.load(open(f'{td}/params.json'))
    idx, pals, _ = frames(n)
    best = rgb(n, params['best'])
    bestit = np.asarray(Image.open(f'{td}/bestit.png').convert('RGB'), np.float32)
    delta = bestit - best
    path = f'{wd}/{n}.VMD'
    v = VMD(open(path, 'rb').read()); W, H = v.width, v.height
    cur = [(bi, np.frombuffer(fr, np.uint8).reshape(H, W).copy(), np.array(pal, np.uint8)) for bi, fr, pal in v.decode()]
    assert len(cur) == len(idx), (len(cur), len(idx))
    desired = [c[1].copy() for c in cur]
    nchg = {}
    for k, a in params['alpha'].items():
        k = int(k); a = float(a)
        if a < 0.02: continue
        d = a * delta
        chg = np.abs(d).max(2) > (0.5 if k == params['best'] else 3.0)
        T = np.clip(rgb(n, k) + d, 0, 255)
        new = idx[k].copy()
        # quantize only to palette entries already used around the title in this frame (avoids stray hues)
        bx = params['zone_box']; near = np.unique(idx[k][max(0, bx[1] - 10):bx[3] + 10, max(0, bx[0] - 10):bx[2] + 10])
        new[chg] = near[quantize(T[chg][None], cur[k][2][near])]
        # pixels that the caption renderer changed must not overlap the title zone
        moved = (cur[k][1] != idx[k]) & (new != idx[k]) & (cur[k][1] != new)
        if moved.any(): print(f'  warning frame {k}: {moved.sum()} title pixels also changed by captions (kept title)')
        m = new != idx[k]
        desired[k][chg] = new[chg]
        # restore original where the title computation says "unchanged" but a previous run changed it
        back = ~chg & (cur[k][1] != idx[k])
        zone = np.zeros((H, W), bool); zone[np.array(params['zone_box'][1]):params['zone_box'][3],
                                             params['zone_box'][0]:params['zone_box'][2]] = True
        desired[k][back & zone & (np.abs(delta).max(2) > 0)] = idx[k][back & zone & (np.abs(delta).max(2) > 0)]
        nchg[k] = int((desired[k] != cur[k][1]).sum())
    print('frames changed (pixels):', nchg)
    if check: return cur, desired
    os.makedirs(f'{ROOT}/.tmp_title', exist_ok=True) if False else None
    frames_new = {cur[i][0]: desired[i].tobytes() for i in range(len(cur))}
    prev = bytes(W * H); nb = []; maxv = 0; i = 0
    for bi, (r6, chunks) in enumerate(v.blocks):
        nc = []
        for rec, payload in chunks:
            if rec[0] == 2 and payload:
                fr = desired[i].tobytes(); i += 1
                palb = payload[:770] if rec[15] & 2 else None
                r = encode_chunk(prev, fr, W, H, rec, palb)
                nc.append(r); prev = fr; maxv = max(maxv, len(r[1]))
            else:
                nc.append((rec, payload))
        nb.append((r6, nc))
    struct.pack_into('<I', v.header, 796, max(maxv, struct.unpack_from('<I', v.header, 796)[0]))
    tmp = path + '.title_tmp'
    write(v, nb, tmp)
    v2 = VMD(open(tmp, 'rb').read())
    ok = all(fr == desired[j].tobytes() for j, (bi, fr, pal) in enumerate(v2.decode()))
    ok = ok and sum(1 for _ in v2.decode()) == len(desired)
    if not ok:
        os.remove(tmp); raise SystemExit('verify FAILED, movie not written')
    os.replace(tmp, path)
    print('written', path, 'verify True, max video chunk', maxv)
    return cur, desired

def rebuild(n):
    td = f'{ROOT}/movies/{n}/title'; os.makedirs(td, exist_ok=True)
    bestit, best, emask, placed = build(n)
    diff = np.abs(bestit - best).max(2) > 0.5
    ys, xs = np.nonzero(diff)
    box = [int(xs.min()) - 2, int(ys.min()) - 2, int(xs.max()) + 3, int(ys.max()) + 3]
    zone = dil(diff, 1)
    res = fit(n, best, bestit, zone)
    Image.fromarray(np.clip(np.round(bestit), 0, 255).astype(np.uint8)).save(f'{td}/bestit.png')
    idx, pals, _ = frames(n)
    near = np.unique(idx[BEST[n]][max(0, box[1] - 10):box[3] + 10, max(0, box[0] - 10):box[2] + 10])
    q = idx[BEST[n]].copy(); q[diff] = near[quantize(np.clip(bestit, 0, 255)[diff][None], pals[BEST[n]][near])]
    Image.fromarray(pals[BEST[n]][q]).save(f'{td}/bestit_pal.png')
    params = dict(best=BEST[n], end=CFG[n]['end'], zone_box=box,
                  alpha={str(k): round(a, 4) for k, a, b in res}, beta={str(k): round(b, 4) for k, a, b in res},
                  glyphs=[[s, int(ox), int(oy)] for s, ox, oy, w, h in placed],
                  note='BestIT = bestit.png (RGB float rounded); frame k: F_k + alpha[k]*(BestIT-Best), Best = frames.npz[best]')
    json.dump(params, open(f'{td}/params.json', 'w'), indent=1)
    print(n, 'alpha', {k: round(a, 2) for k, a, b in res}, 'beta', {k: round(b, 2) for k, a, b in res})

def sheet(n, cur, desired):
    td = f'{ROOT}/movies/{n}/title'; p = json.load(open(f'{td}/params.json'))
    idx, pals, _ = frames(n); k0 = p['best']; x0, y0, x1, y1 = p['zone_box']
    x0, y0, x1, y1 = max(0, x0 - 20), max(0, y0 - 15), min(idx.shape[2], x1 + 15), min(idx.shape[1], y1 + 15)
    def img(k, which):
        pal = cur[k][2]
        a = pals[k][idx[k]] if which == 0 else pal[desired[k]]
        return Image.fromarray(a[y0:y1, x0:x1])
    s = 3; a, b = img(k0, 0), img(k0, 1)
    o = Image.new('RGB', (a.width * s * 2 + 10, a.height * s), (0, 0, 0))
    o.paste(a.resize((a.width * s, a.height * s), Image.NEAREST), (0, 0))
    o.paste(b.resize((b.width * s, b.height * s), Image.NEAREST), (a.width * s + 10, 0))
    o.save(f'{td}/check_best.png')
    ks = [int(k) for k in p['alpha'] if p['alpha'][k] >= 0.02] + [p['end']]
    ks = [k for k in ks if k < len(idx)]
    s = 2; w, h = (x1 - x0) * s, (y1 - y0) * s
    o = Image.new('RGB', (w * 2 + 10, (h + 12) * len(ks)), (0, 0, 0)); dr = ImageDraw.Draw(o)
    for i, k in enumerate(ks):
        o.paste(img(k, 0).resize((w, h), Image.NEAREST), (0, i * (h + 12) + 12))
        o.paste(img(k, 1).resize((w, h), Image.NEAREST), (w + 10, i * (h + 12) + 12))
        dr.text((2, i * (h + 12)), f'frame {k} a={p["alpha"].get(str(k), 0)}', fill=(255, 255, 0))
    o.save(f'{td}/check_seq.png')

if __name__ == '__main__':
    n = int(sys.argv[1])
    td = f'{ROOT}/movies/{n}/title'
    if '--rebuild' in sys.argv or not os.path.exists(f'{td}/params.json'):
        rebuild(n)
    if '--dry' in sys.argv:
        cur, desired = apply(n, check=True)
    else:
        cur, desired = apply(n)
    if '--sheet' in sys.argv or '--dry' in sys.argv:
        sheet(n, cur, desired)
