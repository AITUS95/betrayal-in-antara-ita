import sys, os
S = sys.argv[1]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(__file__))
exec(open(os.path.join(os.path.dirname(__file__), 'sci.py')).read())
exec(open(os.path.join(os.path.dirname(__file__), 'gfx.py')).read())
from PIL import Image, ImageDraw
os.makedirs(S, exist_ok=True)
res = read_map(GAME + '/resmap.001'); vol = open(GAME + '/ressci.001', 'rb').read()
pal = parse_pal(load(11, 999, res, vol))
thumbs = []; errs = []
for t, n in sorted(res):
    if t != 0: continue
    try:
        d = load(t, n, res, vol)
        for l, c, ch, m in view_cels(d):
            if c > 0 or m: continue
            cel = decode_cel(d, ch)
            if cel[0] < 24 or cel[1] < 10 or cel[0] * cel[1] > 640 * 480: continue
            im = to_img(cel, pal); im.thumbnail((180, 120)); thumbs.append((f'{n}.{l}', im))
    except Exception as e:
        errs.append((n, str(e)[:40]))
print(len(thumbs), 'thumbs, errors', len(errs), errs[:5])
per = 48; cols = 8
for k in range(0, len(thumbs), per):
    grp = thumbs[k:k + per]; rows = (len(grp) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 190, rows * 140), (40, 40, 40)); dr = ImageDraw.Draw(sheet)
    for i, (lab, im) in enumerate(grp):
        x = (i % cols) * 190; y = (i // cols) * 140; sheet.paste(im, (x + 5, y + 3)); dr.text((x + 5, y + 126), lab, fill=(255, 255, 0))
    sheet.save(f'{S}/views_{k // per:03d}.png')
