# PIC 10124 / 10126 / 10128: gothic labels written on the book page / desk
exec(open('/home/aitus/antara-ita/tools/ui_parch.py').read())
from PIL import Image, ImageDraw
def load_pic(n):
    d = bytearray(load(1, n, RES, VOL)); ch = pic_cel_offset(d)
    return d, Cel(d, ch)
def blobs(c, region, thr=70, dx=9, dy=3):
    l, t, r, b = region
    dark = {(x, y) for y in range(t, b) for x in range(l, r) if rgbL(PAL[c.px[y][x]]) < thr}
    grow = set()
    for (x, y) in dark:
        for a in range(-dx, dx + 1):
            for e in range(-dy, dy + 1): grow.add((x + a, y + e))
    xs = [p[0] for p in grow]; ys = [p[1] for p in grow]; x0, y0 = min(xs), min(ys)
    m = [[(x + x0, y + y0) in grow for x in range(max(xs) - x0 + 1)] for y in range(max(ys) - y0 + 1)]
    lab, comps = components(m)
    out = []
    for cp in comps:
        pts = [(x + x0, y + y0) for x, y in cp if (x + x0, y + y0) in dark]
        if len(pts) < 15: continue
        out.append((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts) + 1, max(p[1] for p in pts) + 1, len(pts)))
    return sorted(out, key=lambda b: (b[1], b[0]))
if __name__ == '__main__':
    for n in (10124, 10126, 10128):
        d, c = load_pic(n)
        for b in blobs(c, (110, 40, 570, 420)): print(n, b)

ERASED = set()
GUTTER = True
DONOR_OFFS = [(0, d) for d in (-14, 14, -20, 20, -27, 27, -35, 35)] + [(d, 0) for d in (-45, 45, -70, 70)]
def erase_box(c, box, pad=2):
    l, t, r, b = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    A = set(alpha_map(c, (l, t, r, b), thr=0.06))
    A |= {(x, y) for y in range(t, b) for x in range(l, r) if rgbL(PAL[c.px[y][x]]) < 110}
    m = {(x + dx, y + dy) for (x, y) in A for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)}
    # light halo around the letters
    for (x, y) in list(A):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                q = (x + dx, y + dy)
                if q in m or not (l <= q[0] < r and t <= q[1] < b): continue
                mm = [rgbL(PAL[c.px[yy][xx]]) for yy in range(q[1] - 6, q[1] + 7, 3) for xx in range(q[0] - 6, q[0] + 7, 3)]
                mm.sort()
                if rgbL(PAL[c.px[q[1]][q[0]]]) > mm[len(mm) // 2] + 22: m.add(q)
    m = {p for p in m if l <= p[0] < r and t <= p[1] < b and not (GUTTER and 341 <= p[0] <= 353 and p[1] > 108)}
    h = b - t
    orig = [row[:] for row in c.px]
    cols = sorted({v for row in c.px for v in row if v != 255})
    cache = {}
    def near(rgb):
        k = tuple(int(v) // 3 for v in rgb)
        if k not in cache: cache[k] = min(cols, key=lambda i: sum((PAL[i][j] - rgb[j]) ** 2 for j in range(3)))
        return cache[k]
    def mean(x, y, R=5):
        acc = [0, 0, 0]; n = 0
        for yy in range(y - R, y + R + 1, 2):
            for xx in range(x - R, x + R + 1, 2):
                if 0 <= xx < c.w and 0 <= yy < c.h and (xx, yy) not in m:
                    p = PAL[orig[yy][xx]]; acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]; n += 1
        return [a / n for a in acc] if n else None
    tm = {}
    # low-frequency background by diffusion inpainting, texture = clamped residual from a nearby donor row
    L = {}
    for (x, y) in m:
        L[(x, y)] = None
    bg = {}
    def getrgb(x, y):
        if (x, y) in L: return L[(x, y)]
        return PAL[orig[y][x]]
    for it in range(60):
        newL = {}
        for (x, y) in m:
            acc = [0.0, 0.0, 0.0]; n = 0
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = getrgb(x + dx, y + dy)
                if q is not None: acc[0] += q[0]; acc[1] += q[1]; acc[2] += q[2]; n += 1
            newL[(x, y)] = [v / n for v in acc] if n else L[(x, y)]
        L.update(newL)
    def lm(x, y, R=3):
        acc = [0, 0, 0]; n = 0
        for yy in range(y - R, y + R + 1):
            for xx in range(x - R, x + R + 1):
                if 0 <= xx < c.w and 0 <= yy < c.h and (xx, yy) not in m:
                    p = PAL[orig[yy][xx]]; acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]; n += 1
        return [v / n for v in acc] if n else None
    for (x, y) in m:
        base = L[(x, y)]
        res = [0, 0, 0]
        for ox_, oy_ in DONOR_OFFS:
            xx, yy = x + ox_, y + oy_
            if not (6 <= yy < c.h - 6 and 6 <= xx < c.w - 6) or (xx, yy) in m or (xx, yy) in ERASED: continue
            if min(rgbL(PAL[orig[yy + e][xx + f]]) for e in (-3, 0, 3) for f in (-3, 0, 3)) < 110: continue
            mm = lm(xx, yy)
            if mm and abs(sum(mm) - sum(base)) < 60:
                sp = PAL[orig[yy][xx]]
                res = [max(-18, min(18, sp[j] - mm[j])) for j in range(3)]
                break
        c.px[y][x] = near([min(255, max(0, base[j] + res[j])) for j in range(3)])
    ERASED.update(m)
    return m

