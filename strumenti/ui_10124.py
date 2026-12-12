# 10124: difficulty / experience buttons on parchment
exec(open('/home/aitus/antara-ita/tools/ui_parch.py').read())
N = 10124; d, cs = view(N); out = {}
BOX = (4, 4, 124, 29)
L = ALib()
L.add(cs[(0, 0)], BOX, [42, 49, 59, 63, 74, 84, 91], 'Beginner')
L.add(cs[(1, 0)], BOX, [24, 34, 41, 48, 56, 70, 78, 88, 93, 101, 107], 'Intermediate')
L.add(cs[(2, 0)], BOX, [37, 48, 58, 66, 76, 84, 91], 'Advanced')
L.add(cs[(3, 0)], BOX, [51, 59, 69, 74, 82], 'Easier')
L.add(cs[(4, 0)], BOX, [47, 57, 65, 79, 88], 'Normal')
G = GenA(1.2, 1.25, 1.4)
T = {0: 'Principiante', 1: 'Intermedio', 2: 'Esperto', 3: 'Più facile', 4: 'Normale', 5: 'Più difficile', 6: 'Inizia partita'}
for st in (0, 1):
    keys = [(l, st) for l in range(7)]
    colors = paper_colors(cs, keys)
    for l in range(7):
        k = (l, st)
        base, xc = orig_line(cs[(l, 0)], BOX)
        tl = toks(T[l], L, G, 5, prefer_gen='Ppfzuù')
        gap = -1 if len(T[l]) > 11 else 0
        out[k] = redo_cel(cs, k, BOX, [(tl, base, 64)], keys, colors, gap=-1)
write_view(N, d, out)
save_sheet(SCR + 'chk_%d.png' % N, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 3)
