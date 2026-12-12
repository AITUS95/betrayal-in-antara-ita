# 10912: character nameplates (serif small caps; name: black->red gradient, place: black; light 103 line under letters)
exec(open('/home/aitus/antara-ita/tools/ui_10912_base.py').read())
from PIL import Image, ImageDraw, ImageFont
INK = {1, 48, 49, 50, 51, 52}
for y in range(H0):
    for x in range(W0):
        if BG[y][x] in INK:
            cnt = Counter(cs[k].px[y][x] for k in KEYS if cs[k].px[y][x] not in INK)
            if cnt: BG[y][x] = cnt.most_common(1)[0][0]
FONT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
def cap_font(h):
    best = None
    for s in range(8, 60):
        f = ImageFont.truetype(FONT, s); bb = f.getbbox('H')
        if bb[3] - bb[1] >= h: return f
    return f
def glyph_mask(ch, h, sx=1.0):
    f = cap_font(h); bb = f.getbbox(ch)
    im = Image.new('L', (bb[2] + 4, bb[3] + 4), 0); ImageDraw.Draw(im).text((2, 2), ch, font=f, fill=255)
    hb = f.getbbox('H'); top = hb[1] + 2; bot = hb[3] + 2
    if sx != 1.0: im = im.resize((max(1, round(im.width * sx)), im.height), Image.BILINEAR)
    m = {(x, y - bot) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y)) >= 110}
    if not m: return set(), 0
    x0 = min(p[0] for p in m); m = {(x - x0, y) for x, y in m}
    return m, max(p[0] for p in m) + 1
def text_mask(text, big, small, gap=1, space=5, sx=1.0):
    M = set(); x = 0; first = True
    for ch in text:
        if ch == ' ': x += space; first = True; continue
        m, w = glyph_mask(ch.upper(), big if (first and ch.isupper()) else small, sx)
        M |= {(x + a, b) for a, b in m}; x += w + gap; first = False
    return M, x - gap
def paint(c, M, x0, base, prof, shadow=116, under=103):
    """prof: function(row) -> colour"""
    for (x, y) in M:
        X, Y = x0 + x, base + y
        c.px[Y][X] = prof(Y)
    for (x, y) in M:
        X, Y = x0 + x, base + y
        if (x + 1, y) not in M and (x + 1, y - 1) in M and X + 1 < W0 and c.px[Y][X + 1] not in INK: c.px[Y][X + 1] = shadow
        if (x, y + 1) not in M and y == -1 and Y + 1 < H0: c.px[Y + 1][X] = under
NAMEP = lambda y: 1 if y <= 17 else 48 if y <= 21 else 49 if y == 22 else 50 if y == 23 else 51
PLACEP = lambda y: 1
def erase(c, y0, y1, x0=68, x1=W0):
    for y in range(y0, y1):
        for x in range(x0, x1):
            if c.px[y][x] != BG[y][x] and (y < 28 or y > 32 or True): c.px[y][x] = BG[y][x]
out = {}
def name(k, text, sx=1.0, gap=1):
    c = out.get(k) or cs[k].copy()
    erase(c, 3, 28)
    M, W = text_mask(text, 15, 11, gap, 7, sx)
    print(k, text, W, 71 + W)
    paint(c, M, 71, 25, NAMEP); out[k] = c
def place(k, text, sx=1.0, gap=1):
    c = out.get(k) or cs[k].copy()
    erase(c, 33, 49)
    M, W = text_mask(text, 10, 8, gap, 5, sx)
    print(k, text, W, 71 + W)
    paint(c, M, 75, 45, PLACEP); out[k] = c
name((2, 0), 'Contadino Brunia', 0.9); name((2, 1), 'Contadino Brunia', 0.9)
name((4, 0), 'Capitano Imperiale', 0.8, 0)
name((42, 0), 'Capitano Tyee', 0.95)
name((37, 0), 'Sentinella')
place((3, 0), 'La Desolazione'); place((7, 0), 'Museo'); place((15, 0), 'Caverne dei Pastori'); place((44, 0), 'Accademia di Pernath')
c = cs[(38, 0)].copy(); erase(c, 3, 15, 192, 228)
M, W = text_mask('E', 8, 8); paint(c, M, 195, 14, PLACEP); out[(38, 0)] = c
write_view(N, d, out)
save_sheet('/tmp/claude-1000/s/880867585149/scratchpad/agUI/chk_10912.png', [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 2)
