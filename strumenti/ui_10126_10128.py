# 10126 / 10128: option buttons on parchment (small gothic) - text drawn with the game's gothic font 501
exec(open('/home/aitus/antara-ita/tools/ui_parch.py').read())
G = GenA(0.88, 1.0, 1.2); G.blur = 0.0
def run(N, spec):
    d, cs = view(N); out = {}
    for st in (0, 1):
        groups = {}
        for loop, lines in spec.items():
            c = cs[(loop, 0)]; groups.setdefault((c.w, c.h), []).append((loop, st))
        for loop, lines in spec.items():
            k = (loop, st); c = cs[k]
            box = (4, 4, c.w - 4, c.h - 4)
            keys = groups[(c.w, c.h)]
            colors = paper_colors(cs, keys)
            ls = []
            n = len(lines)
            for i, t in enumerate(lines):
                lb = (box[0], box[1] + (box[3] - box[1]) * i // n, box[2], box[1] + (box[3] - box[1]) * (i + 1) // n)
                base, xc = orig_line(cs[(loop, 0)], lb)
                ls.append((toks(t, None, G, 4), base, c.w / 2))
            out[k] = redo_cel(cs, k, box, ls, keys + [(l, s) for l in spec for s in (0, 1) if (cs[(l, s)].w, cs[(l, s)].h) == (c.w, c.h)], colors, gap=-2)
    write_view(N, d, out)
    save_sheet(SCR + 'chk_%d.png' % N, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 3)
run(10126, {0: ['Piccolo'], 1: ['Medio'], 2: ['Grande'], 3: ['Piccolo'], 4: ['Medio'], 5: ['Grande'], 9: ['Pagina', 'successiva']})
run(10128, {10: ['Pagina', 'precedente'], 11: ['Ripristina'], 12: ['Fatto']})
