# 10150: number pad labels clear->azzera, cancel->annulla (sans; normal black, highlighted green with black edge, shifted 1px)
exec(open('/home/aitus/antara-ita/tools/ui_serif.py').read())
N = 10150; d, cs = view(N); out = {}
def ink_pos(c, st):
    sh = 1 if st else 0
    pos = set()
    for y in range(6 + sh, 18 + sh):
        for x in range(3, c.w - 3):
            v = c.px[y][x]
            if (st == 0 and v == 1) or (st == 1 and v == 191): pos.add((x, y))
    if st == 1:   # include the black edge next to green
        for (x, y) in list(pos):
            for dx, dy in ((-1, 0), (0, 1), (1, 0), (0, -1), (-1, 1)):
                if c.px[y + dy][x + dx] == 1 and 3 <= x + dx < c.w - 3: pos.add((x + dx, y + dy))
    return pos
for loop, text, sx in [(11, 'azzera', 0.85), (13, 'annulla', 0.8)]:
    o = cs[(loop, 0)]; T0 = ink_pos(o, 0)
    xs = [p[0] for p in T0]; ys = [p[1] for p in T0]
    xc = (min(xs) + max(xs) + 1) / 2; bot = max(ys)
    m = render_mask([text], 'LiberationSans-Bold.ttf', 10 if loop == 11 else 11, sx)[0]
    w = max(p[0] for p in m) + 1; h = max(p[1] for p in m) + 1
    # baseline: bottom of letters without descender; 'azzera'/'annulla' have none
    x0 = round(xc - w / 2); y0 = bot - h + 1
    print(loop, text, 'x', x0, x0 + w, '/', o.w)
    for st in (0, 1):
        k = (loop, st); c = cs[k].copy(); T = ink_pos(cs[k], st)
        donors = [cs[(l, st)] for (l, s) in cs if s == st and l != loop and cs[(l, s)].w == c.w]
        dT = [ink_pos(dc, st) for dc in donors]
        for (x, y) in T:
            v = None
            for dc, dt in zip(donors, dT):
                if (x, y) not in dt: v = dc.px[y][x]; break
            if v is None:
                for dx in range(1, 8):
                    for xx in (x - dx, x + dx):
                        if (xx, y) not in T and 0 <= xx < c.w: v = c.px[y][xx]; break
                    if v is not None: break
            c.px[y][x] = v
        sh = st
        P = {(x0 + a + sh, y0 + b + sh) for a, b in m}
        if st == 1:
            for (x, y) in P:
                for dx, dy in ((-1, 0), (0, 1), (-1, 1)):
                    q = (x + dx, y + dy)
                    if q not in P: c.px[q[1]][q[0]] = 1
        for (x, y) in P: c.px[y][x] = 1 if st == 0 else 191
        out[k] = c
write_view(N, d, out)
save_sheet(SCR + 'chk_10150.png', [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 5)
