"""Helpers to rebuild text on SCI32 view cels (gothic button text) using glyphs cut from the originals.
Use: exec(open('tools/ui_text.py').read())"""
import sys, os, struct
_D = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else '/home/aitus/antara-ita/tools'
_D = '/home/aitus/antara-ita/tools'
sys.argv = ['x']
exec(open(_D + '/sci.py').read()); exec(open(_D + '/gfx.py').read()); exec(open(_D + '/viewpatch.py').read())
exec(open(_D + '/font.py').read())
RES = read_map(GAME + '/resmap.001'); VOL = open(GAME + '/ressci.001', 'rb').read()
PAL = parse_pal(load(11, 999, RES, VOL))

class Cel:
    def __init__(s, d, ch):
        s.ch = ch; s.w, s.h, s.ox, s.oy, s.skip, s.comp, px = decode_cel(d, ch)
        s.px = [list(px[y*s.w:(y+1)*s.w]) for y in range(s.h)]
    def flat(s): return bytes(v for r in s.px for v in r)
    def copy(s):
        c = Cel.__new__(Cel); c.__dict__.update(s.__dict__); c.px = [r[:] for r in s.px]; return c

def view(n):
    d = bytearray(load(0, n, RES, VOL)); cs = {}
    for l, c, ch, m in view_cels(d):
        if not m: cs[(l, c)] = Cel(d, ch)
    return d, cs

def lum(i):
    r, g, b = PAL[i]; return 0.3*r + 0.59*g + 0.11*b

def segments(mask, x0, x1, y0, y1):
    """columns runs with ink between x0..x1 (mask[y][x] bool)"""
    cols = [any(mask[y][x] for y in range(y0, y1)) for x in range(x0, x1)]
    segs = []; x = 0
    while x < len(cols):
        if cols[x]:
            s = x
            while x < len(cols) and cols[x]: x += 1
            segs.append((x0+s, x0+x))
        else: x += 1
    return segs

def rows_runs(mask, x0, x1, y0, y1):
    rows = [any(mask[y][x] for x in range(x0, x1)) for y in range(y0, y1)]
    out = []; y = 0
    while y < len(rows):
        if rows[y]:
            s = y
            while y < len(rows) and rows[y]: y += 1
            out.append((y0+s, y0+y))
        else: y += 1
    return out

def interior(cel, frac=0.6):
    """inner box of a framed button: between long horizontal/vertical frame lines nearest the centre"""
    w, h = cel.w, cel.h; sk = cel.skip
    longr = [sum(1 for v in cel.px[y] if v != sk) > frac*w for y in range(h)]
    longc = [sum(1 for y in range(h) if cel.px[y][x] != sk) > frac*h for x in range(w)]
    cy, cx = h//2, w//2
    top = max([y for y in range(cy) if longr[y]], default=-1) + 1
    bot = min([y for y in range(cy, h) if longr[y]], default=h)
    lef = max([x for x in range(cx) if longc[x]], default=-1) + 1
    rig = min([x for x in range(cx, w) if longc[x]], default=w)
    return lef, top, rig, bot

def save_sheet(path, pairs, scale=2):
    """pairs: list of (label, celA, celB) -> side by side image"""
    from PIL import Image, ImageDraw
    ims = []
    for lab, a, b in pairs:
        ia = to_img((a.w, a.h, 0, 0, a.skip, 0, a.flat()), PAL)
        ib = to_img((b.w, b.h, 0, 0, b.skip, 0, b.flat()), PAL)
        ims.append((lab, ia, ib))
    W = max(ia.width + ib.width + 8 for _, ia, ib in ims)
    H = sum(max(ia.height, ib.height) + 12 for _, ia, ib in ims)
    sh = Image.new('RGB', (W, H), (40, 40, 40)); dr = ImageDraw.Draw(sh); y = 0
    for lab, ia, ib in ims:
        dr.text((0, y), lab, fill=(255, 255, 0)); y += 11
        sh.paste(ia, (0, y)); sh.paste(ib, (ia.width + 8, y)); y += max(ia.height, ib.height) + 1
    sh = sh.resize((W*scale, H*scale), 0); sh.save(path)

