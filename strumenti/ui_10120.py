# 10120: main menu / options buttons (gothic, outlined: core 112, edge 116, light 119; disabled = 168)
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
N = 10120; d, cs = view(N); out = {}
CORE = {112}
TXT = {112, 116, 119, 118, 1}
inkT = lambda v: v in TXT
SCR = '/tmp/claude-1000/s/880867585149/scratchpad/agUI/'

def gen(ch, sx, sy, thr=0.6):
    m, b = font_mask(501, ch, sx, sy, thr)
    return mask_to_src(m, b + 1)

# ---------------- large library ----------------
LBOX = (13, 12, 144, 43)
LG = Lib()
def lw(k, cuts, text, **kw): return LG.add_word(cs[k], LBOX, cuts, CORE, text, inkfn=inkT, **kw)
lw((0, 0), [72, 82], 'New')
lw((1, 0), [67, 79, 93], 'Save')
lw((2, 0), [66, 83, 95], 'Load')
lw((3, 0), [45, 59, 75, 83, 89, 104, 118], 'Continue')
lw((4, 0), [55, 68, 76, 83, 97, 112], 'Options')
lw((6, 0), [54, 64, 73, 88, 95, 103], 'Credits')
lw((7, 0), [46, 57, 75, 104, 115, 130], 'Web Page')
lw((11, 0), [29, 42, 49, 60, 68, 87, 97, 110, 115, 126, 132], 'Intermediate')
lw((12, 0), [44, 59, 74, 84, 99, 110, 119], 'Advanced')
lw((13, 0), [77], 'OK')
lw((14, 0), [68, 81, 89], 'Easy', only='E', word=False)
lw((17, 0), [57, 68, 83, 94, 104], 'Cancel')
lw((15, 0), [57, 69, 80, 100, 113], 'Normal', only='', word=False)
LS = (1.5, 1.57, 0.62)
for ch in 'Ff': LG.ch[ch] = gen(ch, *LS)
LG.ch['D'] = None  # set after medium library
LG.ch['z'] = mask_to_src(z_mask(11, 9), 12)

# ---------------- medium library ----------------
MD = Lib()
def mw(k, rows, cuts, text, **kw):
    c = cs[k]; return MD.add_word(c, (0, rows[0], c.w, rows[1]), cuts, CORE, text, inkfn=inkT, **kw)
mw((26, 0), (0, 28), [21, 34, 46, 54, 63, 75, 85, 112, 121, 133, 143], 'Control Panel')
mw((26, 0), (28, 51), [70, 83, 93], 'Lock')
mw((28, 0), (0, 25), [51, 70, 83, 88, 98, 110], 'Ambient')
mw((29, 0), (0, 28), [51, 56, 66, 73, 86, 99, 111], 'Dialogue')
mw((36, 0), (0, 27), [44, 55, 61, 80, 99, 110, 116, 123], 'Auto Skill')
mw((36, 0), (27, 51), [46, 52, 59, 72, 81, 91, 98, 104, 117], 'Allocation')
mw((20, 0), (0, 30), [28, 37, 49, 75, 99, 107, 121], 'Step Size')
_t = mw((35, 0), (188, 211), [15, 24, 41, 54, 59, 68], 'Temples')
MD.ch['p'] = _t[3][1]
mw((35, 0), (53, 72), [18, 29, 41, 51, 58, 70], 'Taverns')
mw((35, 0), (80, 103), [20, 37, 53], 'NPCs', only='Ns', word=False)
mw((37, 0), (28, 51), [53, 62, 74, 83, 93, 102, 111], 'Research', only='Rrh', word=False)
mw((22, 0), (0, 33), [54, 62, 75, 81, 93], 'Medium')
MS = (1.2, 1.3, 0.6)
for ch in 'FGV': MD.ch[ch] = gen(ch, *MS)
MD.ch['à'] = with_accent(MD.ch['a'])
LG.ch['D'] = gen('D', *LS)
MD.ch['z'] = mask_to_src(z_mask(10, 8), 11)
MD.words = [w for w in MD.words if 'z' not in ''.join(c for c, _ in w)] + []

def check_libs():
    T = {'_words': {}}
    for name, lib in (('L', LG), ('M', MD)):
        for seq in lib.words:
            T['_words'][name + ''.join(c for c, _ in seq)] = ([s for _, s in seq], 0)
        T['_words'][name + 'chars'] = ([lib.ch[k] for k in sorted(lib.ch)], 0)
    words_sheet(T, SCR + 'libs_10120.png', 2)

def render(c, lines, lib, space, gap=-1, align='c'):
    """lines: list of (text, baseline, xref) ; returns dict of drawn pixels"""
    before = [r[:] for r in c.px]
    for text, base, xref in lines:
        toks = lib.tokens(text, space)
        if align == 'c': W, x = compose(c, toks, base, xc=xref, gap=gap)
        else: W, x = compose(c, toks, base, x=xref, gap=gap)
        print('   %-24s w=%d x=%d..%d / cel %d' % (text, W, x, x + W, c.w))
    return {(x, y): c.px[y][x] for y in range(c.h) for x in range(c.w) if c.px[y][x] != before[y][x]}

def do_button(loop, lines, lib, space, box, gap=-1, ncel=3):
    """lines: [(text, (row0,row1) of original line)], centred on original ink"""
    c0 = cs[(loop, 0)].copy()
    spec = []
    for text, rows in lines:
        b = (box[0], rows[0], box[2], rows[1])
        base = est_baseline(c0, b, inkT); x0, x1 = ink_extent(c0, b, inkT)
        spec.append((text, base, (x0 + x1) / 2))
    clear_ink(c0, box, TXT)
    print(loop, [t for t, _ in lines])
    pix = render(c0, spec, lib, space, gap)
    out[(loop, 0)] = c0
    for cel in range(1, ncel):
        k = (loop, cel)
        if k not in cs: continue
        c = cs[k].copy()
        dis = any(v == 168 for r in c.px for v in r)
        clear_ink(c, box, {168} if dis else TXT)
        for (x, y), v in pix.items():
            if v != c.skip: c.px[y][x] = 168 if dis else v
            else: c.px[y][x] = c.skip
        out[k] = c

