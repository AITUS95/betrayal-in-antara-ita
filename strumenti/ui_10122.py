# 10122: save/load screen buttons (gothic outlined like 10120 small buttons) - text from font 501 + outline
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
N = 10122; d, cs = view(N); out = {}
TXT = {112, 116, 119, 118, 1}
inkT = lambda v: v in TXT
def src(ch): return mask_to_src(font_mask(501, ch, 1.05, 1.1, 0.5)[0], 12)
BOX = (5, 5, 115, 21)
for loop, text in [(0, 'Salva'), (1, 'Elimina'), (2, 'Fatto'), (3, 'Carica')]:
    c0 = cs[(loop, 0)].copy()
    base = est_baseline(c0, BOX, inkT); x0, x1 = ink_extent(c0, BOX, inkT)
    clear_ink(c0, (4, 3, 116, 22), TXT)
    before = [r[:] for r in c0.px]
    toks = [4 if ch == ' ' else src(ch) for ch in text]
    W, x = compose(c0, toks, base, xc=(x0 + x1) / 2, gap=-1)
    print(loop, text, W, x, base)
    pix = {(x, y): c0.px[y][x] for y in range(c0.h) for x in range(c0.w) if c0.px[y][x] != before[y][x]}
    out[(loop, 0)] = c0
    for cel in (1, 2):
        k = (loop, cel)
        if k not in cs: continue
        c = cs[k].copy(); dis = any(v == 168 for r in c.px for v in r)
        clear_ink(c, (4, 3, 116, 22), {168} if dis else TXT)
        for (x, y), v in pix.items(): c.px[y][x] = 168 if dis else v
        out[k] = c
write_view(N, d, out)
save_sheet('/tmp/claude-1000/s/880867585149/scratchpad/agUI/chk_%d.png' % N, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 3)