def write_view(n, d, cels):
    """cels: dict key->Cel (modified). writes build/views and game/resource; returns check list"""
    d = bytearray(d)
    for k, c in cels.items(): set_cel(d, c.ch, c.w, c.h, c.flat())
    for p in ['/home/aitus/antara-ita/build/views/%d.v56' % n, '/home/aitus/antara-ita/game/resource/%d.v56' % n]:
        save_patch(p, d)
    # verify
    raw = open('/home/aitus/antara-ita/build/views/%d.v56' % n, 'rb').read()[len(HDR):]
    for k, c in cels.items():
        cc = decode_cel(raw, c.ch)
        assert bytes(cc[6]) == c.flat() and cc[:5] == (c.w, c.h, c.ox, c.oy, c.skip), k
    return raw

class Glyph:
    def __init__(s, rows, base):
        # strip empty columns
        w = len(rows[0]) if rows else 0
        used = [x for x in range(w) if any(r[x] is not None for r in rows)]
        if used:
            a, b = used[0], used[-1] + 1; rows = [r[a:b] for r in rows]
        s.rows = rows; s.base = base; s.h = len(rows); s.w = len(rows[0]) if rows else 0
    def recolor(s, m):
        return Glyph([[m.get(v, v) if v is not None else None for v in r] for r in s.rows], s.base)
    def hflip(s): return Glyph([r[::-1] for r in s.rows], s.base)

def cut(cel, x0, x1, y0, y1, base, ink=None, keep=None):
    """glyph from cel columns x0..x1, rows y0..y1; base = baseline row in cel (row just below x-height letters).
    ink: set of colour indices counted as ink (default: anything not skip). keep(x,y)->bool optional extra filter"""
    rows = []
    for y in range(y0, y1):
        r = []
        for x in range(x0, x1):
            v = cel.px[y][x]
            ok = v != cel.skip and (ink is None or v in ink) and (keep is None or keep(x, y))
            r.append(v if ok else None)
        rows.append(r)
    return Glyph(rows, base - y0)

def font_glyph(fnum, ch, color, base=10, bg=None):
    lo, h, g = parse_font(load(7, fnum, RES, VOL))
    w, gh, rows = g[ord(ch)]
    return Glyph([[color if v else None for v in r] for r in rows] or [[None]], base)

def line_width(glyphs, gaps):
    if not glyphs: return 0
    x = 0; mx = 0
    for i, g in enumerate(glyphs):
        mx = max(mx, x + g.w)
        x += g.w + (gaps[i] if i < len(gaps) else 0)
    return mx

def place(cel, glyphs, gaps, baseline, x=None, xc=None):
    """draw glyphs; gaps[i] = pixels between glyph i and i+1 (may be negative). x: left, or xc: centre"""
    W = line_width(glyphs, gaps)
    if x is None: x = int(round(xc - W / 2))
    for i, g in enumerate(glyphs):
        top = baseline - g.base
        for yy, r in enumerate(g.rows):
            for xx, v in enumerate(r):
                if v is None: continue
                X, Y = x + xx, top + yy
                assert 0 <= X < cel.w and 0 <= Y < cel.h, ('out of cel', X, Y)
                cel.px[Y][X] = v
        x += g.w + (gaps[i] if i < len(gaps) else 0)
    return W

def clear(cel, box, ink=None, fill=None):
    l, t, r, b = box
    for y in range(t, b):
        for x in range(l, r):
            v = cel.px[y][x]
            if v != cel.skip and (ink is None or v in ink): cel.px[y][x] = cel.skip if fill is None else fill

