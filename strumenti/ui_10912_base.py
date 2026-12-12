# 10912 helpers: shared background, text = pixels differing from it
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
from collections import Counter
N = 10912; d, cs = view(N)
KEYS = sorted(cs)
W0, H0 = 240, 50
BG = [[Counter(cs[k].px[y][x] for k in KEYS).most_common(1)[0][0] for x in range(W0)] for y in range(H0)]
def tmask(c, y0, y1, x0=68):
    return {(x, y) for y in range(y0, y1) for x in range(x0, W0) if c.px[y][x] != BG[y][x]}
def colsegs(m, gap=1):
    xs = sorted({p[0] for p in m}); runs = []
    for x in xs:
        if runs and x <= runs[-1][1] + gap - 1: runs[-1][1] = x + 1
        else: runs.append([x, x + 1])
    return runs