def draw_line(c, text, box, scale, colors, align="c", gap=-1, sy=None, ink=(0, 0, 9)):
    G = GENS.setdefault((scale, sy), GenA(scale, sy or scale * 1.05, 1.1))
    tl = toks(text, None, G, round(5 * scale))
    A, W = compose_alpha(tl, gap)
    ys = [p[1] for p in A]
    # vertical: centre x-height region on the box centre -> baseline
    hx = -min(ys)                     # rows above baseline
    base = round((box[1] + box[3]) / 2 + hx / 2 - 1)
    x0 = round((box[0] + box[2]) / 2 - W / 2) if align == 'c' else (box[0] if align == 'l' else box[2] - W)
    paint_alpha(c, A, x0, base, colors, ink=ink)
    return x0, x0 + W
GENS = {}

# big titles: real letters of the 10120 large buttons, rescaled as alpha
_L = None
def big_lib():
    global _L
    if _L is None:
        src = open('/home/aitus/antara-ita/tools/ui_10120.py').read().split('# ---------------- medium labels')[0]
        src = src.replace("N = 10120; d, cs = view(N); out = {}", "d, cs = view(10120); out = {}")
        g = {}
        exec(src, g)
        _L = g['LG']
    return _L
def draw_big(c, text, box, scale, colors, gap=-1):
    LGx = big_lib()
    sc = Cel.__new__(Cel); sc.w, sc.h, sc.skip = 400, 70, 255; sc.px = [[255] * 400 for _ in range(70)]
    W, x = compose(sc, LGx.tokens(text, 8), 50, x=5, gap=gap)
    amap = {112: 1.0, 1: 1.0, 118: 0.3, 116: 0.4, 119: 0.0}
    im = Image.new('L', (400, 70), 0)
    for y in range(70):
        for xx in range(400):
            v = sc.px[y][xx]
            if v != 255: im.putpixel((xx, y), int(255 * amap.get(v, 0.6)))
    bb = im.getbbox(); im = im.crop(bb)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    A = {(x_, y_): max(0.0, min(1.0, (im.getpixel((x_, y_)) / 255 - 0.35) * 2.6)) for y_ in range(im.height) for x_ in range(im.width) if im.getpixel((x_, y_)) > 70}
    x0 = round((box[0] + box[2]) / 2 - im.width / 2)
    base_y = round(box[3] - (50 - bb[1]) * 0 - im.height + (box[3] - box[1] - im.height) * 0)
    # vertical: align bottom of x-height (row 50 in scratch) with the original baseline = box[3] - descender guess
    y0 = round(box[1] + (box[3] - box[1]) / 2 - ((50 - bb[1]) * scale) / 2)
    paint_alpha(c, A, x0, y0, colors)
    return x0, x0 + im.width