def text_glyphs(text, lib, space):
    """text -> (glyphs, gaps) using lib: char->Glyph; lib['_gap'] default gap, lib['_kern'] {'ab': delta}"""
    gl = []; gaps = []; prev = None; sp = 0
    for ch in text:
        if ch == ' ': sp += space; continue
        if gl: gaps.append(lib.get('_gap', 1) + sp + lib.get('_kern', {}).get(prev + ch, 0))
        gl.append(lib[ch]); prev = ch; sp = 0
    return gl, gaps

def components(mask):
    h = len(mask); w = len(mask[0]); lab = [[-1]*w for _ in range(h)]; comps = []
    for y in range(h):
        for x in range(w):
            if mask[y][x] and lab[y][x] < 0:
                st = [(x, y)]; lab[y][x] = len(comps); pts = []
                while st:
                    a, b = st.pop(); pts.append((a, b))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            X, Y = a+dx, b+dy
                            if 0 <= X < w and 0 <= Y < h and mask[Y][X] and lab[Y][X] < 0:
                                lab[Y][X] = len(comps); st.append((X, Y))
                comps.append(pts)
    return lab, comps

def cutc(cel, x0, x1, y0, y1, base, ink=None, maxw=None, inkfn=None):
    """component aware cut: whole components whose centre lies in [x0,x1); components wider than maxw
    (touching letters) are cut by columns"""
    if inkfn is None:
        inkfn = lambda v: v != cel.skip and (ink is None or v in ink)
    mask = [[inkfn(cel.px[y][x]) if y0 <= y < y1 else False for x in range(cel.w)] for y in range(cel.h)]
    lab, comps = components(mask)
    if maxw is None: maxw = x1 - x0 + 3
    sel = set()
    for i, pts in enumerate(comps):
        xs = [p[0] for p in pts]; cx = sum(xs) / len(xs)
        if max(xs) - min(xs) + 1 > maxw:
            sel.update(p for p in pts if x0 <= p[0] < x1)
        elif x0 <= cx < x1:
            sel.update(pts)
    if not sel: raise ValueError('empty glyph')
    a = min(p[0] for p in sel); b = max(p[0] for p in sel) + 1
    rows = [[cel.px[y][x] if (x, y) in sel else None for x in range(a, b)] for y in range(y0, y1)]
    return Glyph(rows, base - y0)

def clear_ink(cel, box, ink, reach=8):
    """remove ink pixels inside box; a pixel lying on a frame line (same non-ink colour found left and right
    within `reach`) gets that colour back, otherwise becomes transparent"""
    l, t, r, b = box
    hits = [(x, y) for y in range(t, b) for x in range(l, r) if cel.px[y][x] in ink]
    orig = [row[:] for row in cel.px]
    for x, y in hits:
        def look(dx):
            X = x + dx
            for _ in range(reach):
                if not (0 <= X < cel.w): return None
                v = orig[y][X]
                if v not in ink: return v
                X += dx
            return None
        a, c = look(-1), look(1)
        cel.px[y][x] = a if (a is not None and a == c and a != cel.skip) else cel.skip

