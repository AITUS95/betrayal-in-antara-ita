import sys, os
S = sys.argv[1]; lo, hi = int(sys.argv[2]), int(sys.argv[3]); sys.argv = ['x']
D = os.path.dirname(os.path.abspath(__file__))
exec(open(f'{D}/sci.py').read()); exec(open(f'{D}/gfx.py').read())
from PIL import Image, ImageDraw
os.makedirs(S, exist_ok=True)
res = read_map(GAME + '/resmap.001'); vol = open(GAME + '/ressci.001', 'rb').read()
pal = parse_pal(load(11, 999, res, vol))
th = []
for t, n in sorted(res):
    if t != 0 or not lo <= n <= hi: continue
    try:
        d = load(t, n, res, vol)
        for l, c, ch, m in view_cels(d):
            if m or c > 1: continue
            cel = decode_cel(d, ch)
            if cel[0] < 16 or cel[1] < 8: continue
            im = to_img(cel, pal); im.thumbnail((240, 160)); th.append((f'{n}.{l}.{c} {cel[0]}x{cel[1]}', im))
    except Exception as e:
        print('err', n, e)
cols = 6; per = 36
for k in range(0, len(th), per):
    g = th[k:k + per]; rows = (len(g) + cols - 1) // cols
    sh = Image.new('RGB', (cols * 250, rows * 180), (40, 40, 40)); dr = ImageDraw.Draw(sh)
    for i, (lab, im) in enumerate(g):
        x = (i % cols) * 250; y = (i // cols) * 180; sh.paste(im, (x + 5, y + 3)); dr.text((x + 5, y + 166), lab, fill=(255, 255, 0))
    sh.save(f'{S}/r{lo}_{k // per:02d}.png')
print(len(th))