def title_letters(c, box):
    """letters of an original title as alpha maps (absolute coords), left to right"""
    A = alpha_map(c, box, thr=0.12)
    pts = set(A)
    seen = set(); comps = []
    for p in sorted(pts):
        if p in seen: continue
        st = [p]; seen.add(p); cp = []
        while st:
            q = st.pop(); cp.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    r_ = (q[0] + dx, q[1] + dy)
                    if r_ in pts and r_ not in seen: seen.add(r_); st.append(r_)
        if len(cp) >= 4: comps.append(cp)
    # merge components overlapping in x (i dots)
    comps.sort(key=lambda cp: min(p[0] for p in cp))
    out = []
    for cp in comps:
        x0, x1 = min(p[0] for p in cp), max(p[0] for p in cp)
        if out:
            px0, px1 = out[-1][0], out[-1][1]
            ov = min(x1, px1) - max(x0, px0)
            if ov >= min(x1 - x0, px1 - px0) * 0.6:
                out[-1] = (min(px0, x0), max(px1, x1), out[-1][2] + cp); continue
        out.append((x0, x1, cp))
    return [({p: A[p] for p in cp}, x0, x1) for x0, x1, cp in out]

def gothic_z(top, xh, w):
    """blackletter-ish z as alpha, x-height xh rows starting at row `top` (absolute y), width w"""
    S = 4
    im = Image.new('L', (w * S, xh * S), 0); dr = ImageDraw.Draw(im)
    t = max(4, round(xh * 0.2)) * S          # stroke thickness
    W, H = w * S, xh * S
    dr.polygon([(0, S * 2), (S * 3, 0), (W - S, 0), (W - S, t), (S * 3, t), (0, t + S * 2)], fill=255)      # top bar, slanted start
    dr.polygon([(W - S - t * 1.1, t - 1), (W - S, t - 1), (t * 1.1, H - t + 1), (0, H - t + 1)], fill=255)  # diagonal
    dr.polygon([(0, H - t), (W - S * 3, H - t), (W, H - t - S * 2), (W, H - S * 2), (W - S * 3, H), (0, H)], fill=255)  # bottom bar
    im = im.resize((w, xh), Image.BOX)
    return {(x, top + y): min(1.0, im.getpixel((x, y)) / 255 * 1.15) for y in range(xh) for x in range(w) if im.getpixel((x, y)) > 40}

def draw_title_from_letters(c, box, order, colors, gap=3, z_w=20):
    L = title_letters(c, box)
    o = L[4][0]; ys = [p[1] for p in o]; top, bot = min(ys), max(ys)
    parts = []
    for k in order:
        if k == 'z': parts.append((gothic_z(top, bot - top + 1, z_w), 0, z_w - 1))
        else: parts.append(L[k])
    total = sum(x1 - x0 + 1 for _, x0, x1 in parts) + gap * (len(parts) - 1)
    erase_box(c, box[:2] + (box[2], box[3]), pad=1)
    cx = round((box[0] + box[2]) / 2 - total / 2); A = {}
    for a, x0, x1 in parts:
        for (x, y), v in a.items(): A[(x - x0 + cx, y)] = max(v, A.get((x - x0 + cx, y), 0))
        cx += x1 - x0 + 1 + gap
    paint_alpha(c, A, 0, 0, colors)

def norm_letter(a, x0, x1, top):
    """-> dict relative to (left=0, x-height top=0)"""
    return {(x - x0, y - top): v for (x, y), v in a.items() if v >= 0.3 or y - top < 21}, x1 - x0 + 1
def crop_letter(L, xa, xb, rows=None):
    a, w = L
    r = {(x - xa, y): v for (x, y), v in a.items() if xa <= x < xb and (rows is None or rows[0] <= y < rows[1])}
    return r, xb - xa
def rot180(L, xh):
    a, w = L
    return {(w - 1 - x, xh - 1 - y): v for (x, y), v in a.items() if 0 <= y < xh}, w
def paint_word(c, letters, x, top, colors, gap=2):
    A = {}
    for a, w in letters:
        for (px, py), v in a.items(): A[(px + x, py + top)] = max(v, A.get((px + x, py + top), 0))
        x += w + gap
    paint_alpha(c, A, 0, 0, colors)
    return x - gap
def word_width(letters, gap=2): return sum(w for _, w in letters) + gap * (len(letters) - 1)