def split_word(cel, box, cuts, core, inkfn=None, word=None):
    """Split the ink of a word into letters. cuts: x positions between letters. Core pixels (colour in `core`)
    are grouped into letters by component centre (wide components are cut by column); every other ink pixel
    goes to the letter of the nearest core pixel. Returns list of (glyph_rows_dict, x0) with absolute coords."""
    l, t, r, b = box
    if inkfn is None: inkfn = lambda v: v != cel.skip
    ink = {(x, y) for y in range(t, b) for x in range(l, r) if inkfn(cel.px[y][x])}
    cm = [[(x, y) in ink and cel.px[y][x] in core for x in range(cel.w)] for y in range(cel.h)]
    lab, comps = components(cm)
    bounds = [l] + list(cuts) + [r]
    def slot(x):
        for i in range(len(bounds) - 1):
            if bounds[i] <= x < bounds[i+1]: return i
        return len(bounds) - 2
    owner = {}
    for pts in comps:
        xs = [p[0] for p in pts]; cx = sum(xs) / len(xs)
        s0, s1 = slot(min(xs)), slot(max(xs))
        if s0 != s1 and not (max(xs) - min(xs) < 6):
            # wide component spanning letters: cut by column unless mostly in one slot
            cnt = {}
            for p in pts: cnt[slot(p[0])] = cnt.get(slot(p[0]), 0) + 1
            best = max(cnt, key=cnt.get)
            if cnt[best] >= 0.85 * len(pts):
                for p in pts: owner[p] = best
            else:
                for p in pts: owner[p] = slot(p[0])
        else:
            s = slot(cx)
            for p in pts: owner[p] = s
    # BFS from cores through ink
    from collections import deque
    q = deque(owner.keys())
    while q:
        p = q.popleft()
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            n = (p[0]+dx, p[1]+dy)
            if n in ink and n not in owner: owner[n] = owner[p]; q.append(n)
    for p in ink:
        if p not in owner: owner[p] = slot(p[0])
    out = [dict() for _ in range(len(bounds) - 1)]
    for p, s in owner.items(): out[s][p] = cel.px[p[1]][p[0]]
    return out

def mode_baseline(letters):
    from collections import Counter
    c = Counter(max(p[1] for p in L) + 1 for L in letters if L)
    return c.most_common(1)[0][0]

class Src:
    """letter from a source word: pixels (abs coords), with word id / index so that consecutive letters
    of the same source keep their original spacing"""
    def __init__(s, pix, base, wid, idx):
        s.pix = pix; s.base = base; s.wid = wid; s.idx = idx
        s.x0 = min(p[0] for p in pix); s.x1 = max(p[0] for p in pix) + 1
        s.w = s.x1 - s.x0

def word_letters(cel, box, cuts, core, text, wid, inkfn=None, base=None):
    L = split_word(cel, box, cuts, core, inkfn)
    letters = [ch for ch in text if ch != ' ']
    assert len(L) == len(letters), (text, len(L))
    if base is None: base = mode_baseline(L)
    return {i: (ch, Src(L[i], base, wid, i)) for i, ch in enumerate(letters)}, base

def mask_to_src(mask, base, core=112, edge=116, corner=119, wid=None):
    """core mask (set of (x,y)) -> outlined letter pixels in the 10120 button style"""
    pix = {p: core for p in mask}
    for (x, y) in mask:
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            n = (x+dx, y+dy)
            if n not in mask: pix[n] = edge
    if corner is not None:
        for (x, y) in mask:
            for dx, dy in ((1,1),(1,-1),(-1,1),(-1,-1)):
                n = (x+dx, y+dy)
                if n in pix: continue
                e = sum(1 for a, b in ((n[0]+1,n[1]),(n[0]-1,n[1]),(n[0],n[1]+1),(n[0],n[1]-1)) if pix.get((a, b)) == edge)
                if e >= 2: pix[n] = corner
    return Src(pix, base, wid, 0)

def font_mask(fnum, ch, sx, sy, thr=0.5, base_row=10):
    """scaled core mask of a glyph from an SCI bitmap font; returns (mask set, base)"""
    from PIL import Image
    lo, h, g = parse_font(load(7, fnum, RES, VOL))
    w, gh, rows = g[ord(ch)]
    im = Image.new('L', (w, h), 0)
    for y, r in enumerate(rows):
        for x, v in enumerate(r):
            if v: im.putpixel((x, y), 255)
    W, H = max(1, round(w * sx)), max(1, round(h * sy))
    im2 = im.resize((W, H), Image.BILINEAR)
    m = {(x, y) for y in range(H) for x in range(W) if im2.getpixel((x, y)) >= thr * 255}
    return m, round(base_row * sy)

