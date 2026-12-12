# 10799 / 10199 / 10150: small serif/sans button text (text pixels change colour between states)
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
SCR = '/tmp/claude-1000/s/880867585149/scratchpad/agUI/'
LIB = '/usr/share/fonts/truetype/liberation/'

def text_positions(cs, loop, box):
    sts = sorted(k for k in cs if k[0] == loop)
    l, t, r, b = box
    return {(x, y) for y in range(t, b) for x in range(l, r) if len({cs[k].px[y][x] for k in sts}) > 1}, sts

def render_mask(lines, font, size, sx=1.0):
    f = ImageFont.truetype(LIB + font, size)
    res = []
    for t in lines:
        bb = f.getbbox(t)
        im = Image.new('L', (bb[2] + 4, bb[3] + 4), 0); ImageDraw.Draw(im).text((2, 2), t, font=f, fill=255)
        if sx != 1: im = im.resize((round(im.width * sx), im.height), Image.BILINEAR)
        m = {(x, y) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y)) >= 95}
        x0 = min(p[0] for p in m); y0 = min(p[1] for p in m)
        res.append({(x - x0, y - y0) for x, y in m})
    return res

def do(N, jobs, out_png, dilate=False, useprof=True):
    d, cs = view(N); out = {}
    for loop, box, lines, font, size, sx, lh in jobs:
        T, sts = text_positions(cs, loop, box)
        ys = [p[1] for p in T]; xs = [p[0] for p in T]
        top, bot = min(ys), max(ys); xc = (min(xs) + max(xs) + 1) / 2
        masks = render_mask(lines, font, size, sx)
        H = sum(max(p[1] for p in m) + 1 for m in masks) + lh * (len(masks) - 1)
        y = round((top + bot + 1) / 2 - H / 2)
        placed = []
        for m in masks:
            w = max(p[0] for p in m) + 1; x0 = round(xc - w / 2)
            placed += [(x0 + a, y + b_) for a, b_ in m]; y += max(p[1] for p in m) + 1 + lh
        ny = [p[1] for p in placed]
        print(N, loop, lines, 'orig rows', top, bot, 'new rows', min(ny), max(ny), 'x', min(p[0] for p in placed), max(p[0] for p in placed), '/', cs[sts[0]].w)
        for k in sts:
            c = cs[k].copy()
            # per-row text colour profile (relative position in text height)
            prof = []
            for yy in range(top, bot + 1):
                cnt = Counter(cs[k].px[yy][x] for (x, y2) in T if y2 == yy)
                prof.append(cnt.most_common(1)[0][0] if cnt else None)
            main = Counter(cs[k].px[p[1]][p[0]] for p in T).most_common(1)[0][0]
            # erase
            Tw = set(T)
            if dilate:
                for (x, y2) in T:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            q = (x + dx, y2 + dy)
                            if box[0] <= q[0] < box[2] and box[1] <= q[1] < box[3]: Tw.add(q)
            dl = [l2 for (l2, s2) in cs if s2 == k[1] and l2 != loop and (cs[(l2, s2)].w, cs[(l2, s2)].h) == (c.w, c.h)]
            donors = [cs[(l2, k[1])] for l2 in dl]
            dmask = []
            for l2 in dl:
                tt, _ = text_positions(cs, l2, box)
                dmask.append({(x + dx, y + dy) for (x, y) in tt for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
            dT = [text_positions(cs, dk_l, box)[0] if False else None for dk_l in []]
            Torig = T; T = Tw
            for (x, y2) in T:
                v = None
                for dc, dm in zip(donors, dmask):
                    if (x, y2) not in dm: v = dc.px[y2][x]; break
                if v is None:
                    for dd in (37, -37, 23, -23, 53, -53, 61, -61, 71, -71, 13, -13, 7, -7):
                        xx = x + dd
                        if box[0] <= xx < box[2] and (xx, y2) not in T: v = cs[k].px[y2][xx]; break
                if v is None:
                    for dy in range(1, 12):
                        for yy in (y2 - dy, y2 + dy):
                            if box[1] <= yy < box[3] and (x, yy) not in T: v = cs[k].px[yy][x]; break
                        if v is not None: break
                if v is None:
                    for dx in range(1, 10):
                        for xx in (x - dx, x + dx):
                            if 0 <= xx < c.w and (xx, y2) not in T: v = cs[k].px[y2][xx]; break
                        if v is not None: break
                c.px[y2][x] = v
            T = Torig
            nt = max(ny) - min(ny) + 1
            for (x, y2) in placed:
                rel = (y2 - min(ny)) / max(1, nt - 1)
                col = prof[min(len(prof) - 1, round(rel * (len(prof) - 1)))] if (len(masks) == 1 and useprof) else main
                c.px[y2][x] = col if col is not None else main
            out[k] = c
    write_view(N, d, out)
    save_sheet(SCR + out_png, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 4)
    return cs, out
