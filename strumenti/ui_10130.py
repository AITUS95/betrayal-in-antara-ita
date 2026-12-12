# 10130: chapter menu (gothic, single ink colour 112 on transparent)
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
N = 10130; d, cs = view(N); out = {}; I = {112}
P, E, C = cs[(0, 0)], cs[(10, 0)], cs[(1, 0)]
big = {
 'P': cutc(P, 15, 30, 12, 28, 24, I), 'r': cutc(P, 30, 35, 12, 28, 24, I), 'o': cutc(P, 35, 45, 12, 28, 24, I),
 'l': cutc(P, 45, 48, 12, 28, 24, I), 'g': cutc(P, 58, 68, 12, 28, 24, I),
 'E': cutc(E, 14, 29, 12, 28, 24, I), 'p': cutc(E, 29, 38, 12, 28, 24, I), 'i': cutc(E, 38, 42, 12, 28, 24, I),
}
big['_gap'] = 1
chap = {'C': cutc(C, 6, 16, 0, 15, 12, I), 'a': cutc(C, 24, 32, 0, 15, 12, I), 'p': cutc(C, 32, 40, 0, 15, 12, I),
        't': cutc(C, 40, 45, 0, 15, 12, I, maxw=4)}
def lit(text, xs=None):
    pass
# Prologue -> Prologo, Epilogue -> Epilogo
for k, word in [((0, 0), 'Prologo'), ((0, 1), 'Prologo'), ((10, 0), 'Epilogo'), ((10, 1), 'Epilogo')]:
    c = cs[k].copy(); clear_ink(c, (5, 6, 95, 32), I)
    gl, gaps = text_glyphs(word, big, 0)
    place(c, gl, gaps, 24, xc=50); out[k] = c
# Chapter n -> Capitolo n  (i, o, l from the Prologue/Epilogue face, same size)
lib = dict(big); lib.update(chap); lib['_gap'] = 0
lib['_kern'] = {}
for l in range(1, 10):
    c = cs[(l, 0)].copy()
    # digit: rightmost ink component
    m = [[v in I for v in r] for r in c.px]; lab, comps = components(m)
    dig = max(comps, key=lambda p: min(q[0] for q in p))
    dx0 = min(p[0] for p in dig); dx1 = max(p[0] for p in dig) + 1
    D = cutc(c, dx0, dx1, 0, 15, 12, I)
    clear_ink(c, (0, 0, c.w, c.h), I)
    gl, gaps = text_glyphs('Capitolo', lib, 0)
    gl.append(D); gaps.append(4)
    W = line_width(gl, gaps)
    place(c, gl, gaps, 12, x=max(0, (c.w - W) // 2)); out[(l, 0)] = c
    if l == 1: print('Capitolo width', W, c.w)
# small words from the game's own gothic bitmap font 501 (same face)
def f501(word, gap=0):
    gl = [font_glyph(501, ch, 112) for ch in word if ch != ' ']
    gaps = []; i = 0
    for j, ch in enumerate(word[1:], 1):
        if ch == ' ': continue
        gaps.append(gap + (4 if word[j-1] == ' ' else 0))
    return gl, gaps
for k, word, base in [((11, 0), 'inizio', 15), ((11, 1), 'inizio', 15), ((11, 2), 'inizio', 15),
                      ((12, 0), 'fine', 16), ((12, 1), 'fine', 16), ((12, 2), 'fine', 16),
                      ((13, 0), 'menu principale', 18), ((13, 1), 'menu principale', 18)]:
    c = cs[k].copy(); clear_ink(c, (0, 0, c.w, c.h), I)
    gl, gaps = f501(word, -1 if len(word) > 10 else 0)
    W = place(c, gl, gaps, base, xc=c.w / 2 if c.w % 2 == 0 else c.w // 2); out[k] = c
    print(word, W)
if __name__ == '__main__' or True:
    write_view(N, d, out)
    save_sheet('/tmp/claude-1000/s/880867585149/scratchpad/agUI/chk_%d.png' % N, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 3)