def compose(cel, srcs, baseline, xc=None, x=None, gap=0, kern=None, draw=True, strong=(112,)):
    """draw a list of Src letters (None = space of width `space` given as int in list)"""
    kern = kern or {}
    pos = []; cx = 0; prev = None; sp = 0
    for s in srcs:
        if isinstance(s, int): sp += s; continue
        if prev is not None:
            if prev.wid is not None and s.wid == prev.wid and s.idx == prev.idx + 1 and sp == 0:
                cx = pos[-1][1] + (s.x0 - prev.x0)
            else:
                cx = pos[-1][1] + prev.w + gap + sp + kern.get((id(prev), id(s)), 0)
        pos.append((s, cx)); prev = s; sp = 0
    W = max(c + s.w for s, c in pos)
    if x is None: x = int(round(xc - W / 2))
    drawn = set()
    if draw:
        for s, c in pos:
            for (px, py), v in s.pix.items():
                X = x + c + px - s.x0; Y = baseline + py - s.base
                assert 0 <= X < cel.w and 0 <= Y < cel.h, ('out', X, Y)
                if cel.px[Y][X] in strong and v not in strong and (X, Y) in drawn: continue
                cel.px[Y][X] = v; drawn.add((X, Y))
    return W, x

def words_sheet(lib, path, scale=3):
    from PIL import Image, ImageDraw
    rows = []
    for text, (L, base) in lib['_words'].items():
        ys = [p[1] for s in L for p in s.pix]; y0, y1 = min(ys), max(ys) + 1
        W = sum(s.w + 4 for s in L) + 2
        im = Image.new('RGB', (W, y1 - y0 + 2), (255, 0, 255)); x = 1
        for s in L:
            for (px, py), v in s.pix.items(): im.putpixel((x + px - s.x0, py - y0 + 1), PAL[v])
            x += s.w + 4
        rows.append((text, im))
    W = max(i.width for _, i in rows); H = sum(i.height + 2 for _, i in rows)
    sh = Image.new('RGB', (W, H), (40, 40, 40)); y = 0
    for t, im in rows: sh.paste(im, (0, y)); y += im.height + 2
    sh.resize((W * scale, H * scale), 0).save(path)

def est_baseline(cel, box, inkfn, chunk=5):
    from collections import Counter
    l, t, r, b = box; c = Counter()
    for x0 in range(l, r, chunk):
        ys = [y for y in range(t, b) for x in range(x0, min(r, x0 + chunk)) if inkfn(cel.px[y][x])]
        if ys: c[max(ys) + 1] += 1
    return c.most_common(1)[0][0]

def ink_extent(cel, box, inkfn):
    l, t, r, b = box
    xs = [x for y in range(t, b) for x in range(l, r) if inkfn(cel.px[y][x])]
    return min(xs), max(xs) + 1

class Lib:
    def __init__(s): s.ch = {}; s.words = []
    def add_word(s, cel, box, cuts, core, text, only=None, word=True, inkfn=None, base=None):
        L, b = word_letters(cel, box, cuts, core, text, wid=(id(cel), text), inkfn=inkfn, base=base)
        seq = [L[i] for i in sorted(L)]
        if word: s.words.append(seq)
        for ch, src in seq:
            if only is None or ch in only: s.ch.setdefault(ch, src)
        return seq
    def tokens(s, text, space):
        """greedy: longest run of consecutive letters from one source word"""
        out = []; i = 0
        while i < len(text):
            if text[i] == ' ': out.append(space); i += 1; continue
            if text[i] == '|': out.append(2); i += 1; continue
            if text[i] == '~': out.append(1); i += 1; continue
            best = None
            for seq in s.words:
                letters = ''.join(c for c, _ in seq)
                for j in range(len(text), i + 1, -1):
                    sub = text[i:j]
                    if ' ' in sub or '|' in sub or '~' in sub: continue
                    k = letters.find(sub)
                    if k >= 0 and (best is None or len(sub) > len(best[0])):
                        best = (sub, [src for _, src in seq[k:k+len(sub)]])
                        break
            if best and len(best[0]) >= 2:
                out += best[1]; i += len(best[0])
            else:
                out.append(s.ch[text[i]]); i += 1
        return out