LROWS = (12, 43)
for loop, text in [(0, 'N~uovo'), (1, 'Salva'), (2, 'Carica'), (3, 'Continua'), (4, 'Opzioni'), (5, 'Storia'),
                   (6, 'Crediti'), (7, 'Sito Web'), (8, 'Esci'), (10, 'Principiante'), (11, 'Intermedio'),
                   (12, 'Esperto'), (14, 'Facile'), (15, 'Normale'), (16, 'Difficile'), (17, 'Annulla')]:
    do_button(loop, [(text, LROWS)], LG, 8, LBOX, gap=-2 if loop == 10 else -1)

# ---------------- medium labels / small buttons ----------------
def do_label(k, lines, lib, space, gap=-1, align='c', box=None):
    """lines: [(text, (row0,row1) original line or None, baseline override)]"""
    c = cs[k].copy(); box = box or (0, 0, c.w, c.h)
    spec = []; orig = []
    for text, rows, bo in lines:
        if rows:
            b = (box[0], rows[0], box[2], rows[1])
            base = est_baseline(c, b, inkT); x0, x1 = ink_extent(c, b, inkT)
            orig.append((base, x0, x1))
        spec.append([text, bo if bo else base, (x0 + x1) / 2 if align == 'c' else x0])
    if align == 'c':
        allx = [o for o in orig]
        xc = (min(o[1] for o in orig) + max(o[2] for o in orig)) / 2
        for sp in spec: sp[2] = xc
    clear_ink(c, box, TXT)
    print(k, [t for t, _, _ in lines])
    render(c, spec, lib, space, gap, align)
    out[k] = c

LG.ch['R'] = gen('R', *LS)
do_label((20, 0), [('Passo', (0, 30), None)], LG, 8)
do_label((24, 0), [('Rotazione', (0, 30), None)], LG, 8)
do_label((26, 0), [('Pannello', (0, 28), None), ('bloccato', (28, 51), None)], MD, 6)
do_label((28, 0), [('Suoni', (0, 25), None), ('ambientali', (26, 51), None)], MD, 6)
do_label((29, 0), [('Voci', (0, 28), None), ('dialoghi', (28, 51), None)], MD, 6)
do_label((34, 0), [('Note automatiche', (0, 20), 17), ('mappa', (20, 44), 38)], MD, 6)
do_label((36, 0), [('Abilit\u00e0', (0, 27), None), ('automatiche', (27, 51), None)], MD, 6)
L35 = [('Forzieri', (4, 23)), ('Locande e', (30, 53)), ('taverne', (53, 72)), ('Personaggi', (80, 103)),
       ('Sacchi', (115, 135)), ('Negozi', (153, 176)), ('Templi', (188, 211))]
do_label((35, 0), [(t, r, None) for t, r in L35], MD, 6, align='l')

# small text rendered from the game's own gothic bitmap font 501 with the same outline colours
class F501:
    def __init__(s, sx=1.0, sy=1.0, thr=0.5): s.sc = (sx, sy, thr); s.cache = {}; s.words = []
    def tokens(s, text, space):
        out = []
        for ch in text:
            if ch == ' ': out.append(space); continue
            if ch not in s.cache:
                s.cache[ch] = gen(ch, *s.sc) if s.sc[:2] != (1.0, 1.0) else mask_to_src(font_mask(501, ch, 1, 1, 0.5)[0], 11)
            out.append(s.cache[ch])
        return out
F1 = F501()
do_label((37, 0), [('Ricerca incantesimi', (0, 28), None), ('automatica', (28, 51), None)], F1, 4)
do_label((38, 0), [('Mantieni', (10, 23), 14), ('combattimento', (29, 45), 30), ('automatico', (29, 45), 46)], F1, 4)
do_label((39, 0), [('Movimento a', (0, 26), None), ('bassa risoluzione', (26, 51), None)], F1, 4)

def do_small(loop, text, lib, space, box, gap=-1, bo=None):
    c0 = cs[(loop, 0)]
    base = est_baseline(c0, box, inkT); x0, x1 = ink_extent(c0, box, inkT)
    do_button(loop, [(text, (box[1], box[3]))], lib, space, box, gap)
SBOX = (8, 7, 134, 25)
do_small(21, 'Piccolo', MD, 6, SBOX)
do_small(22, 'Medio', MD, 6, SBOX)
do_small(23, 'Grande', MD, 6, SBOX)
TB = (9, 7, 104, 25)
do_small(30, 'Ripristina', F1, 4, TB)
do_small(31, 'Fatto', F1, 4, (11, 7, 52, 25))
do_small(32, 'Pagina succ.', F1, 4, TB)
do_small(40, 'Pagina prec.', F1, 4, TB)

if __name__ == '__main__':
    check_libs()
    write_view(N, d, out)
    keys = sorted(out)
    save_sheet(SCR + 'chk_10120a.png', [('%d.%d' % k, cs[k], out[k]) for k in keys if k[0] < 18], 2)
    save_sheet(SCR + 'chk_10120b.png', [('%d.%d' % k, cs[k], out[k]) for k in keys if k[0] >= 18], 2)
    save_sheet(SCR + 'z_10120a.png', [('%d.%d' % k, cs[k], out[k]) for k in [(0,0),(4,0),(10,0),(14,0),(16,0)]], 4)
