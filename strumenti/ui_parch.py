# shared code for parchment buttons (10124 / 10126 / 10128)
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
SCR = '/tmp/claude-1000/s/880867585149/scratchpad/agUI/'

def ink_mask(c, box):
    A = alpha_map(c, box, thr=0.06)
    m = set()
    for (x, y) in A:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): m.add((x+dx, y+dy))
    l, t, r, b = box
    return {p for p in m if l <= p[0] < r and t <= p[1] < b}

def paper_colors(cs, keys):
    s = set()
    for k in keys:
        for r in cs[k].px: s.update(r)
    return s

class GenA:
    """alpha letters generated from font 501"""
    def __init__(s, sx, sy, gamma=1.0, blur=0.0): s.a = (sx, sy, gamma); s.blur = blur; s.cache = {}
    def get(s, ch):
        if ch not in s.cache:
            if ch in 'àèìòù':
                base = {'à': 'a', 'è': 'e', 'ì': 'i', 'ò': 'o', 'ù': 'u'}[ch]
                s.cache[ch] = accent_alpha(s.get(base))
            else:
                g = despeck(font_alpha(501, ch, *s.a))
                if s.blur: g = soften(g, s.blur)
                s.cache[ch] = g
        return s.cache[ch]

def soften(src, k):
    pix = {}
    for (x, y), a in src.pix.items():
        pix[(x, y)] = max(pix.get((x, y), 0), a)
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            n = (x+dx, y+dy); pix[n] = max(pix.get(n, 0), a * k)
    s = ASrc(pix, src.base); return s

def toks(text, lib, gen, space, prefer_gen=''):
    out = []
    if lib is None:
        for ch in text: out.append(space if ch == ' ' else gen.get(ch))
        return out
    # greedy runs from lib words, fallback lib letter, fallback generated
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == ' ': out.append(space); i += 1; continue
        best = None
        if ch not in prefer_gen:
            for seq in lib.words:
                letters = ''.join(c for c, _ in seq)
                for j in range(len(text), i + 1, -1):
                    sub = text[i:j]
                    if ' ' in sub or any(c in prefer_gen for c in sub): continue
                    k = letters.find(sub)
                    if k >= 0:
                        if best is None or len(sub) > len(best[0]): best = (sub, [src for _, src in seq[k:k+len(sub)]])
                        break
        if best and len(best[0]) >= 2: out += best[1]; i += len(best[0]); continue
        out.append(lib.ch[ch] if (ch in lib.ch and ch not in prefer_gen) else gen.get(ch)); i += 1
    return out

def redo_cel(cs, k, box, lines, donors_keys, colors, gap=0):
    """lines: [(token list, baseline, xc)]"""
    c = cs[k].copy()
    m = ink_mask(cs[k], box)
    donors = [(cs[dk], ink_mask(cs[dk], box)) for dk in donors_keys if dk != k]
    erase_paper(c, m, donors, box)
    for tl, base, xc in lines:
        A, W = compose_alpha(tl, gap)
        x0 = int(round(xc - W / 2))
        if x0 < box[0] or x0 + W > box[2]: print('  WARNING wide', k, W, box)
        paint_alpha(c, A, x0, base, colors)
        print('  ', k, 'w=%d x=%d..%d' % (W, x0, x0 + W))
    return c

def orig_line(c, box):
    A = alpha_map(c, box)
    from collections import Counter
    xs = [p[0] for p in A]
    cnt = Counter()
    for x0 in range(box[0], box[2], 5):
        ys = [p[1] for p, a in A.items() if x0 <= p[0] < x0 + 5 and a > 0.5]
        if ys: cnt[max(ys) + 1] += 1
    return cnt.most_common(1)[0][0], (min(xs) + max(xs) + 1) / 2

def despeck(src, minpix=4):
    pts = list(src.pix); xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = min(xs), min(ys)
    m = [[(x + x0, y + y0) in src.pix and src.pix[(x + x0, y + y0)] > 0.3 for x in range(max(xs) - x0 + 1)] for y in range(max(ys) - y0 + 1)]
    lab, comps = components(m)
    if len(comps) <= 1: return src
    drop = set()
    for cp in comps:
        if len(cp) < minpix: drop.update((x + x0, y + y0) for x, y in cp)
    if not drop: return src
    pix = {p: a for p, a in src.pix.items() if p not in drop}
    # remove faint halo left around dropped pixels
    pix = {p: a for p, a in pix.items() if a > 0.3 or any((p[0]+dx, p[1]+dy) in pix and pix[(p[0]+dx, p[1]+dy)] > 0.3 for dx in (-1,0,1) for dy in (-1,0,1))}
    s = ASrc(pix, src.base); return s