def with_accent(src, core=112, edge=116, corner=119, dx=0, rise=2):
    """grave accent above a lowercase letter (core+outline style)"""
    cores = [p for p, v in src.pix.items() if v == core]
    top = min(p[1] for p in cores)
    cx = (min(p[0] for p in cores) + max(p[0] for p in cores)) // 2 + dx
    y0 = top - rise - 4
    acc = {(cx-1, y0), (cx, y0), (cx, y0+1), (cx+1, y0+1), (cx+1, y0+2), (cx+2, y0+2)}
    a = mask_to_src(acc, 0, core, edge, corner)
    pix = dict(src.pix)
    for p, v in a.pix.items():
        if p not in pix: pix[p] = v
    s = Src(pix, src.base, None, 0); s.x0, s.x1, s.w = src.x0, src.x1, src.w
    return s

def scale_src(src, sx, sy, thr=0.5, core=112, **kw):
    """rescale a real letter: its core mask is resampled and re-outlined"""
    from PIL import Image
    cores = [p for p, v in src.pix.items() if v == core]
    x0 = min(p[0] for p in cores); y0 = min(p[1] for p in cores)
    w = max(p[0] for p in cores) - x0 + 1; h = max(p[1] for p in cores) - y0 + 1
    im = Image.new('L', (w + 2, h + 2), 0)
    for x, y in cores: im.putpixel((x - x0 + 1, y - y0 + 1), 255)
    W, H = round((w + 2) * sx), round((h + 2) * sy)
    im = im.resize((W, H), Image.BILINEAR)
    m = {(x, y) for y in range(H) for x in range(W) if im.getpixel((x, y)) >= thr * 255}
    base = round((src.base - 1 - y0 + 1) * sy) + 1   # base measured on the core (outline adds one row)
    return mask_to_src(m, base, **kw)

def z_mask(h, w, stroke=3):
    """plain blackletter-ish z core mask, h rows (x-height), w wide; base = h"""
    m = set()
    for x in range(1, w): m.add((x, 0))
    for x in range(0, w): m.add((x, 1))
    for x in range(0, w): m.add((x, h - 2))
    for x in range(0, w - 1): m.add((x, h - 1))
    for y in range(2, h - 2):
        t = (y - 2) / max(1, h - 5)
        cx = round((w - stroke) * (1 - t))
        for x in range(cx, cx + stroke): m.add((x, y))
    return m

# ---------------- parchment (anti-aliased black ink on textured paper) ----------------
def rgbL(c): return 0.3*c[0] + 0.59*c[1] + 0.11*c[2]

