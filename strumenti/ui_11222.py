# 11222: quest objective plaques (black gothic on shared parchment background)
exec(open('/home/aitus/antara-ita/tools/ui_parch.py').read())
from collections import Counter
N = 11222; d, cs = view(N); out = {}
KEYS = [(l, 0) for l in range(1, 19)]
W0, H0 = cs[(1, 0)].w, cs[(1, 0)].h
def _bg(x, y):
    cnt = Counter(cs[k].px[y][x] for k in KEYS)
    v, n = cnt.most_common(1)[0]
    return v
BG = [[_bg(x, y) for x in range(W0)] for y in range(H0)]
# where the majority is ink (text of many plaques overlapping), use the colour seen in plaques without ink there
def _fix():
    for y in range(H0):
        for x in range(W0):
            if rgbL(PAL[BG[y][x]]) < 95:
                cnt = Counter(cs[k].px[y][x] for k in KEYS if rgbL(PAL[cs[k].px[y][x]]) >= 95)
                if cnt: BG[y][x] = cnt.most_common(1)[0][0]
_fix()
ORIG = {1: 'Go to Panizo', 2: 'Take Aren to|Finch', 3: 'Go to Ticoro', 4: 'Visit the|Consort', 5: 'Return to|your room',
        6: 'Enter Shepherd|Headquarters', 7: "Find Kaelyn's|Father", 8: 'Kill all the|Wraiths', 9: 'Return to|Kaelyn\'s Father',
        10: 'Find the|Shepherd leader', 11: 'Join|Mercenaries', 12: 'Find the|Consort', 13: 'Join William|and Aren',
        14: 'Unravel the|Mystery', 15: 'Visit Castle|Sheffield', 16: 'Talk to|Sheffields', 17: 'Find Calvert|Bryce', 18: 'Summon Wraith'}
def alpha_exact(c):
    A = {}
    for y in range(H0):
        for x in range(W0):
            if c.px[y][x] == BG[y][x]: continue
            bl = rgbL(PAL[BG[y][x]]); L = rgbL(PAL[c.px[y][x]])
            a = (bl - L) / max(1, bl - 3)
            if a > 0.08: A[(x, y)] = min(1, a)
    return A
def segs_cols(A, y0, y1, thr=0.3):
    cols = sorted({x for (x, y), a in A.items() if y0 <= y < y1 and a >= thr})
    runs = []
    for x in cols:
        if runs and x == runs[-1][1]: runs[-1][1] = x + 1
        else: runs.append([x, x + 1])
    return runs
INFO = {}
for l, text in ORIG.items():
    c = cs[(l, 0)]; A = alpha_exact(c)
    rows = sorted({y for (x, y), a in A.items() if a > 0.3})
    lines_txt = text.split('|')
    INFO[l] = (A, lines_txt)
if __name__ == '__main__' and os.environ.get('PROBE'):
    for l, (A, lt) in INFO.items():
        ys = Counter(y for (x, y), a in A.items() if a > 0.3)
        print(l, lt, ''.join('#' if ys.get(y, 0) else '.' for y in range(H0)))
def line_rows(A):
    ys = sorted({y for (x, y), a in A.items() if a > 0.3})
    runs = []
    for y in ys:
        if runs and y <= runs[-1][1] + 1: runs[-1][1] = y + 1
        else: runs.append([y, y + 1])
    return runs
if __name__ == '__main__' and os.environ.get('PROBE2'):
    for l, (A, lt) in INFO.items():
        for (y0, y1), t in zip(line_rows(A), lt):
            for thr in (0.3, 0.5, 0.7):
                s = segs_cols(A, y0, y1, thr)
                print(l, repr(t), len(t.replace(' ', '')), thr, len(s), ' '.join('%d-%d' % tuple(r) for r in s))

NEW = {1: 'Vai a Panizo', 2: 'Porta Aren|da Finch', 3: 'Vai a Ticoro', 4: 'Visita il|Consorte', 5: 'Torna nella|tua stanza',
       6: 'Entra nel covo|dei Pastori', 7: 'Trova il padre|di Kaelyn', 8: 'Uccidi tutti|gli Spettri', 9: 'Torna dal padre|di Kaelyn',
       10: 'Trova il capo|dei Pastori', 11: 'Unisciti ai|mercenari', 12: 'Trova il|Consorte', 13: 'Unisciti a|William e Aren',
       14: 'Svela il|mistero', 15: 'Visita il castello|Sheffield', 16: 'Parla con gli|Sheffield', 17: 'Trova Calvert|Bryce', 18: 'Evoca uno Spettro'}
SX, SY = float(os.environ.get('SX', 1.3)), float(os.environ.get('SY', 1.35))
G = GenA(SX, SY, 1.1)
COLORS = paper_colors(cs, KEYS)
GENS = {}
if __name__ == '__main__' and not os.environ.get('PROBE') and not os.environ.get('PROBE2'):
    for l in range(1, 19):
        c = cs[(l, 0)].copy(); A, lt = INFO[l]
        for (x, y) in A:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= x+dx < W0 and 0 <= y+dy < H0: c.px[y+dy][x+dx] = BG[y+dy][x+dx]
        nl = NEW[l].split('|'); rows = line_rows(A)
        if len(nl) == 2 and len(rows) == 1: rows = [[5, 20], [26, 41]]
        if len(nl) == 1 and len(rows) == 2: rows = [[15, 33]]
        for t, (y0, y1) in zip(nl, rows):
            from collections import Counter as C2
            cnt = C2()
            for x0 in range(0, W0, 5):
                ys = [p[1] for p, a in A.items() if x0 <= p[0] < x0 + 5 and y0 <= p[1] < y1 and a > 0.5]
                if ys: cnt[max(ys) + 1] += 1
            base = cnt.most_common(1)[0][0] if cnt else y1 - 3
            for sx, gp in ((1.55, -1), (1.45, -1), (1.4, -2), (1.3, -2), (1.2, -2)):
                Gx = GENS.setdefault(sx, GenA(sx, SY, 1.1))
                tl = toks(t, None, Gx, round(5 * sx))
                Aa, W = compose_alpha(tl, gp)
                if W <= W0 - 8: break
            x0 = int(round(W0 / 2 - W / 2))
            if x0 < 3 or x0 + W > W0 - 3: print('WIDE', l, t, W)
            paint_alpha(c, Aa, x0, base, COLORS)
        out[(l, 0)] = c
    write_view(N, d, out)
    save_sheet(SCR + 'chk_%d.png' % N, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 2)
