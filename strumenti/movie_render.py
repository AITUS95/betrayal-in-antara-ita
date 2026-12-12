#!/usr/bin/env python3
"""Stage 2: render Italian captions into a chapter movie.
usage: movie_render.py MOVIE.VMD WORKDIR OUT.VMD [--preview]
WORKDIR has frames.npz, clean.png, captions.json (with keys keep, it, align, opt. box) from movie_analyze.py
"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from vmd import VMD, encode_chunk, write
from PIL import Image, ImageDraw, ImageFont
from movie_analyze import yellowness

FONT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'

def text_layer(text, box, align, size, W, H, color, shadow, pitch, indent=0, valign='top'):
    """returns (alpha_text HxW float, alpha_shadow HxW float, bbox) rendered at 4x then downsampled"""
    S = 4
    font = ImageFont.truetype(FONT, size * S)
    x0, y0, x1, y1 = box; maxw = (x1 - x0 + 1) * S
    words = text.split(' '); lines = []; cur = ''
    for para in text.split('\n'):
        cur = ''
        for w in para.split(' '):
            t = (cur + ' ' + w).strip()
            first = not lines or lines[-1] is None
            lim = maxw - (indent * S if not lines else 0)
            if font.getlength(t) <= lim or not cur: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
    n = len(lines); th = pitch * n
    ys = y0 if valign == 'top' else (y0 + y1 + 1 - th) // 2 if valign == 'center' else y1 + 1 - th
    ys = max(2, min(ys, H - th - 2))
    big = Image.new('L', (W * S, H * S), 0); dr = ImageDraw.Draw(big)
    asc = font.getmetrics()[0]
    for i, ln in enumerate(lines):
        lw = font.getlength(ln)
        if align == 'center': lx = (x0 + x1 + 1) * S / 2 - lw / 2
        elif align == 'right': lx = (x1 + 1) * S - lw
        else: lx = x0 * S + (indent * S if i == 0 else 0)
        ly = (ys + i * pitch) * S + (pitch * S - size * S) / 2 - (asc - size * S * 0.92)
        dr.text((lx, ly), ln, font=font, fill=255)
    a = np.asarray(big.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    a = np.clip(a * 1.25, 0, 1)
    sh = np.zeros_like(a); sh[1:, 1:] = a[:-1, :-1]; sh2 = np.zeros_like(a); sh2[2:, 2:] = a[:-2, :-2]
    sh = np.clip(np.maximum(sh, sh2), 0, 1)
    ys_, xs_ = np.nonzero((a > 0.05) | (sh > 0.05))
    bb = (xs_.min(), ys_.min(), xs_.max(), ys_.max()) if len(xs_) else None
    return a, sh, bb

def quantize(rgb, pal):
    p = pal.astype(np.int32); r = rgb.reshape(-1, 3).astype(np.int32)
    out = np.empty(len(r), np.uint8)
    for i in range(0, len(r), 4096):
        d = ((r[i:i + 4096, None, :] - p[None, :, :]) ** 2).sum(2)
        out[i:i + 4096] = d.argmin(1)
    return out.reshape(rgb.shape[:2])

def inpaint(rgb, mask, iters=40):
    out = rgb.astype(np.float32).copy(); m = mask.copy()
    for _ in range(iters):
        if not m.any(): break
        acc = np.zeros_like(out); cnt = np.zeros(m.shape, np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            sh = np.roll(np.roll(out, dy, 0), dx, 1); sm = np.roll(np.roll(~m, dy, 0), dx, 1)
            acc += sh * sm[..., None]; cnt += sm
        fill = m & (cnt > 0)
        out[fill] = acc[fill] / cnt[fill][:, None]; m = m & ~fill
    # add parchment-like noise from surroundings
    return out

def main(src, wd, dst, preview=False):
    v = VMD(open(src, 'rb').read()); W, H = v.width, v.height
    z = np.load(f'{wd}/frames.npz'); idx, pals, bis = z['idx'], z['pals'], z['bis']
    C = np.asarray(Image.open(f'{wd}/clean.png')).astype(np.float32)
    allc = {c['id']: c for c in json.load(open(f'{wd}/captions.json'))}
    tr = json.load(open(f'{wd}/it.json'))
    caps = []
    for key, val in tr.items():
        if key.startswith('_'): continue
        if isinstance(val, str): val = {'it': val}
        c = dict(allc[int(key)]); c['fixed'] = 'frames' in val; c.update(val); c['_alpha0'] = dict(val.get('frames', {})); caps.append(c)
    N = len(idx)
    # per caption style from original best frame
    def dil(m, n=1):
        for _ in range(n):
            o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; m = o
        return m
    for c in caps:
        x0, y0, x1, y1 = c['box']; k = c['best']
        R = pals[k][idx[k]][y0:y1 + 1, x0:x1 + 1].astype(np.float32)
        Y = yellowness(R).astype(bool)
        c['color'] = np.median(R[Y], 0) if Y.any() else np.array([235, 215, 90.])
        dark = np.zeros_like(Y); dark[1:, 1:] = Y[:-1, :-1]; dark &= ~Y
        c['shadow'] = np.median(R[dark], 0) * 0.6 if dark.any() else np.array([30, 20, 10.])
        m = np.zeros((H, W), bool)
        mm = np.load(f"{wd}/crops/m{c['id']:03d}.npy").astype(bool)
        if 'mbox' in c:   # manual box: take yellow pixels of best frame inside it
            bx = c['mbox']; m[bx[1]:bx[3] + 1, bx[0]:bx[2] + 1] = yellowness(pals[k][idx[k]][bx[1]:bx[3] + 1, bx[0]:bx[2] + 1]).astype(bool)
        m[y0:y1 + 1, x0:x1 + 1] |= mm
        c['tmask'] = m.copy()
        for kr in c.get('keep', []):
            m[kr[1]:kr[3] + 1, kr[0]:kr[2] + 1] = False
        e = m.copy(); e[1:, 1:] |= m[:-1, :-1]; e[2:, 2:] |= m[:-2, :-2]; e[3:, 3:] |= m[:-3, :-3]
        e = dil(e, 1)
        for kr in c.get('keep', []):
            e[kr[1]:kr[3] + 1, kr[0]:kr[2] + 1] = False
        c['emask'] = e
        # rows of text -> line count / layout
        rows = np.nonzero(m.any(1))[0]; bands = []; prev = -5
        for r in rows:
            if r - prev > 2: bands.append([r, r])
            else: bands[-1][1] = r
            prev = r
        c['nlines'] = max(1, len(bands))
        c['pitch'] = c.get('pitch', 17 if len(bands) < 2 else int(round((bands[-1][0] - bands[0][0]) / (len(bands) - 1))))
        c['size'] = c.get('size', 16)
        ys, xs = np.nonzero(m); bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
        if 'tbox' not in c:
            if by0 > 235:
                c['tbox'] = [42, by0, 404, by1 + 1]; c.setdefault('align', 'center'); c.setdefault('valign', 'bottom')
            elif not c.get('over_pic') and bx1 < 240:
                c['tbox'] = [min(bx0, 50), by0, max(bx1, 226), 302]; c.setdefault('align', 'left')
            else:
                c['tbox'] = [bx0, by0, bx1, 302]; c.setdefault('align', 'left')
        if 'indent' not in c and len(bands) > 1:
            fx = np.nonzero(m[bands[0][0]:bands[0][1] + 1].any(0))[0].min()
            c['indent'] = int(fx - bx0) if fx - bx0 > 5 and c.get('align') == 'left' else 0
    Cl = C.mean(2); allm = np.zeros((H, W), bool)
    for c in caps: allm |= c['tmask']
    gsel = (Cl > 80) & ~allm
    _g = {}
    def gk(k):
        if k not in _g:
            Fl = pals[k][idx[k]].mean(2)
            _g[k] = float(np.clip(np.median(Fl[gsel] / Cl[gsel]), 0.02, 1.5))
        return _g[k]
    for c in caps:
        k = c['best']; tm = c['tmask']
        for kr in c.get('keep', []): tm[kr[1]:kr[3] + 1, kr[0]:kr[2] + 1] = False
        c['D'] = pals[k][idx[k]][tm].astype(np.float32) / gk(k) - C[tm]
        ks = [int(x) for x in c['frames']]; c['det'] = ks; c['span'] = (min(ks) - 6, max(ks) + 6)
    def alphas(k):
        cand = [c for c in caps if ((str(k) in c['frames']) if c.get('fixed') else (c['span'][0] <= k <= c['span'][1]))]
        if not cand: return {}
        U = np.zeros((H, W), bool)
        for c in cand: U |= c['tmask']
        g = gk(k)
        F = pals[k][idx[k]][U].astype(np.float32) / g - C[U]
        A = []
        for c in cand:
            col = np.zeros((U.sum(), 3), np.float32); sel = c['tmask'][U]; col[sel] = c['D']; A.append(col.reshape(-1))
        A = np.stack(A, 1); sol = np.linalg.lstsq(A, F.reshape(-1), rcond=None)[0]
        res = {}
        for c, a in zip(cand, sol):
            if k == c['best']: a = 1.0
            if c.get('alpha_manual'):
                res[c['id']] = float(c['_alpha0'][str(k)]); continue
            if c.get('fixed'):
                res[c['id']] = round(float(min(max(a, 0.1), 1.0)) if k != c['best'] else 1.0, 2); continue
            if k != c['best'] and a > 0.06:
                tm = c['tmask']; Fk = pals[k][idx[k]][tm].astype(np.float32) / g - C[tm]
                x = (Fk - Fk.mean(0)).reshape(-1); y = (c['D'] - c['D'].mean(0)).reshape(-1)
                corr = float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-6))
                if os.environ.get('DBG'): print('  ', k, c['id'], round(float(a), 2), 'corr', round(corr, 2))
                ring = c['emask'] & ~c['tmask']
                bgm = float((np.abs(pals[k][idx[k]][ring].astype(np.float32) / g - C[ring]).sum(1) < 45).mean())
                ks = c['det']; near = min(ks) - 3 <= k <= max(ks) + 3
                if corr < 0.35 and not (near and (bgm > 0.6 or corr > 0.22)): continue
            if a > 0.06: res[c['id']] = round(float(min(a, 1.0)), 2)
        return res
    desired = []; prev_orig = None; prev_des = None; prev_key = None
    for k in range(N):
        orig = idx[k]; out = orig.copy(); pal = pals[k]
        al_k = alphas(k)
        active = [c for c in caps if c['id'] in al_k]
        for c in active: c['frames'][str(k)] = al_k[c['id']]
        if os.environ.get('DBG'): print(k, al_k)
        if not active:
            desired.append(out); prev_orig = orig; prev_des = out; prev_key = None; continue
        for c in active:
            if 'layer' not in c:
                a, sh, bb = text_layer(c['it'], c['tbox'], c.get('align', 'left'), c['size'], W, H,
                                       c['color'], c['shadow'], c['pitch'], c.get('indent', 0), c.get('valign', 'top'))
                c['layer'] = (a, sh); c['nmask'] = (a > 0.01) | (sh > 0.01)
        key = tuple((c['id'], c['frames'][str(k)]) for c in active)
        change = np.zeros((H, W), bool)
        for c in active: change |= c['emask'] | c['nmask']
        if prev_key == key and (orig[change] == prev_orig[change]).all():
            out[change] = prev_des[change]
        else:
            R = pal[orig].astype(np.float32)
            ys, xs = np.nonzero(change); Y0, Y1, X0, X1 = ys.min(), ys.max(), xs.min(), xs.max()
            ring = np.zeros_like(change); ring[max(0, Y0 - 6):Y1 + 7, max(0, X0 - 6):X1 + 7] = True; ring &= ~dil(change, 2)
            cr = C[ring]; rr = R[ring]
            g0 = gk(k)
            ok = np.abs(rr / g0 - cr).sum(1) < 60
            gain = (rr[ok].mean(0) + 1) / (cr[ok].mean(0) + 1) if ok.sum() > 30 else np.full(3, g0, np.float32)
            B = R.copy()
            for c in active:
                e = c['emask']
                if c.get('over_pic'):
                    B[e] = inpaint(B, e)[e]
                else:
                    B[e] = (C * gain)[e]
            O = B
            for c in active:
                a, sh = c['layer']; al = float(c['frames'][str(k)])
                sh_ = (sh * al)[..., None]; a_ = (a * al)[..., None]
                O = O * (1 - sh_ * 0.85) + (c['shadow'] * gain) * sh_ * 0.85
                O = O * (1 - a_) + (c['color'] * gain) * a_
            O = np.clip(O, 0, 255)
            out[change] = quantize(O[change][None], pal)[0]
        desired.append(out); prev_orig = orig; prev_des = out; prev_key = key
    if preview:
        os.makedirs(f'{wd}/preview', exist_ok=True)
        for k in range(N):
            Image.fromarray(pals[k][desired[k]]).save(f'{wd}/preview/{k:03d}.png')
    # re-encode
    frames = {int(bis[k]): (desired[k].tobytes(), k) for k in range(N)}
    prev = bytes(W * H); nb = []; maxv = 0
    for bi, (r6, chunks) in enumerate(v.blocks):
        nc = []
        for rec, payload in chunks:
            if rec[0] == 2 and payload:
                fr, k = frames[bi]
                palb = payload[:770] if rec[15] & 2 else None
                r = encode_chunk(prev, fr, W, H, rec, palb)
                if r is None:
                    r = (rec[:2] + b'\0' * 4 + rec[6:], b'')
                nc.append(r); prev = fr; maxv = max(maxv, len(r[1]))
            else:
                nc.append((rec, payload))
        nb.append((r6, nc))
    import struct
    struct.pack_into('<I', v.header, 796, max(maxv, struct.unpack_from('<I', v.header, 796)[0]))
    write(v, nb, dst)
    v2 = VMD(open(dst, 'rb').read())
    chk = all(fr == desired[i].tobytes() for i, (bi, fr, pal) in enumerate(v2.decode()))
    print('written', dst, 'verify', chk, 'max video chunk', maxv)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], '--preview' in sys.argv)