def bg_lum(cel, x, y, r=6, ink_thr=105):
    vals = sorted(rgbL(PAL[cel.px[yy][xx]]) for yy in range(max(0, y-r), min(cel.h, y+r+1))
                  for xx in range(max(0, x-r), min(cel.w, x+r+1)) if rgbL(PAL[cel.px[yy][xx]]) > ink_thr)
    return vals[len(vals)//2] if vals else 170

def alpha_map(cel, box, ink_lum=3, thr=0.12):
    """alpha (0..1) of black ink over paper inside box"""
    l, t, r, b = box; A = {}
    for y in range(t, b):
        for x in range(l, r):
            L = rgbL(PAL[cel.px[y][x]])
            if L > 125: continue
            bg = bg_lum(cel, x, y)
            a = (bg - L) / max(1, bg - ink_lum)
            if a > thr: A[(x, y)] = min(1.0, a)
    # drop isolated weak pixels (paper noise)
    keep = {}
    for p, a in A.items():
        if a >= 0.5 or any((p[0]+dx, p[1]+dy) in A and A[(p[0]+dx, p[1]+dy)] >= 0.5 for dx in (-1,0,1) for dy in (-1,0,1)):
            keep[p] = a
    # keep only connected blobs holding solid ink
    if keep:
        xs = [p[0] for p in keep]; ys = [p[1] for p in keep]
        x0, y0 = min(xs), min(ys)
        m = [[(x + x0, y + y0) in keep for x in range(max(xs) - x0 + 1)] for y in range(max(ys) - y0 + 1)]
        lab, comps = components(m)
        good = {}
        for cp in comps:
            pts = [(x + x0, y + y0) for x, y in cp]
            if sum(1 for q in pts if keep[q] >= 0.8) >= 3:
                for q in pts: good[q] = keep[q]
        keep = good
    return keep

class ASrc:
    """alpha letter: pix {(x,y): alpha}"""
    def __init__(s, pix, base, wid=None, idx=0):
        s.pix = pix; s.base = base; s.wid = wid; s.idx = idx
        s.x0 = min(p[0] for p in pix); s.x1 = max(p[0] for p in pix) + 1; s.w = s.x1 - s.x0

def split_alpha(A, cuts, l, r, core=0.75):
    """split alpha map into letters by core (alpha>=core) components and column cuts"""
    pts = set(A)
    corepts = {p for p in A if A[p] >= core}
    w = max(p[0] for p in A) + 2; h = max(p[1] for p in A) + 2
    mask = [[(x, y) in corepts for x in range(w)] for y in range(h)]
    lab, comps = components(mask)
    bounds = [l] + list(cuts) + [r]
    def slot(x):
        for i in range(len(bounds) - 1):
            if bounds[i] <= x < bounds[i+1]: return i
        return len(bounds) - 2
    owner = {}
    for cp in comps:
        xs = [p[0] for p in cp]
        cnt = {}
        for p in cp: cnt[slot(p[0])] = cnt.get(slot(p[0]), 0) + 1
        best = max(cnt, key=cnt.get)
        if cnt[best] >= 0.85 * len(cp):
            for p in cp: owner[p] = best
        else:
            for p in cp: owner[p] = slot(p[0])
    from collections import deque
    q = deque(owner)
    while q:
        p = q.popleft()
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            n = (p[0]+dx, p[1]+dy)
            if n in pts and n not in owner: owner[n] = owner[p]; q.append(n)
    for p in pts:
        if p not in owner: owner[p] = slot(p[0])
    out = [dict() for _ in range(len(bounds) - 1)]
    for p, s in owner.items(): out[s][p] = A[p]
    return out

class ALib(Lib):
    def add(s, cel, box, cuts, text, only=None, word=True, base=None, core=0.75):
        A = alpha_map(cel, box)
        L = split_alpha(A, cuts, box[0], box[2], core)
        letters = [ch for ch in text if ch != ' ']
        assert len(L) == len(letters), (text, len(L))
        assert all(L), (text, [len(x) for x in L])
        if base is None:
            from collections import Counter
            base = Counter(max(p[1] for p in x if x[p] > 0.5) + 1 for x in L).most_common(1)[0][0]
        seq = [(ch, ASrc(L[i], base, (id(cel), text, box), i)) for i, ch in enumerate(letters)]
        if word: s.words.append(seq)
        for ch, src in seq:
            if only is None or ch in only: s.ch.setdefault(ch, src)
        return seq

def font_alpha(fnum, ch, sx, sy, gamma=1.0):
    from PIL import Image
    lo, h, g = parse_font(load(7, fnum, RES, VOL))
    w, gh, rows = g[ord(ch)]
    im = Image.new('L', (w + 2, h + 2), 0)
    for y, r in enumerate(rows):
        for x, v in enumerate(r):
            if v: im.putpixel((x + 1, y + 1), 255)
    W, H = round((w + 2) * sx), round((h + 2) * sy)
    im = im.resize((W, H), Image.BILINEAR)
    pix = {(x, y): min(1.0, (im.getpixel((x, y)) / 255) ** gamma * 1.15) for y in range(H) for x in range(W) if im.getpixel((x, y)) > 25}
    return ASrc(pix, round(11 * sy))

def accent_alpha(src, dx=0, rise=2, grave=True):
    ys = [p[1] for p, a in src.pix.items() if a > 0.6]; xs = [p[0] for p, a in src.pix.items() if a > 0.6]
    top = min(ys); cx = (min(xs) + max(xs)) // 2 + dx; y0 = top - rise - 3
    acc = {(cx-1, y0): 1, (cx, y0): .6, (cx, y0+1): 1, (cx+1, y0+1): .6, (cx+1, y0+2): 1, (cx-1, y0+1): .3, (cx+2, y0+2): .3}
    pix = dict(src.pix)
    for p, a in acc.items(): pix[p] = max(pix.get(p, 0), a)
    s = ASrc(pix, src.base, None, 0); s.x0, s.x1, s.w = src.x0, src.x1, src.w
    return s

def compose_alpha(srcs, gap=0):
    """-> dict {(x,y): alpha} relative to (0, baseline) ; width"""
    pos = []; prev = None; sp = 0
    for s in srcs:
        if isinstance(s, int): sp += s; continue
        if prev is None: cx = 0
        elif prev.wid is not None and s.wid == prev.wid and s.idx == prev.idx + 1 and sp == 0:
            cx = pos[-1][1] + (s.x0 - prev.x0)
        else: cx = pos[-1][1] + prev.w + gap + sp
        pos.append((s, cx)); prev = s; sp = 0
    A = {}
    for s, c in pos:
        for (px, py), a in s.pix.items():
            k = (c + px - s.x0, py - s.base); A[k] = max(A.get(k, 0), a)
    W = max(c + s.w for s, c in pos)
    return A, W

def erase_paper(cel, mask, donors, interior, r=5):
    """replace masked pixels with paper from donor cels at the same position, choosing the donor whose
    surroundings best match this cel's own unmasked surroundings (fallback: vertical shift of self)"""
    l, t, b_r, b = interior
    orig = [row[:] for row in cel.px]
    def lmean(c, m, x, y):
        v = [rgbL(PAL[c.px[yy][xx]]) for yy in range(max(0, y-r), min(c.h, y+r+1))
             for xx in range(max(0, x-r), min(c.w, x+r+1)) if (xx, yy) not in m]
        return sum(v) / len(v) if v else None
    cache = {}
    for (x, y) in mask:
        key = (x // 3, y // 3)
        if key not in cache:
            me = lmean(cel, mask, x, y)
            best = None
            for i, (dc, dm) in enumerate(donors):
                if dc.w != cel.w or dc.h != cel.h: continue
                dmn = lmean(dc, dm, x, y)
                if me is None or dmn is None: continue
                sc = abs(dmn - me)
                if best is None or sc < best[0]: best = (sc, i)
            cache[key] = best[1] if best else None
        v = None
        order = ([cache[key]] if cache[key] is not None else []) + list(range(len(donors)))
        for i in order:
            dc, dm = donors[i]
            if dc.w == cel.w and dc.h == cel.h and (x, y) not in dm: v = dc.px[y][x]; break
        if v is None:
            for k in range(1, 30):
                for yy in (y - k, y + k):
                    if t <= yy < b and (x, yy) not in mask: v = orig[yy][x]; break
                if v is not None: break
        if v is not None: cel.px[y][x] = v

def paint_alpha(cel, A, ox, oy, colors, ink=(0, 0, 9)):
    """blend ink over the current paper; colours restricted to `colors` (palette indices)"""
    cols = [(i, PAL[i]) for i in colors]
    for (x, y), a in A.items():
        X, Y = ox + x, oy + y
        if not (0 <= X < cel.w and 0 <= Y < cel.h): raise ValueError(('out', X, Y))
        bg = PAL[cel.px[Y][X]]
        t = tuple(bg[i] * (1 - a) + ink[i] * a for i in range(3))
        cel.px[Y][X] = min(cols, key=lambda c: sum((c[1][i] - t[i]) ** 2 for i in range(3)))[0]
